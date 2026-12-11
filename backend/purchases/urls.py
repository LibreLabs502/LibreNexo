from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import PurchaseView

router = DefaultRouter()

router.register("purchase", PurchaseView, basename="purchase")

urlpatterns = [
    path("", include(router.urls)),
]
