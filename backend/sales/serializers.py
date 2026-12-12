from rest_framework import serializers

from .models import Sale, SaleItem


class SaleItemSerializer(serializers.ModelSerializer):
    # Optional: defaults to the lot's (or product's) sale price when omitted.
    unit_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False
    )

    class Meta:
        model = SaleItem
        fields = [
            "id",
            "product",
            "lot",
            "description",
            "quantity",
            "unit_price",
            "subtotal",
        ]
        read_only_fields = ["id", "subtotal"]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True)

    class Meta:
        model = Sale
        fields = [
            "id",
            "company",
            "customer",
            "quotation",
            "warehouse",
            "created_by",
            "number",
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
        customer = attrs.get("customer") or getattr(self.instance, "customer", None)
        warehouse = attrs.get("warehouse") or getattr(self.instance, "warehouse", None)
        quotation = attrs.get("quotation") or getattr(self.instance, "quotation", None)

        if company and customer and customer.company_id != company.id:
            raise serializers.ValidationError(
                {"customer": "Customer must belong to the same company."}
            )
        if company and warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError(
                {"warehouse": "Warehouse must belong to the same company."}
            )
        if company and quotation and quotation.company_id != company.id:
            raise serializers.ValidationError(
                {"quotation": "Quotation must belong to the same company."}
            )

        for item in attrs.get("items", []):
            product = item.get("product")
            lot = item.get("lot")
            if company and product and product.company_id != company.id:
                raise serializers.ValidationError(
                    {"items": "All products must belong to the same company."}
                )
            if company and lot and lot.company_id != company.id:
                raise serializers.ValidationError(
                    {"items": "All lots must belong to the same company."}
                )
            if lot and product and lot.product_id != product.id:
                raise serializers.ValidationError(
                    {"items": "Each lot must match its product."}
                )
        return attrs

    def _save_items(self, sale, items_data):
        sale.items.all().delete()
        total = 0
        for item_data in items_data:
            product = item_data["product"]
            lot = item_data["lot"]
            description = item_data.get("description") or product.name
            unit_price = item_data.get("unit_price")
            if unit_price is None:
                unit_price = lot.sale_price or product.sale_price
            quantity = item_data["quantity"]
            subtotal = quantity * unit_price
            SaleItem.objects.create(
                sale=sale,
                product=product,
                lot=lot,
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                subtotal=subtotal,
            )
            total += subtotal
        sale.total = total
        sale.save()

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        sale = Sale.objects.create(**validated_data)
        self._save_items(sale, items_data)
        return sale

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if items_data is not None:
            self._save_items(instance, items_data)
        return instance
