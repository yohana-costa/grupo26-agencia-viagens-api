from dataclasses import dataclass
from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Count, Max, Min, Q, Sum
from django.db.models.functions import Coalesce

from .models import Destino, Pacote


class ReservaConflitoError(Exception):
    """Erro disparado quando uma reserva não pode ser concluída."""

    def __init__(self, mensagem: str, detalhes: dict | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes or {}


@dataclass(frozen=True)
class ResultadoResumo:
    total_pacotes: int
    pacotes_ativos: int
    pacotes_inativos: int
    pacotes_esgotados: int
    total_vagas: int
    vagas_disponiveis: int
    vagas_ocupadas: int
    preco_medio: str | None
    menor_preco: str | None
    maior_preco: str | None
    pacotes_por_destino: list

    def to_dict(self) -> dict:
        return {
            "total_pacotes": self.total_pacotes,
            "pacotes_ativos": self.pacotes_ativos,
            "pacotes_inativos": self.pacotes_inativos,
            "pacotes_esgotados": self.pacotes_esgotados,
            "total_vagas": self.total_vagas,
            "vagas_disponiveis": self.vagas_disponiveis,
            "vagas_ocupadas": self.vagas_ocupadas,
            "preco_medio": self.preco_medio,
            "menor_preco": self.menor_preco,
            "maior_preco": self.maior_preco,
            "pacotes_por_destino": self.pacotes_por_destino,
        }


def reservar_vagas(pacote_id: int, quantidade: int) -> Pacote:
    """Decrementa vagas disponíveis de forma atômica, evitando overbooking."""
    with transaction.atomic():
        pacote = Pacote.objects.select_for_update().get(pk=pacote_id)

        if not pacote.ativo:
            raise ReservaConflitoError(
                "Este pacote está inativo e não aceita novas reservas.",
                {"ativo": False},
            )

        if quantidade > pacote.vagas_disponiveis:
            raise ReservaConflitoError(
                "Não há vagas suficientes disponíveis para realizar a reserva.",
                {
                    "vagas_disponiveis": pacote.vagas_disponiveis,
                    "quantidade_solicitada": quantidade,
                },
            )

        pacote.vagas_disponiveis -= quantidade
        pacote.save(update_fields=["vagas_disponiveis"])
        return pacote


def _fmt_moeda(valor) -> str | None:
    return f"{Decimal(valor):.2f}" if valor is not None else None


def obter_resumo_operacional() -> dict:
    """Agrega estatísticas de pacotes, ocupação, preços e totais por destino."""
    dados = Pacote.objects.aggregate(
        total_pacotes=Count("id"),
        pacotes_ativos=Count("id", filter=Q(ativo=True)),
        pacotes_inativos=Count("id", filter=Q(ativo=False)),
        pacotes_esgotados=Count("id", filter=Q(vagas_disponiveis=0)),
        total_vagas=Coalesce(Sum("vagas_total"), 0),
        vagas_disponiveis=Coalesce(Sum("vagas_disponiveis"), 0),
        preco_medio=Avg("preco"),
        menor_preco=Min("preco"),
        maior_preco=Max("preco"),
    )

    por_destino = list(
        Destino.objects.annotate(total_pacotes=Count("pacotes"))
        .values("id", "cidade", "pais", "total_pacotes")
        .order_by("-total_pacotes", "cidade")
    )

    resumo = ResultadoResumo(
        total_pacotes=dados["total_pacotes"],
        pacotes_ativos=dados["pacotes_ativos"],
        pacotes_inativos=dados["pacotes_inativos"],
        pacotes_esgotados=dados["pacotes_esgotados"],
        total_vagas=dados["total_vagas"],
        vagas_disponiveis=dados["vagas_disponiveis"],
        vagas_ocupadas=dados["total_vagas"] - dados["vagas_disponiveis"],
        preco_medio=_fmt_moeda(dados["preco_medio"]),
        menor_preco=_fmt_moeda(dados["menor_preco"]),
        maior_preco=_fmt_moeda(dados["maior_preco"]),
        pacotes_por_destino=por_destino,
    )
    return resumo.to_dict()
