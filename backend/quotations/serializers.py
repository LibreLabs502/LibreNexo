from rest_framework import serializers

from .models import Quotation, QuotationItem


class QuotationItemSerializer(serializers.ModelSerializer):
    # Optional: defaults to the product's sale price when not provided.
    unit_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False
    )

    class Meta:
        model = QuotationItem
        fields = ["id", "product", "description", "quantity", "unit_price", "subtotal"]
        read_only_fields = ["id", "subtotal"]


class QuotationSerializer(serializers.ModelSerializer):
    items = QuotationItemSerializer(many=True)

    class Meta:
        model = Quotation
        fields = [
            "id",
            "company",
            "customer",
            "created_by",
            "number",
            "date",
            "expiration_date",
            "status",
            "terms",
            "notes",
            "total",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_by",
            "number",
            "total",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        company = attrs.get("company") or getattr(self.instance, "company", None)
        customer = attrs.get("customer") or getattr(self.instance, "customer", None)
        if company and customer and customer.company_id != company.id:
            raise serializers.ValidationError(
                {"customer": "Customer must belong to the same company."}
            )
        for item in attrs.get("items", []):
            product = item.get("product")
            if company and product and product.company_id != company.id:
                raise serializers.ValidationError(
                    {"items": "All products must belong to the same company."}
                )
        return attrs

    def _save_items(self, quotation, items_data):
        quotation.items.all().delete()
        total = 0
        for item_data in items_data:
            product = item_data["product"]
            description = item_data.get("description") or product.name
            unit_price = item_data.get("unit_price")
            if unit_price is None:
                unit_price = product.sale_price
            quantity = item_data["quantity"]
            subtotal = quantity * unit_price
            QuotationItem.objects.create(
                quotation=quotation,
                product=product,
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=subtotal,
            )
            total += subtotal
        quotation.total = total
        quotation.save()

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        quotation = Quotation.objects.create(**validated_data)
        self._save_items(quotation, items_data)
        return quotation

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items_data is not None:
            self._save_items(instance, items_data)
        return instance
