from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ClienteViewSet,
    DestinoViewSet,
    PacoteViewSet,
    ReservaViewSet,
    resumo,
)

router = DefaultRouter()
router.register(r"pacotes", PacoteViewSet, basename="pacote")
router.register(r"destinos", DestinoViewSet, basename="destino")
router.register(r"clientes", ClienteViewSet, basename="cliente")
router.register(r"reservas", ReservaViewSet, basename="reserva")

urlpatterns = [
    path("pacotes/resumo/", resumo, name="pacote-resumo"),
    path("", include(router.urls)),
]
