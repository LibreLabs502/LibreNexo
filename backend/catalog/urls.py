from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import CategoryView, ProductView, WarehouseView

router = DefaultRouter()

router.register("category", CategoryView, basename="category")
router.register("product", ProductView, basename="product")
router.register("warehouse", WarehouseView, basename="warehouse")

urlpatterns = [
    path("", include(router.urls)),
]
