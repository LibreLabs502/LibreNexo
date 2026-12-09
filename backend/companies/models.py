from django.db import models
from django.utils.text import slugify

from accounts.models import User


class Company(models.Model):
    name = models.CharField(max_length=200)
    nit = models.CharField(max_length=10, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    slug = models.SlugField(unique=True)
    currency = models.CharField(max_length=3)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Company"
        verbose_name_plural = "Companies"

    def __str__(self):
        return f"Empresa {self.name}"

    def save(self, *args, **kwargs):
        base_slug = slugify(self.name)
        slug = base_slug
        counter = 1

        while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1

        self.slug = slug

        super().save(*args, **kwargs)

class Membership(models.Model):
    class Roles(models.TextChoices):
        administrator = "ADMINISTRATOR"
        seller = "SELLER"
        wharehouse = "WHAREHOUSE"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="membership")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="membership")
    role = models.CharField(max_length=25, choices=Roles, default=Roles.administrator)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Membership"
        verbose_name_plural = "Memberships"
