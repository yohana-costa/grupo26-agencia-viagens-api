from django.db import models


class Pacote(models.Model):
    destino = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)
    preco = models.DecimalField(max_digits=10, decimal_places=2)
    data_saida = models.DateField()
    duracao_dias = models.PositiveIntegerField()
    vagas_total = models.PositiveIntegerField()
    vagas_disponiveis = models.PositiveIntegerField()
    ativo = models.BooleanField(default=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['data_saida']

    def __str__(self):
        return f"{self.destino} - saída em {self.data_saida:%d/%m/%Y}"
