from django.db import models
from django.utils.text import slugify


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
        self.slug = slugify(self.name)

        super().save(*args, **kwargs)
