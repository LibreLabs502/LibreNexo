from rest_framework.routers import DefaultRouter
from .views import CompanyView
from django.urls import path, include

router = DefaultRouter()

router.register("company", CompanyView, basename="company")

urlpatterns = [
    path("", include(router.urls)),
]
