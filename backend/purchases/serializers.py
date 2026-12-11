from rest_framework import serializers

from .models import Purchase, PurchaseItem


class PurchaseItemSerializer(serializers.ModelSerializer):
    # Optional: defaults to the product's purchase price when not provided.
    unit_cost = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False
    )

    class Meta:
        model = PurchaseItem
        fields = ["id", "product", "description", "quantity", "unit_cost", "subtotal"]
        read_only_fields = ["id", "subtotal"]


class PurchaseSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(many=True)

    class Meta:
        model = Purchase
        fields = [
            "id",
            "company",
            "supplier",
            "warehouse",
            "created_by",
            "number",
            "supplier_reference",
            "date",
            "status",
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
        supplier = attrs.get("supplier") or getattr(self.instance, "supplier", None)
        warehouse = attrs.get("warehouse") or getattr(self.instance, "warehouse", None)
        if company and supplier and supplier.company_id != company.id:
            raise serializers.ValidationError(
                {"supplier": "Supplier must belong to the same company."}
            )
        if company and warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError(
                {"warehouse": "Warehouse must belong to the same company."}
            )
        for item in attrs.get("items", []):
            product = item.get("product")
            if company and product and product.company_id != company.id:
                raise serializers.ValidationError(
                    {"items": "All products must belong to the same company."}
                )
        return attrs

    def _save_items(self, purchase, items_data):
        purchase.items.all().delete()
        total = 0
        for item_data in items_data:
            product = item_data["product"]
            description = item_data.get("description") or product.name
            unit_cost = item_data.get("unit_cost")
            if unit_cost is None:
                unit_cost = product.purchase_price
            quantity = item_data["quantity"]
            subtotal = quantity * unit_cost
            PurchaseItem.objects.create(
                purchase=purchase,
                product=product,
                description=description,
                quantity=quantity,
                unit_cost=unit_cost,
                subtotal=subtotal,
            )
            total += subtotal
        purchase.total = total
        purchase.save()

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        purchase = Purchase.objects.create(**validated_data)
        self._save_items(purchase, items_data)
        return purchase

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items_data is not None:
            self._save_items(instance, items_data)
        return instance
