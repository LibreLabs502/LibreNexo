from decimal import Decimal

from rest_framework import serializers

from .models import Lot, InventoryMovement


class LotSerializer(serializers.ModelSerializer):
    current_quantity = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    unit_cost = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )

    class Meta:
        model = Lot
        fields = [
            "id",
            "company",
            "product",
            "warehouse",
            "purchase_item",
            "code",
            "initial_quantity",
            "total_cost",
            "sale_price",
            "entry_date",
            "notes",
            "current_quantity",
            "unit_cost",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "purchase_item", "created_at", "updated_at"]

    def validate(self, attrs):
        company = attrs.get("company") or getattr(self.instance, "company", None)
        product = attrs.get("product") or getattr(self.instance, "product", None)
        warehouse = attrs.get("warehouse") or getattr(self.instance, "warehouse", None)
        if company and product and product.company_id != company.id:
            raise serializers.ValidationError(
                {"product": "Product must belong to the same company."}
            )
        if company and warehouse and warehouse.company_id != company.id:
            raise serializers.ValidationError(
                {"warehouse": "Warehouse must belong to the same company."}
            )
        return attrs


class InventoryMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryMovement
        fields = [
            "id",
            "lot",
            "created_by",
            "type",
            "quantity",
            "date",
            "reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def validate(self, attrs):
        lot = attrs.get("lot") or getattr(self.instance, "lot", None)
        movement_type = attrs.get("type") or getattr(self.instance, "type", None)
        quantity = attrs.get("quantity")
        if quantity is None and self.instance is not None:
            quantity = self.instance.quantity

        # Normalize the sign according to the movement type.
        if movement_type == InventoryMovement.MovementType.INBOUND:
            quantity = abs(quantity)
        elif movement_type == InventoryMovement.MovementType.OUTBOUND:
            quantity = -abs(quantity)
        attrs["quantity"] = quantity

        # Stock can never go negative.
        if lot is not None and quantity is not None:
            projected = lot.current_quantity + quantity
            if projected < 0:
                raise serializers.ValidationError(
                    {"quantity": "Insufficient stock for this movement."}
                )
        return attrs
