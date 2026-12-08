from django.contrib import admin

from django.contrib import admin
from .models import Baixa, Produto, Lote

class LoteInline(admin.TabularInline):
    model = Lote
    extra = 1

@admin.register(Produto)
class ProdutoAdmin(admin.ModelAdmin):
    list_display = ('nome', 'codigo', 'categoria', 'quantidade_total')
    inlines = [LoteInline]

@admin.register(Baixa)
class BaixaAdmin(admin.ModelAdmin):
    list_display = ('lote', 'quantidade', 'motivo', 'autor', 'criada_em')
    list_filter = ('motivo',)

    # só consulta: mudar aqui não devolve a quantidade ao lote
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
