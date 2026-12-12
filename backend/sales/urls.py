from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import SaleView

router = DefaultRouter()

router.register("sale", SaleView, basename="sale")

urlpatterns = [
    path("", include(router.urls)),
]
