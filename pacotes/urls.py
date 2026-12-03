from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PacoteViewSet, resumo

router = DefaultRouter()
router.register(r"pacotes", PacoteViewSet, basename="pacote")

urlpatterns = [
    path("pacotes/resumo/", resumo, name="pacote-resumo"),
    path("", include(router.urls)),
]
