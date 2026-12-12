from rest_framework import serializers

from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "company",
            "sale",
            "purchase",
            "created_by",
            "type",
            "amount",
            "method",
            "date",
            "reference",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def validate(self, attrs):
        company = attrs.get("company") or getattr(self.instance, "company", None)
        sale = attrs.get("sale") if "sale" in attrs else getattr(self.instance, "sale", None)
        purchase = (
            attrs.get("purchase")
            if "purchase" in attrs
            else getattr(self.instance, "purchase", None)
        )

        # A payment must reference exactly one of sale or purchase (never both,
        # never neither).
        if bool(sale) == bool(purchase):
            raise serializers.ValidationError(
                "A payment must reference exactly one of sale or purchase."
            )

        if company and sale and sale.company_id != company.id:
            raise serializers.ValidationError(
                {"sale": "Sale must belong to the same company."}
            )
        if company and purchase and purchase.company_id != company.id:
            raise serializers.ValidationError(
                {"purchase": "Purchase must belong to the same company."}
            )

        amount = attrs.get("amount")
        if amount is not None and amount <= 0:
            raise serializers.ValidationError(
                {"amount": "Amount must be greater than zero."}
            )
        return attrs
