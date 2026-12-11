from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import QuotationView

router = DefaultRouter()

router.register("quotation", QuotationView, basename="quotation")

urlpatterns = [
    path("", include(router.urls)),
]
