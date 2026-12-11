from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, Membership
from contacts.models import Contact
from catalog.models import Product, Warehouse
from purchases.models import Purchase
from .models import Lot, InventoryMovement
from .services import receive_purchase

User = get_user_model()


class InventoryAPITests(APITestCase):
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

        self.supplier = Contact.objects.create(
            company=self.company_a, full_name="Supplier A", phone_number="1", role="SUPPLIER"
        )
        self.warehouse = Warehouse.objects.create(company=self.company_a, name="Main")
        self.product = Product.objects.create(
            company=self.company_a, code="P1", name="Hammer", unit="unit",
            purchase_price=Decimal("10.00"), sale_price=Decimal("15.00"),
        )

        self.client.force_authenticate(user=self.user_a)

    def _create_purchase(self, quantity="4"):
        response = self.client.post(
            "/purchases/purchase/",
            {
                "company": self.company_a.id,
                "supplier": self.supplier.id,
                "warehouse": self.warehouse.id,
                "items": [{"product": self.product.id, "quantity": quantity}],
            },
            format="json",
        )
        return response.data["id"]

    def _create_lot(self, quantity="10"):
        response = self.client.post(
            "/inventory/lot/",
            {
                "company": self.company_a.id,
                "product": self.product.id,
                "warehouse": self.warehouse.id,
                "initial_quantity": quantity,
                "total_cost": "100.00",
                "sale_price": "15.00",
            },
            format="json",
        )
        return response

    # --- Receiving purchases ---
    def test_receive_purchase_creates_lot_and_inbound_movement(self):
        purchase_id = self._create_purchase(quantity="4")
        response = self.client.patch(
            f"/purchases/purchase/{purchase_id}/", {"status": "RECEIVED"}, format="json"
        )
        self.assertEqual(response.status_code, 200)

        self.assertEqual(Lot.objects.count(), 1)
        lot = Lot.objects.first()
        self.assertEqual(lot.initial_quantity, Decimal("4"))
        self.assertEqual(lot.total_cost, Decimal("40.00"))
        self.assertEqual(lot.unit_cost, Decimal("10.00"))
        self.assertEqual(lot.current_quantity, Decimal("4"))

        movement = InventoryMovement.objects.get(lot=lot)
        self.assertEqual(movement.type, InventoryMovement.MovementType.INBOUND)
        self.assertEqual(movement.quantity, Decimal("4"))

    def test_receive_purchase_is_idempotent(self):
        purchase_id = self._create_purchase(quantity="4")
        purchase = Purchase.objects.get(id=purchase_id)
        receive_purchase(purchase, self.user_a)
        receive_purchase(purchase, self.user_a)  # second call must not duplicate

        self.assertEqual(Lot.objects.count(), 1)
        self.assertEqual(InventoryMovement.objects.count(), 1)
        self.assertEqual(Lot.objects.first().current_quantity, Decimal("4"))

    def test_marking_received_twice_does_not_duplicate_stock(self):
        purchase_id = self._create_purchase(quantity="4")
        self.client.patch(f"/purchases/purchase/{purchase_id}/", {"status": "RECEIVED"}, format="json")
        self.client.patch(f"/purchases/purchase/{purchase_id}/", {"status": "RECEIVED"}, format="json")

        self.assertEqual(Lot.objects.count(), 1)
        self.assertEqual(Lot.objects.first().current_quantity, Decimal("4"))

    # --- Lots ---
    def test_create_lot_manually_creates_initial_movement(self):
        response = self._create_lot(quantity="10")
        self.assertEqual(response.status_code, 201)
        lot = Lot.objects.get(id=response.data["id"])
        self.assertEqual(lot.current_quantity, Decimal("10"))
        self.assertEqual(lot.unit_cost, Decimal("10.00"))
        self.assertEqual(InventoryMovement.objects.filter(lot=lot).count(), 1)

    def test_lot_list_isolated_by_company(self):
        self._create_lot()
        Lot.objects.create(
            company=self.company_b, product=Product.objects.create(
                company=self.company_b, code="PB", name="Other", unit="unit"
            ),
            warehouse=Warehouse.objects.create(company=self.company_b, name="Other"),
        )
        response = self.client.get("/inventory/lot/")
        self.assertEqual(len(response.data), 1)

    def test_lot_cannot_be_deleted(self):
        lot_id = self._create_lot().data["id"]
        response = self.client.delete(f"/inventory/lot/{lot_id}/")
        self.assertEqual(response.status_code, 405)

    # --- Movements ---
    def test_outbound_movement_reduces_stock(self):
        lot_id = self._create_lot(quantity="10").data["id"]
        response = self.client.post(
            "/inventory/movement/",
            {"lot": lot_id, "type": "OUTBOUND", "quantity": "3"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Lot.objects.get(id=lot_id).current_quantity, Decimal("7"))

    def test_outbound_quantity_is_normalized_negative(self):
        lot_id = self._create_lot(quantity="10").data["id"]
        response = self.client.post(
            "/inventory/movement/",
            {"lot": lot_id, "type": "OUTBOUND", "quantity": "3"},
            format="json",
        )
        self.assertEqual(Decimal(response.data["quantity"]), Decimal("-3"))

    def test_outbound_insufficient_stock_is_rejected(self):
        lot_id = self._create_lot(quantity="5").data["id"]
        response = self.client.post(
            "/inventory/movement/",
            {"lot": lot_id, "type": "OUTBOUND", "quantity": "100"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_movement_created_by_comes_from_user(self):
        lot_id = self._create_lot(quantity="10").data["id"]
        response = self.client.post(
            "/inventory/movement/",
            {"lot": lot_id, "type": "ADJUSTMENT", "quantity": "1"},
            format="json",
        )
        self.assertEqual(response.data["created_by"], self.user_a.id)

    def test_movements_cannot_be_updated_or_deleted(self):
        lot_id = self._create_lot(quantity="10").data["id"]
        movement_id = self.client.post(
            "/inventory/movement/",
            {"lot": lot_id, "type": "ADJUSTMENT", "quantity": "1"},
            format="json",
        ).data["id"]

        response = self.client.patch(
            f"/inventory/movement/{movement_id}/", {"quantity": "99"}, format="json"
        )
        self.assertEqual(response.status_code, 405)
        response = self.client.delete(f"/inventory/movement/{movement_id}/")
        self.assertEqual(response.status_code, 405)
