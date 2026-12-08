# avisos automáticos do estoque
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from estoque.models import Produto

from .models import Mercado, Notificacao

TIPOS = ['expired', 'damaged', 'use_soon', 'low_stock']


# devolve (tipo, título, mensagem), ou None se o lote está bem
def aviso_do_lote(lote):
    nome = lote.produto.nome
    onde = f'Lote #{lote.pk}, em {lote.local}.'
    if lote.avariado:
        return 'damaged', f'{nome} está avariado', f'{onde} Retire da venda e não doe.'
    if not lote.pode_vender:
        return 'expired', f'{nome} venceu', f'{onde} Retire da venda e não doe.'
    if lote.vence_logo:
        return 'use_soon', f'{nome} vence em {lote.validade:%d/%m}', f'{onde} Dá tempo de fazer promoção ou doar.'
    return None


# os avisos que o mercado precisa ter agora
def avisos_de_hoje(mercado):
    avisos = {}
    for produto in mercado.produtos.prefetch_related('lotes'):
        if produto.abaixo_do_minimo:
            avisos['low_stock', produto.pk, None] = (
                f'{produto.nome} está abaixo do mínimo',
                f'Restam {produto.quantidade_para_vender} {produto.unidade or "un."} · mínimo {produto.estoque_minimo}',
            )
        for lote in produto.lotes.all():
            aviso = aviso_do_lote(lote)
            if aviso:
                tipo, titulo, mensagem = aviso
                avisos[tipo, produto.pk, lote.pk] = (titulo, mensagem)
    return avisos


# cria os que faltam, corrige os que mudaram e apaga os resolvidos
@transaction.atomic
def atualizar_avisos(mercado):
    # um por vez, para não criar aviso repetido
    Mercado.objects.select_for_update(no_key=True).get(pk=mercado.pk)
    faltam = avisos_de_hoje(mercado)

    antigos = Notificacao.objects.filter(
        Q(tipo='low_stock', produto__isnull=False) | Q(lote__isnull=False),
        mercado=mercado, tipo__in=TIPOS, autor=None,
    )
    for antigo in antigos:
        textos = faltam.pop((antigo.tipo, antigo.produto_id, antigo.lote_id), None)
        if textos is None:
            antigo.delete()
        elif textos != (antigo.titulo, antigo.mensagem):
            antigo.titulo, antigo.mensagem = textos
            antigo.save()

    Notificacao.objects.bulk_create([
        Notificacao(
            mercado=mercado, tipo=tipo, produto_id=produto, lote_id=lote, titulo=titulo, mensagem=mensagem,
        )
        for (tipo, produto, lote), (titulo, mensagem) in faltam.items()
    ])

    mercado.avisos_em = timezone.localdate()
    mercado.save(update_fields=['avisos_em'])
