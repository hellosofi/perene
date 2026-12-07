from django.db import models
from django.utils import timezone

# Create your models here.

class Tarefa(models.Model):
    titulo = models.CharField(max_length=200)
    area = models.CharField(max_length=100, blank=True)
    
    responsavel = models.ForeignKey(
        'perene.Perfil', null=True, blank=True, on_delete=models.SET_NULL, related_name='tarefas'
    )
    
    horario = models.TimeField(null=True, blank=True)
    concluida = models.BooleanField(default=False) # < ------------ 
    mercado = models.ForeignKey(                                  # NOVO
        'perene.Mercado', on_delete=models.CASCADE,
        null=True, blank=True, related_name='tarefas',
    )

    @property
    def atrasada(self):
        """Sem campo de data: o horário de hoje já passou e a tarefa não foi feita."""
        return bool(not self.concluida and self.horario and self.horario < timezone.localtime().time())

    def __str__(self):
        return self.titulo
