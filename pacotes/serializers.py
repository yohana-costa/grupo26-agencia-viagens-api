from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import Cliente, Destino, Pacote, Reserva


class DestinoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destino
        fields = ["id", "cidade", "pais", "descricao", "atracoes"]
        read_only_fields = ["id"]

    def validate(self, attrs):
        cidade = attrs.get(
            "cidade", self.instance.cidade if self.instance else None
        )
        pais = attrs.get("pais", self.instance.pais if self.instance else None)
        if cidade and pais:
            qs = Destino.objects.filter(
                cidade__iexact=cidade.strip(), pais__iexact=pais.strip()
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Já existe um destino cadastrado com esta cidade e país."
                )
        return attrs


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "nome", "cpf", "passaporte", "telefone"]
        read_only_fields = ["id"]

    def validate_cpf(self, value: str) -> str:
        cpf = (value or "").strip()
        if not cpf.isdigit() or len(cpf) != 11:
            raise serializers.ValidationError(
                "O CPF deve conter exatamente 11 dígitos numéricos."
            )
        return cpf


class PacoteSerializer(serializers.ModelSerializer):
    destino = serializers.PrimaryKeyRelatedField(
        queryset=Destino.objects.all(),
        error_messages={
            "does_not_exist": "Destino não encontrado. Informe um ID válido.",
            "incorrect_type": "O campo destino deve ser um ID numérico válido.",
        },
    )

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


class ReservaSerializer(serializers.ModelSerializer):
    pacote = serializers.PrimaryKeyRelatedField(
        queryset=Pacote.objects.all(),
        error_messages={
            "does_not_exist": "Pacote não encontrado. Informe um ID válido.",
            "incorrect_type": "O campo pacote deve ser um ID numérico válido.",
        },
    )
    cliente = serializers.PrimaryKeyRelatedField(
        queryset=Cliente.objects.all(),
        error_messages={
            "does_not_exist": "Cliente não encontrado. Informe um ID válido.",
            "incorrect_type": "O campo cliente deve ser um ID numérico válido.",
        },
    )

    class Meta:
        model = Reserva
        fields = [
            "id",
            "pacote",
            "cliente",
            "quantidade_pessoas",
            "valor_total",
            "data_reserva",
            "status",
        ]
        read_only_fields = ["id", "data_reserva"]

    def validate_quantidade_pessoas(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError(
                "A quantidade de pessoas deve ser de pelo menos 1."
            )
        return value

    def validate_valor_total(self, value: Decimal) -> Decimal:
        if value <= Decimal("0.00"):
            raise serializers.ValidationError(
                "O valor total da reserva deve ser maior que zero."
            )
        return value


class ReservaInputSerializer(serializers.Serializer):
    quantidade = serializers.IntegerField(
        default=1,
        min_value=1,
        error_messages={
            "min_value": "A quantidade de vagas para reserva deve ser pelo menos 1.",
            "invalid": "Informe um número inteiro válido para a quantidade.",
        },
    )
