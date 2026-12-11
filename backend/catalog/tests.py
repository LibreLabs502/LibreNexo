from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, Membership
from .models import Category, Product, Warehouse

User = get_user_model()


class CatalogAPITests(APITestCase):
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

        self.client.force_authenticate(user=self.user_a)

    # --- Category ---
    def test_create_category(self):
        response = self.client.post(
            "/catalog/category/", {"company": self.company_a.id, "name": "Tools"}, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Category.objects.count(), 1)

    def test_category_list_isolated_by_company(self):
        Category.objects.create(company=self.company_a, name="Tools")
        Category.objects.create(company=self.company_b, name="Other")
        response = self.client.get("/catalog/category/")
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], "Tools")

    def test_create_category_in_foreign_company_is_forbidden(self):
        response = self.client.post(
            "/catalog/category/", {"company": self.company_b.id, "name": "X"}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    # --- Warehouse ---
    def test_create_warehouse(self):
        response = self.client.post(
            "/catalog/warehouse/",
            {"company": self.company_a.id, "name": "Main", "address": "Zone 1"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Warehouse.objects.count(), 1)

    def test_warehouse_list_isolated_by_company(self):
        Warehouse.objects.create(company=self.company_a, name="Main")
        Warehouse.objects.create(company=self.company_b, name="Other")
        response = self.client.get("/catalog/warehouse/")
        self.assertEqual(len(response.data), 1)

    # --- Product ---
    def _create_product(self, **kwargs):
        payload = {
            "company": self.company_a.id,
            "code": "P-001",
            "name": "Hammer",
            "unit": "unit",
            "purchase_price": "10.50",
            "sale_price": "15.00",
            "min_stock": "5",
        }
        payload.update(kwargs)
        return self.client.post("/catalog/product/", payload, format="json")

    def test_create_product(self):
        response = self._create_product()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Product.objects.count(), 1)

    def test_product_code_unique_per_company(self):
        self._create_product()
        response = self._create_product(name="Duplicate")
        self.assertEqual(response.status_code, 400)

    def test_same_product_code_allowed_in_other_company(self):
        self._create_product()
        Product.objects.create(
            company=self.company_b, code="P-001", name="Other", unit="unit"
        )
        self.assertEqual(Product.objects.filter(code="P-001").count(), 2)

    def test_product_category_must_match_company(self):
        other_category = Category.objects.create(company=self.company_b, name="Other")
        response = self._create_product(category=other_category.id)
        self.assertEqual(response.status_code, 400)

    def test_product_list_isolated_by_company(self):
        self._create_product()
        Product.objects.create(company=self.company_b, code="PB", name="Other", unit="unit")
        response = self.client.get("/catalog/product/")
        self.assertEqual(len(response.data), 1)

    def test_update_product(self):
        product_id = self._create_product().data["id"]
        response = self.client.patch(
            f"/catalog/product/{product_id}/", {"sale_price": "18.00"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["sale_price"], "18.00")

    def test_delete_product(self):
        product_id = self._create_product().data["id"]
        response = self.client.delete(f"/catalog/product/{product_id}/")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Product.objects.count(), 0)
