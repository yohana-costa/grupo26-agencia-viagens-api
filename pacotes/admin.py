from django.contrib import admin

from .models import Pacote


@admin.register(Pacote)
class PacoteAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "destino",
        "preco_formatado",
        "data_saida",
        "duracao_dias",
        "ocupacao",
        "ativo",
    )
    list_filter = ("ativo", "data_saida")
    search_fields = ("destino", "descricao")
    ordering = ("data_saida",)
    date_hierarchy = "data_saida"
    list_per_page = 25

    @admin.display(description="Preço", ordering="preco")
    def preco_formatado(self, obj: Pacote) -> str:
        valor = f"{obj.preco:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {valor}"

    @admin.display(description="Vagas (disp./total)", ordering="vagas_disponiveis")
    def ocupacao(self, obj: Pacote) -> str:
        return f"{obj.vagas_disponiveis} / {obj.vagas_total}"
