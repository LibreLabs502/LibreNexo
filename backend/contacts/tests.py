from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from companies.models import Company, Membership
from .models import Contact

User = get_user_model()


class ContactAPITests(APITestCase):
    def setUp(self):
        # User A with company A, user B with company B (separate tenants).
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

    def _create_contact(self, company=None, **kwargs):
        payload = {
            "company": (company or self.company_a).id,
            "full_name": "Juan Perez",
            "phone_number": "555-0001",
            "role": "CUSTOMER",
        }
        payload.update(kwargs)
        return self.client.post("/contacts/contact/", payload, format="json")

    def test_create_contact(self):
        response = self._create_contact()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Contact.objects.count(), 1)
        self.assertEqual(response.data["full_name"], "Juan Perez")

    def test_list_only_own_company_contacts(self):
        self._create_contact()
        Contact.objects.create(
            company=self.company_b, full_name="Other", phone_number="1", role="CUSTOMER"
        )
        response = self.client.get("/contacts/contact/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["full_name"], "Juan Perez")

    def test_create_in_foreign_company_is_forbidden(self):
        response = self._create_contact(company=self.company_b)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Contact.objects.count(), 0)

    def test_update_contact(self):
        contact_id = self._create_contact().data["id"]
        response = self.client.patch(
            f"/contacts/contact/{contact_id}/",
            {"phone_number": "555-9999"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["phone_number"], "555-9999")

    def test_update_to_foreign_company_is_forbidden(self):
        contact_id = self._create_contact().data["id"]
        response = self.client.patch(
            f"/contacts/contact/{contact_id}/",
            {"company": self.company_b.id},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_contact(self):
        contact_id = self._create_contact().data["id"]
        response = self.client.delete(f"/contacts/contact/{contact_id}/")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(Contact.objects.count(), 0)

    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/contacts/contact/")
        self.assertEqual(response.status_code, 401)
