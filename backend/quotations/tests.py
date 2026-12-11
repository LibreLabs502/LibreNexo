from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, Membership
from contacts.models import Contact
from catalog.models import Product
from .models import Quotation, QuotationItem

User = get_user_model()


class QuotationAPITests(APITestCase):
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
        self.customer_b = Contact.objects.create(
            company=self.company_b, full_name="Customer B", phone_number="2", role="CUSTOMER"
        )
        self.product = Product.objects.create(
            company=self.company_a, code="P1", name="Hammer", unit="unit",
            sale_price=Decimal("15.00"),
        )
        self.product_b = Product.objects.create(
            company=self.company_b, code="PB", name="Other", unit="unit",
            sale_price=Decimal("9.99"),
        )

        self.client.force_authenticate(user=self.user_a)

    def _payload(self, **kwargs):
        payload = {
            "company": self.company_a.id,
            "customer": self.customer.id,
            "items": [{"product": self.product.id, "quantity": "2"}],
        }
        payload.update(kwargs)
        return payload

    def test_create_quotation_with_items(self):
        response = self.client.post("/quotations/quotation/", self._payload(), format="json")
        self.assertEqual(response.status_code, 201)
        data = response.data
        # created_by always comes from the authenticated user.
        self.assertEqual(data["created_by"], self.user_a.id)
        self.assertTrue(data["number"])
        # total = 2 * 15.00 (unit_price defaults to product sale price)
        self.assertEqual(Decimal(data["total"]), Decimal("30.00"))
        self.assertEqual(len(data["items"]), 1)

    def test_create_without_date_uses_today(self):
        # Regression test: date must be a date, not a datetime (was a 500 error).
        response = self.client.post("/quotations/quotation/", self._payload(), format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["date"])

    def test_unit_price_defaults_to_product_sale_price(self):
        response = self.client.post("/quotations/quotation/", self._payload(), format="json")
        item = response.data["items"][0]
        self.assertEqual(Decimal(item["unit_price"]), Decimal("15.00"))
        self.assertEqual(Decimal(item["subtotal"]), Decimal("30.00"))

    def test_create_in_foreign_company_is_forbidden(self):
        # All data belongs to company B, so it passes data validation and
        # reaches the membership check, which forbids user A.
        response = self.client.post(
            "/quotations/quotation/",
            self._payload(
                company=self.company_b.id,
                customer=self.customer_b.id,
                items=[{"product": self.product_b.id, "quantity": "1"}],
            ),
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_customer_from_other_company_is_rejected(self):
        response = self.client.post(
            "/quotations/quotation/", self._payload(customer=self.customer_b.id), format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_product_from_other_company_is_rejected(self):
        response = self.client.post(
            "/quotations/quotation/",
            self._payload(items=[{"product": self.product_b.id, "quantity": "1"}]),
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_list_isolated_by_company(self):
        self.client.post("/quotations/quotation/", self._payload(), format="json")
        response = self.client.get("/quotations/quotation/")
        self.assertEqual(len(response.data), 1)

        self.client.force_authenticate(user=self.user_b)
        response = self.client.get("/quotations/quotation/")
        self.assertEqual(len(response.data), 0)

    def test_update_items_recalculates_total(self):
        quotation_id = self.client.post(
            "/quotations/quotation/", self._payload(), format="json"
        ).data["id"]
        response = self.client.patch(
            f"/quotations/quotation/{quotation_id}/",
            {"items": [{"product": self.product.id, "quantity": "10", "unit_price": "12.00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(response.data["total"]), Decimal("120.00"))
        self.assertEqual(len(response.data["items"]), 1)

    def test_update_to_foreign_company_is_forbidden(self):
        quotation_id = self.client.post(
            "/quotations/quotation/", self._payload(), format="json"
        ).data["id"]
        response = self.client.patch(
            f"/quotations/quotation/{quotation_id}/",
            {"company": self.company_b.id, "customer": self.customer_b.id},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_quotation(self):
        quotation_id = self.client.post(
            "/quotations/quotation/", self._payload(), format="json"
        ).data["id"]
        response = self.client.delete(f"/quotations/quotation/{quotation_id}/")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Quotation.objects.count(), 0)
        self.assertEqual(QuotationItem.objects.count(), 0)
