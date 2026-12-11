from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import LotView, InventoryMovementView

router = DefaultRouter()

router.register("lot", LotView, basename="lot")
router.register("movement", InventoryMovementView, basename="movement")

urlpatterns = [
    path("", include(router.urls)),
]
