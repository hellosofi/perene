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
        null=True, blank=True, related_name='produtos',
    )
    def __str__(self):
        return f'[{self.codigo}] {self.nome}'


    # p chamar os métodos

    
    @property                                  # 4 espaços de recuo
    def quantidade_total(self):
        return self.lotes.aggregate(t=Sum('quantidade'))['t'] or 0

    @property
    def quantidade_para_vender(self):
        # soma ignorando avariado e vencido
        return sum(lote.quantidade for lote in self.lotes.all() if lote.pode_vender)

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


class Lote(models.Model):
    produto = models.ForeignKey(Produto, on_delete=models.CASCADE, related_name='lotes')
    quantidade = models.PositiveIntegerField()
    validade = models.DateField(null=True, blank=True)
    local = models.CharField(max_length=100)
    observacao = models.TextField(blank=True)
    avariado = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.produto.nome}: {self.quantidade} ({self.local})'

    @property
    def pode_vender(self):
        vencido = self.validade is not None and self.validade < timezone.localdate()
        return not self.avariado and not vencido

    @property
    def situacao(self):
        hoje = timezone.localdate()
        produto = self.produto

        if not self.pode_vender:
            return 'critico'

        if self.validade and self.validade <= hoje + timedelta(days=produto.dias_alerta):
            return 'atencao'

        if produto.abaixo_do_minimo:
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
