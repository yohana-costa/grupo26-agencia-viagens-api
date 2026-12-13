from django.contrib import admin
from .models import Cliente, Destino, Pacote, Reserva


class ReservaInline(admin.TabularInline):
    model = Reserva
    extra = 0
    readonly_fields = ("data_reserva",)


@admin.register(Destino)
class DestinoAdmin(admin.ModelAdmin):
    list_display = ("id", "cidade", "pais")
    list_filter = ("pais",)
    search_fields = ("cidade", "pais", "atracoes")


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "cpf", "telefone", "passaporte")
    search_fields = ("nome", "cpf", "passaporte", "telefone")
    list_filter = ("reservas__status",)


@admin.register(Pacote)
class PacoteAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "destino",
        "preco",
        "data_saida",
        "duracao_dias",
        "vagas_disponiveis",
        "vagas_total",
        "ativo",
    )
    list_filter = ("ativo", "data_saida", "destino__pais")
    search_fields = ("destino__cidade", "destino__pais", "descricao")
    inlines = [ReservaInline]


@admin.register(Reserva)
class ReservaAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "pacote",
        "cliente",
        "quantidade_pessoas",
        "valor_total",
        "status",
        "data_reserva",
    )
    list_filter = ("status", "data_reserva")
    search_fields = ("cliente__nome", "cliente__cpf", "pacote__destino__cidade")
