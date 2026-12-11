from django.db import models


class Destino(models.Model):
    cidade = models.CharField(max_length=80)
    pais = models.CharField(max_length=60)
    descricao = models.TextField()
    atracoes = models.TextField(blank=True)

    class Meta:
        ordering = ["cidade", "pais"]
        constraints = [
            models.UniqueConstraint(
                fields=["cidade", "pais"],
                name="unique_destino_cidade_pais",
            )
        ]

    def __str__(self):
        return f"{self.cidade} - {self.pais}"


class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    cpf = models.CharField(max_length=11, unique=True)
    passaporte = models.CharField(max_length=20, blank=True)
    telefone = models.CharField(max_length=15)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} ({self.cpf})"


class Pacote(models.Model):
    destino = models.ForeignKey(
        Destino,
        on_delete=models.PROTECT,
        related_name="pacotes",
    )
    descricao = models.TextField(blank=True)
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    data_saida = models.DateField()
    duracao_dias = models.PositiveIntegerField()
    vagas_total = models.PositiveIntegerField()
    vagas_disponiveis = models.PositiveIntegerField()
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data_saida", "id"]

    def __str__(self):
        return f"{self.destino} - {self.data_saida}"


class Reserva(models.Model):
    STATUS_CHOICES = [
        ("confirmada", "Confirmada"),
        ("cancelada", "Cancelada"),
        ("concluida", "Concluída"),
    ]

    pacote = models.ForeignKey(
        Pacote,
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="reservas",
    )
    quantidade_pessoas = models.PositiveIntegerField()
    valor_total = models.DecimalField(max_digits=10, decimal_places=2)
    data_reserva = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="confirmada",
    )

    class Meta:
        ordering = ["-data_reserva"]

    def __str__(self):
        return f"Reserva #{self.id} - {self.cliente.nome} ({self.pacote.destino})"
