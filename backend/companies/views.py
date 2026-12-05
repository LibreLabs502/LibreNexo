from rest_framework import viewsets
from .serializers import CompanieSerializer
from .models import Company
from rest_framework.permissions import IsAuthenticated


class CompanyView(viewsets.ModelViewSet):
    serializer_class = CompanieSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Company.objects.all()
