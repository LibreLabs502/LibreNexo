from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from companies.models import Membership
from .models import Contact
from .serializers import ContactSerializer


class ContactView(viewsets.ModelViewSet):
    serializer_class = ContactSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Un usuario solo ve los contactos de las empresas de las que es miembro.
        return Contact.objects.filter(
            company__membership__user=self.request.user
        ).distinct()

    def _empresa_ids_usuario(self, user):
        return set(
            Membership.objects.filter(user=user).values_list(
                "company_id", flat=True
            )
        )

    def _empresa_id_de_datos(self, validated_data, instance=None):
        empresa = validated_data.get("company")
        if empresa is None and instance is not None:
            empresa = instance.company
        if empresa is None:
            return None
        return empresa.pk if hasattr(empresa, "pk") else empresa

    def perform_create(self, serializer):
        user = self.request.user
        empresa_id = self._empresa_id_de_datos(serializer.validated_data)
        if empresa_id not in self._empresa_ids_usuario(user):
            raise PermissionDenied(
                "No eres miembro de la empresa indicada."
            )
        serializer.save()

    def perform_update(self, serializer):
        user = self.request.user
        empresa_id = self._empresa_id_de_datos(
            serializer.validated_data, serializer.instance
        )
        if empresa_id not in self._empresa_ids_usuario(user):
            raise PermissionDenied(
                "No eres miembro de la empresa indicada."
            )
        serializer.save()
