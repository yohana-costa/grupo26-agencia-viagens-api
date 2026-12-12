from decimal import Decimal, InvalidOperation

from django.db.models.deletion import ProtectedError
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Cliente, Destino, Pacote, Reserva
from .pagination import PacotePagination
from .serializers import (
    ClienteSerializer,
    DestinoSerializer,
    PacoteSerializer,
    ReservaInputSerializer,
    ReservaSerializer,
)
from .services import (
    ReservaConflitoError,
    obter_resumo_operacional,
    reservar_vagas,
)


def _parse_bool_param(valor: str, campo: str) -> bool:
    normalizado = valor.strip().lower()
    if normalizado in {"true", "1", "sim"}:
        return True
    if normalizado in {"false", "0", "nao", "não"}:
        return False
    raise ValidationError({campo: f"Use 'true' ou 'false' para o filtro {campo}."})


class ProtectedDestroyMixin:
    protected_message = (
        "Não é possível apagar este registro pois ele está em uso."
    )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            self.perform_destroy(instance)
        except ProtectedError:
            return Response(
                {"erro": self.protected_message},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class DestinoViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Destino.objects.all()
    serializer_class = DestinoSerializer
    pagination_class = PacotePagination
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("cidade", "pais")
    ordering_fields = ("cidade", "pais")
    ordering = ("cidade", "pais")
    protected_message = (
        "Não é possível apagar este destino pois existem pacotes vinculados a ele."
    )


class ClienteViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer
    pagination_class = PacotePagination
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("nome", "cpf")
    ordering_fields = ("nome",)
    ordering = ("nome",)
    protected_message = (
        "Não é possível apagar este cliente pois existem reservas vinculadas a ele."
    )


class ReservaViewSet(viewsets.ModelViewSet):
    queryset = Reserva.objects.select_related("pacote", "cliente").all()
    serializer_class = ReservaSerializer
    pagination_class = PacotePagination
    filter_backends = (filters.OrderingFilter,)
    ordering_fields = ("data_reserva", "valor_total", "status")
    ordering = ("-data_reserva",)

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        if status_param := params.get("status", "").strip():
            qs = qs.filter(status=status_param)

        if pacote_raw := params.get("pacote", "").strip():
            if not pacote_raw.isdigit():
                raise ValidationError(
                    {"pacote": "Informe um ID numérico válido para o filtro pacote."}
                )
            qs = qs.filter(pacote_id=int(pacote_raw))

        if cliente_raw := params.get("cliente", "").strip():
            if not cliente_raw.isdigit():
                raise ValidationError(
                    {"cliente": "Informe um ID numérico válido para o filtro cliente."}
                )
            qs = qs.filter(cliente_id=int(cliente_raw))

        return qs


class PacoteViewSet(ProtectedDestroyMixin, viewsets.ModelViewSet):
    queryset = Pacote.objects.select_related("destino").all()
    serializer_class = PacoteSerializer
    pagination_class = PacotePagination
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("destino__cidade", "descricao")
    ordering_fields = (
        "data_saida",
        "preco",
        "duracao_dias",
        "vagas_disponiveis",
        "criado_em",
    )
    ordering = ("data_saida",)
    protected_message = (
        "Não é possível apagar este pacote pois existem reservas vinculadas a ele."
    )

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        if destino_raw := params.get("destino", "").strip():
            if not destino_raw.isdigit():
                raise ValidationError(
                    {"destino": "Informe um ID numérico válido para o filtro destino."}
                )
            qs = qs.filter(destino_id=int(destino_raw))

        if preco_max_raw := params.get("preco_max", "").strip():
            try:
                preco_max = Decimal(preco_max_raw.replace(",", "."))
            except InvalidOperation as exc:
                raise ValidationError(
                    {
                        "preco_max": (
                            "Informe um valor numérico válido para preco_max "
                            "(ex.: 3500.00)."
                        )
                    }
                ) from exc
            if preco_max < 0:
                raise ValidationError(
                    {"preco_max": "O preço máximo não pode ser negativo."}
                )
            qs = qs.filter(preco__lte=preco_max)

        if ativo_raw := params.get("ativo", "").strip():
            qs = qs.filter(ativo=_parse_bool_param(ativo_raw, "ativo"))

        if disp_raw := params.get("apenas_disponiveis", "").strip():
            if _parse_bool_param(disp_raw, "apenas_disponiveis"):
                qs = qs.filter(vagas_disponiveis__gt=0)

        return qs

    @action(detail=True, methods=["post"], url_path="reservar")
    def reservar(self, request, pk=None):
        entrada = ReservaInputSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)

        pacote_alvo = self.get_object()
        try:
            atualizado = reservar_vagas(
                pacote_id=pacote_alvo.pk,
                quantidade=entrada.validated_data["quantidade"],
            )
        except ReservaConflitoError as exc:
            return Response(
                {"erro": exc.mensagem, **exc.detalhes},
                status=status.HTTP_409_CONFLICT,
            )

        return Response(
            self.get_serializer(atualizado).data,
            status=status.HTTP_200_OK,
        )


@api_view(["GET"])
def resumo(request):
    return Response(obter_resumo_operacional(), status=status.HTTP_200_OK)
