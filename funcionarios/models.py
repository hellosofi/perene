from django.db import models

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

    def __str__(self):
        return self.titulo
