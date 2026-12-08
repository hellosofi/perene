from django.db import models
from django.db.models import F, Q
from django.utils import timezone

# Create your models here.

class TarefaQuerySet(models.QuerySet):
    # pendentes até hoje (com as atrasadas de outros dias) e as feitas hoje
    def de_hoje(self):
        hoje = timezone.localdate()
        return self.filter(
            Q(concluida=False, data__lte=hoje) | Q(concluida=True, concluida_em__date=hoje)
        ).em_ordem()

    # pendentes marcadas para depois de hoje
    def proximos_dias(self):
        return self.filter(concluida=False, data__gt=timezone.localdate()).em_ordem()

    def em_ordem(self):
        return self.order_by('data', F('horario').asc(nulls_last=True), 'pk')


class Tarefa(models.Model):
    titulo = models.CharField(max_length=200)
    area = models.CharField(max_length=100, blank=True)
    
    responsavel = models.ForeignKey(
        'perene.Perfil', null=True, blank=True, on_delete=models.SET_NULL, related_name='tarefas'
    )
    
    data = models.DateField(default=timezone.localdate)
    horario = models.TimeField(null=True, blank=True)
    concluida = models.BooleanField(default=False) # < ------------ 
    concluida_em = models.DateTimeField(null=True, blank=True, editable=False)
    mercado = models.ForeignKey(                                  # NOVO
        'perene.Mercado', on_delete=models.CASCADE,
        related_name='tarefas',
    )

    objects = TarefaQuerySet.as_manager()

    # guarda quando foi feita; se reabrir, limpa
    def save(self, *args, **kwargs):
        if not self.concluida:
            self.concluida_em = None
        elif not self.concluida_em:
            self.concluida_em = timezone.now()
        super().save(*args, **kwargs)

    # não foi feita e já passou o dia, ou o horário de hoje
    @property
    def atrasada(self):
        agora = timezone.localtime()
        if self.concluida or self.data > agora.date():
            return False
        return self.data < agora.date() or bool(self.horario and self.horario < agora.time())

    # ex.: "até 14:00"; se não for de hoje, "07/12 até 14:00"
    @property
    def prazo(self):
        dia = '' if self.data == timezone.localdate() else f'{self.data:%d/%m}'
        hora = f'até {self.horario:%H:%M}' if self.horario else ''
        return f'{dia} {hora}'.strip() or 'sem horário'

    def __str__(self):
        return self.titulo
