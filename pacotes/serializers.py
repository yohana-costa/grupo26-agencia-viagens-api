from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Pacote


class PacoteSerializer(serializers.ModelSerializer):
    """Serialização e validação de regras de negócio dos pacotes turísticos."""

    class Meta:
        model = Pacote
        fields = [
            "id",
            "destino",
            "descricao",
            "preco",
            "data_saida",
            "duracao_dias",
            "vagas_total",
            "vagas_disponiveis",
            "ativo",
            "criado_em",
        ]
        read_only_fields = ["id", "criado_em"]

    def validate_destino(self, value: str) -> str:
        texto = (value or "").strip()
        if len(texto) < 2:
            raise serializers.ValidationError(
                "O destino deve conter pelo menos 2 caracteres."
            )
        return texto

    def validate_preco(self, value: Decimal) -> Decimal:
        if value <= Decimal("0.00"):
            raise serializers.ValidationError(
                "O preço do pacote deve ser maior que zero."
            )
        return value

    def validate_data_saida(self, value):
        mudou_data = self.instance is None or value != self.instance.data_saida
        if mudou_data and value <= timezone.localdate():
            raise serializers.ValidationError(
                "A data de saída deve estar no futuro."
            )
        return value

    def validate_duracao_dias(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError(
                "A duração da viagem deve ser de pelo menos 1 dia."
            )
        return value

    def validate_vagas_total(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError(
                "O total de vagas deve ser de pelo menos 1 vaga."
            )
        return value

    def validate(self, attrs):
        total = attrs.get(
            "vagas_total",
            self.instance.vagas_total if self.instance else None,
        )
        disponiveis = attrs.get(
            "vagas_disponiveis",
            self.instance.vagas_disponiveis if self.instance else None,
        )

        if total is not None and disponiveis is not None and disponiveis > total:
            raise serializers.ValidationError(
                {
                    "vagas_disponiveis": (
                        "O número de vagas disponíveis não pode ser maior "
                        "que o total de vagas."
                    )
                }
            )
        return attrs


class ReservaInputSerializer(serializers.Serializer):
    quantidade = serializers.IntegerField(
        default=1,
        min_value=1,
        error_messages={
            "min_value": "A quantidade de vagas para reserva deve ser pelo menos 1.",
            "invalid": "Informe um número inteiro válido para a quantidade.",
        },
    )
