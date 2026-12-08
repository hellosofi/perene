from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

from datetime import timedelta
from django.utils import timezone

# novo banco de dados

SITUACOES = {
    'ok': 'Tudo certo',
    'atencao': 'Atenção',
    'critico': 'Crítico',
    'sem_lotes': 'Sem lotes',
}


# soma ignorando avariado e vencido
def somar_para_vender(lotes):
    return sum(lote.quantidade for lote in lotes if lote.pode_vender)


class Produto(models.Model):

    # informações sobre produto
    nome = models.CharField(max_length=200)
    codigo = models.CharField(max_length=50, blank=True)
    categoria = models.CharField(max_length=100, blank=True)
    detalhe = models.TextField(blank=True)
    unidade = models.CharField(max_length=50, blank=True)
    estoque_minimo = models.PositiveIntegerField(default=0)
    dias_alerta = models.PositiveIntegerField(default=7)    
    mercado = models.ForeignKey(                                  
        'perene.Mercado', on_delete=models.CASCADE,
        related_name='produtos',
    )
    def __str__(self):
        return f'[{self.codigo}] {self.nome}'


    # p chamar os métodos

    
    @property                                  # 4 espaços de recuo
    def quantidade_total(self):
        return self.lotes.aggregate(t=Sum('quantidade'))['t'] or 0

    @property
    def quantidade_para_vender(self):
        return somar_para_vender(self.lotes.all())

    @property
    def abaixo_do_minimo(self):
        # mínimo 0 nunca avisa, porque a quantidade nunca é menor que 0
        return self.quantidade_para_vender < self.estoque_minimo

    @property
    def situacao(self):
        gravidade = {'ok': 0, 'atencao': 1, 'critico': 2}
        situacoes = [lote.situacao for lote in self.lotes.all()]
        if not situacoes:
            return 'sem_lotes'
        return max(situacoes, key=gravidade.get)

    @property
    def situacao_label(self):
        return SITUACOES[self.situacao]


# esconde os lotes que já acabaram
class LotesEmEstoque(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(quantidade__gt=0)


class Lote(models.Model):
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name='lotes')
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    validade = models.DateField(null=True, blank=True)
    local = models.CharField(max_length=100)
    observacao = models.TextField(blank=True)
    avariado = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    objects = LotesEmEstoque()
    todos = models.Manager()  # inclui os que acabaram

    def __str__(self):
        return f'{self.produto.nome}: {self.quantidade} ({self.local})'

    @property
    def pode_vender(self):
        vencido = self.validade is not None and self.validade < timezone.localdate()
        return not self.avariado and not vencido

    @property
    def vence_logo(self):
        limite = timezone.localdate() + timedelta(days=self.produto.dias_alerta)
        return self.pode_vender and self.validade is not None and self.validade <= limite

    @property
    def situacao(self):
        return self.calcular_situacao(self.produto.abaixo_do_minimo)

    # a regra da situação fica só aqui
    def calcular_situacao(self, estoque_baixo):
        if not self.pode_vender:
            return 'critico'

        if self.vence_logo or estoque_baixo:
            return 'atencao'

        return 'ok'
    
    @property
    def situacao_label(self):
        return SITUACOES[self.situacao]

    @property
    def prazo_texto(self):
        # etiquetas
        if self.avariado:
            return 'avariado'
        if not self.validade:
            return 'sem validade'
        dias = (self.validade - timezone.localdate()).days
        if dias < 0:
            return f'venceu há {-dias} dia(s)'
        if dias == 0:
            return 'vence hoje'
        return f'vence em {dias} dia(s)'


# registro do que saiu do lote
class Baixa(models.Model):
    MOTIVO_CHOICES = [
        ('vendido', 'Vendido'),
        ('vencido', 'Venceu'),
        ('avariado', 'Avariado'),
        ('outro', 'Outro motivo'),
    ]

    lote = models.ForeignKey(Lote, on_delete=models.CASCADE, related_name='baixas')
    quantidade = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    motivo = models.CharField(max_length=20, choices=MOTIVO_CHOICES)
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='baixas'
    )
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criada_em']

    def __str__(self):
        return f'{self.lote.produto.nome}: -{self.quantidade} ({self.get_motivo_display()})'
