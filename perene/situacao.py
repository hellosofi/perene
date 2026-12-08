"""Situação do mercado hoje: lotes, estoque e tarefas que pedem atenção.

Usado pela Visão geral e pelo Pepe, para os dois mostrarem os mesmos números.
"""
from django.urls import reverse

from estoque.models import Produto
from funcionarios.models import Tarefa


def situacao_do_mercado(mercado):
    produtos = list(Produto.objects.filter(mercado=mercado).prefetch_related('lotes'))
    # usa os lotes que já vieram com os produtos, sem buscar de novo
    lotes = [lote for produto in produtos for lote in produto.lotes.all()]
    criticos = [l for l in lotes if l.situacao == 'critico']
    atencao = [l for l in lotes if l.situacao == 'atencao']
    abaixo_minimo = [p for p in produtos if p.abaixo_do_minimo]

    tarefas = list(Tarefa.objects.filter(mercado=mercado).de_hoje().select_related('responsavel__usuario'))
    pendentes = [t for t in tarefas if not t.concluida]
    atrasadas = [t for t in pendentes if t.atrasada]

    prioridades = []
    if criticos:
        prioridades.append({
            'tom': 'critico', 'icone': 'icon-box',
            'titulo': f'{len(criticos)} lote(s) vencido(s) ou avariado(s)',
            'texto': ', '.join(sorted({l.produto.nome for l in criticos})[:3]),
            'acao': 'Ver lotes', 'url': reverse('lista_produtos') + '?status=critico',
        })
    if atencao:
        prioridades.append({
            'tom': 'atencao', 'icone': 'icon-clock',
            'titulo': f'{len(atencao)} lote(s) pedem atenção',
            'texto': 'Vencem logo ou o produto está com estoque baixo.',
            'acao': 'Ver lotes', 'url': reverse('lista_produtos') + '?status=atencao',
        })
    for p in abaixo_minimo[:2]:
        prioridades.append({
            'tom': 'atencao', 'icone': 'icon-box',
            'titulo': f'{p.nome} abaixo do mínimo',
            'texto': f'Restam {p.quantidade_para_vender} {p.unidade or "un."} · mínimo {p.estoque_minimo}',
            'acao': 'Registrar lote', 'url': reverse('adicionar_lote', args=[p.id]),
        })
    if atrasadas:
        prioridades.append({
            'tom': 'equipe', 'icone': 'icon-clock',
            'titulo': f'{len(atrasadas)} tarefa(s) atrasada(s)',
            'texto': 'Passaram do prazo e não foram concluídas.',
            'acao': 'Ver tarefas', 'url': reverse('funcionarios'),
        })

    return {
        'produtos': produtos,
        'lotes': lotes,
        'criticos': criticos,
        'atencao': atencao,
        'abaixo_minimo': abaixo_minimo,
        'tarefas': tarefas,
        'pendentes': pendentes,
        'atrasadas': atrasadas,
        'prioridades': prioridades,
    }
