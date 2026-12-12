from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, Membership
from contacts.models import Contact
from catalog.models import Product, Warehouse
from inventory.models import Lot, InventoryMovement
from .models import Sale, SaleItem

User = get_user_model()


class SaleAPITests(APITestCase):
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
        self.warehouse = Warehouse.objects.create(company=self.company_a, name="Main")
        self.product = Product.objects.create(
            company=self.company_a, code="P1", name="Hammer", unit="unit",
            purchase_price=Decimal("10.00"), sale_price=Decimal("15.00"),
        )
        # A lot with 100 units in stock.
        self.lot = Lot.objects.create(
            company=self.company_a, product=self.product, warehouse=self.warehouse,
            initial_quantity=Decimal("100"), total_cost=Decimal("1000.00"),
            sale_price=Decimal("15.00"),
        )
        InventoryMovement.objects.create(
            lot=self.lot, created_by=self.user_a,
            type=InventoryMovement.MovementType.INBOUND,
            quantity=Decimal("100"), reason="Initial stock",
        )

        self.client.force_authenticate(user=self.user_a)

    def _payload(self, **kwargs):
        payload = {
            "company": self.company_a.id,
            "customer": self.customer.id,
            "warehouse": self.warehouse.id,
            "items": [{"product": self.product.id, "lot": self.lot.id, "quantity": "10"}],
        }
        payload.update(kwargs)
        return payload

    def _create_sale(self, **kwargs):
        return self.client.post("/sales/sale/", self._payload(**kwargs), format="json")

    def test_create_sale_with_items(self):
        response = self._create_sale()
        self.assertEqual(response.status_code, 201)
        data = response.data
        self.assertEqual(data["created_by"], self.user_a.id)
        self.assertTrue(data["number"])
        # total = 10 * 15.00 (unit_price defaults to lot sale price)
        self.assertEqual(Decimal(data["total"]), Decimal("150.00"))

    def test_draft_sale_does_not_deduct_stock(self):
        self._create_sale()
        self.assertEqual(self.lot.current_quantity, Decimal("100"))

    def test_deliver_sale_registers_outbound_stock(self):
        sale_id = self._create_sale().data["id"]
        response = self.client.patch(
            f"/sales/sale/{sale_id}/", {"status": "DELIVERED"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.lot.current_quantity, Decimal("90"))

        movement = InventoryMovement.objects.get(type="OUTBOUND")
        self.assertEqual(movement.quantity, Decimal("-10"))
        self.assertIsNotNone(movement.sale_item)

    def test_deliver_sale_is_idempotent(self):
        sale_id = self._create_sale().data["id"]
        self.client.patch(f"/sales/sale/{sale_id}/", {"status": "DELIVERED"}, format="json")
        self.client.patch(f"/sales/sale/{sale_id}/", {"status": "DELIVERED"}, format="json")
        # Only one outbound movement; stock deducted once.
        self.assertEqual(InventoryMovement.objects.filter(type="OUTBOUND").count(), 1)
        self.assertEqual(self.lot.current_quantity, Decimal("90"))

    def test_deliver_insufficient_stock_is_rejected(self):
        sale_id = self._create_sale(
            items=[{"product": self.product.id, "lot": self.lot.id, "quantity": "500"}]
        ).data["id"]
        response = self.client.patch(
            f"/sales/sale/{sale_id}/", {"status": "DELIVERED"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        # Stock unchanged after failed delivery.
        self.assertEqual(self.lot.current_quantity, Decimal("100"))

    def test_create_in_foreign_company_is_forbidden(self):
        response = self._create_sale(company=self.company_b.id)
        self.assertIn(response.status_code, (400, 403))

    def test_lot_must_match_product(self):
        other_product = Product.objects.create(
            company=self.company_a, code="P2", name="Nail", unit="box"
        )
        response = self._create_sale(
            items=[{"product": other_product.id, "lot": self.lot.id, "quantity": "1"}]
        )
        self.assertEqual(response.status_code, 400)

    def test_list_isolated_by_company(self):
        self._create_sale()
        response = self.client.get("/sales/sale/")
        self.assertEqual(len(response.data), 1)

        self.client.force_authenticate(user=self.user_b)
        response = self.client.get("/sales/sale/")
        self.assertEqual(len(response.data), 0)

    def test_delete_sale(self):
        sale_id = self._create_sale().data["id"]
        response = self.client.delete(f"/sales/sale/{sale_id}/")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Sale.objects.count(), 0)
        self.assertEqual(SaleItem.objects.count(), 0)
