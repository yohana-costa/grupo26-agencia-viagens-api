from decimal import Decimal, InvalidOperation

from rest_framework import filters, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import Pacote
from .pagination import PacotePagination
from .serializers import PacoteSerializer, ReservaInputSerializer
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


class PacoteViewSet(viewsets.ModelViewSet):
    """Gerencia o ciclo completo de pacotes turísticos e suas reservas."""

    queryset = Pacote.objects.all()
    serializer_class = PacoteSerializer
    pagination_class = PacotePagination
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("destino", "descricao")
    ordering_fields = (
        "data_saida",
        "preco",
        "duracao_dias",
        "vagas_disponiveis",
        "criado_em",
    )
    ordering = ("data_saida",)

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        if destino := params.get("destino", "").strip():
            qs = qs.filter(destino__icontains=destino)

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
