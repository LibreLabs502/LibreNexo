from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, Membership
from contacts.models import Contact
from catalog.models import Warehouse
from sales.models import Sale
from purchases.models import Purchase
from .models import Payment

User = get_user_model()


class PaymentAPITests(APITestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="user_a", password="pass1234", full_name="User A"
        )
        self.company_a = Company.objects.create(name="Company A", currency="USD")
        Membership.objects.create(
            company=self.company_a, user=self.user_a, role="ADMINISTRATOR"
        )

        self.user_b = User.objects.create_user(
            username="user_b", password="pass1234", full_name="User B"
        )
        self.company_b = Company.objects.create(name="Company B", currency="USD")
        Membership.objects.create(
            company=self.company_b, user=self.user_b, role="ADMINISTRATOR"
        )

        self.customer = Contact.objects.create(
            company=self.company_a, full_name="Customer A", phone_number="1", role="CUSTOMER"
        )
        self.supplier = Contact.objects.create(
            company=self.company_a, full_name="Supplier A", phone_number="2", role="SUPPLIER"
        )
        self.warehouse = Warehouse.objects.create(company=self.company_a, name="Main")
        self.warehouse_b = Warehouse.objects.create(company=self.company_b, name="Other")

        self.sale = Sale.objects.create(
            company=self.company_a, customer=self.customer,
            warehouse=self.warehouse, created_by=self.user_a,
        )
        self.purchase = Purchase.objects.create(
            company=self.company_a, supplier=self.supplier,
            warehouse=self.warehouse, created_by=self.user_a,
        )
        self.sale_b = Sale.objects.create(
            company=self.company_b, warehouse=self.warehouse_b, created_by=self.user_b,
        )

        self.client.force_authenticate(user=self.user_a)

    def _payload(self, **kwargs):
        payload = {
            "company": self.company_a.id,
            "sale": self.sale.id,
            "amount": "100.00",
            "method": "CASH",
            "type": "PAYMENT",
        }
        payload.update(kwargs)
        return payload

    def test_create_payment_for_sale(self):
        response = self.client.post("/payments/payment/", self._payload(), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["sale"], self.sale.id)
        self.assertEqual(response.data["created_by"], self.user_a.id)

    def test_create_payment_for_purchase(self):
        response = self.client.post(
            "/payments/payment/", self._payload(sale=None, purchase=self.purchase.id), format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["purchase"], self.purchase.id)

    def test_payment_requires_a_target(self):
        response = self.client.post(
            "/payments/payment/", self._payload(sale=None, purchase=None), format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_payment_rejects_both_sale_and_purchase(self):
        response = self.client.post(
            "/payments/payment/",
            self._payload(sale=self.sale.id, purchase=self.purchase.id),
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_sale_from_other_company_is_rejected(self):
        response = self.client.post(
            "/payments/payment/", self._payload(sale=self.sale_b.id), format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_amount_must_be_positive(self):
        response = self.client.post(
            "/payments/payment/", self._payload(amount="0"), format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_create_in_foreign_company_is_forbidden(self):
        response = self.client.post(
            "/payments/payment/", self._payload(company=self.company_b.id), format="json"
        )
        self.assertIn(response.status_code, (400, 403))

    def test_list_isolated_by_company(self):
        self.client.post("/payments/payment/", self._payload(), format="json")
        response = self.client.get("/payments/payment/")
        self.assertEqual(len(response.data), 1)

        self.client.force_authenticate(user=self.user_b)
        response = self.client.get("/payments/payment/")
        self.assertEqual(len(response.data), 0)

    def test_void_payment(self):
        payment_id = self.client.post(
            "/payments/payment/", self._payload(), format="json"
        ).data["id"]
        response = self.client.patch(
            f"/payments/payment/{payment_id}/", {"status": "VOIDED"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "VOIDED")
