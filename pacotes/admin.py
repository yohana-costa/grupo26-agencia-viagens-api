from django.contrib import admin
from .models import Pacote


@admin.register(Pacote)
class PacoteAdmin(admin.ModelAdmin):
    list_display = ('destino', 'preco', 'data_saida', 'vagas_disponiveis', 'ativo')
    list_filter = ('ativo', 'data_saida')
    search_fields = ('destino', 'descricao')
