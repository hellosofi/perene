from django.contrib import admin

# Register your models here.

from django.contrib import admin

from .models import Tarefa


@admin.register(Tarefa)
class TarefaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'responsavel', 'data', 'horario', 'concluida')
    list_filter = ('concluida', 'data', 'responsavel')