# respostas do pepe com os dados do mercado
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from estoque.models import Lote

from ..situacao import situacao_do_mercado
from ..utils import mercado_do_usuario

MAXIMO_DE_PRODUTOS = 5


# uma linha da resposta. tom: 'critico', 'atencao' ou vazio
def item(titulo, texto='', icone='icon-box', tom='', url=''):
    return {'titulo': titulo, 'texto': texto, 'icone': icone, 'tom': tom, 'url': url}


def resolver_hoje(user):
    situacao = situacao_do_mercado(mercado_do_usuario(user))
    prioridades = situacao['prioridades']
    if not prioridades:
        return {'resposta': 'Tudo em dia por aqui! Nenhum lote ou tarefa precisa de você agora.', 'itens': []}

    if situacao['criticos']:
        resposta = 'Comece pelos lotes vencidos ou avariados: retire da venda e não doe.'
    else:
        resposta = 'Nada vencido! Veja o que ainda pede sua atenção.'
    return {
        'resposta': resposta,
        'itens': [item(p['titulo'], p['texto'], p['icone'], p['tom'], p['url']) for p in prioridades],
    }


def minhas_tarefas(user):
    tarefas = list(user.perfil.tarefas.de_hoje().filter(concluida=False))
    if not tarefas:
        return {'resposta': 'Você não tem nenhuma tarefa pendente hoje. Bom trabalho!', 'itens': []}

    itens = []
    for t in tarefas:
        detalhes = [t.area, t.prazo, 'atrasada' if t.atrasada else '']
        itens.append(item(
            t.titulo, ' · '.join(d for d in detalhes if d),
            icone='icon-clock' if t.atrasada else 'icon-list-check',
            tom='critico' if t.atrasada else '',
            url=reverse('minhas_tarefas'),
        ))

    quantas = 'Falta 1 tarefa' if len(tarefas) == 1 else f'Faltam {len(tarefas)} tarefas'
    return {'resposta': f'{quantas} para você.', 'itens': itens}


def vence_esta_semana(user):
    hoje = timezone.localdate()
    lotes = list(
        Lote.objects
        .filter(produto__mercado=mercado_do_usuario(user), avariado=False,
                validade__range=(hoje, hoje + timedelta(days=7)))
        .select_related('produto')
        .order_by('validade')
    )
    if not lotes:
        return {'resposta': 'Nenhum lote vence nos próximos 7 dias.', 'itens': []}

    quantos = '1 lote vence' if len(lotes) == 1 else f'{len(lotes)} lotes vencem'
    return {
        'resposta': f'{quantos} nos próximos 7 dias. Ainda dá tempo de fazer promoção ou doar.',
        'itens': [
            item(l.produto.nome, f'{l.prazo_texto} · {l.quantidade} {l.produto.unidade or "un."} · {l.local}',
                 'icon-calendar', 'atencao', reverse('detalhe_produto', args=[l.produto_id]))
            for l in lotes
        ],
    }


def o_que_repor(user):
    produtos = situacao_do_mercado(mercado_do_usuario(user))['abaixo_minimo']
    if not produtos:
        return {'resposta': 'Nenhum produto está abaixo do estoque mínimo.', 'itens': []}
    return {
        'resposta': 'Estes produtos estão abaixo do mínimo. Quando chegarem, registre o lote.',
        'itens': [
            item(p.nome, f'Restam {p.quantidade_para_vender} {p.unidade or "un."} · mínimo {p.estoque_minimo}',
                 'icon-box', 'atencao', reverse('adicionar_lote', args=[p.id]))
            for p in produtos
        ],
    }


# devolve (fala, item); lote vencido ou avariado não conta como disponível
def resumo_do_produto(produto):
    lotes = list(produto.lotes.all())
    ruins = sum(l.quantidade for l in lotes if l.situacao == 'critico')
    bons = sum(l.quantidade for l in lotes) - ruins
    unidade = produto.unidade or 'un.'
    vencidas = 'vencida ou avariada' if ruins == 1 else 'vencidas ou avariadas'

    if not lotes:
        fala = f'{produto.nome} está cadastrado, mas não tem nenhum lote.'
        detalhe = 'Nenhum lote'
    elif bons:
        fala = f'Tem {bons} {unidade} de {produto.nome} para vender.'
        detalhe = f'{bons} {unidade} para vender'
        if ruins:
            outras = 'Outra 1 está' if ruins == 1 else f'Outras {ruins} estão'
            fala += f' {outras} {vencidas}: não venda nem doe.'
            detalhe += f' · {ruins} {vencidas}'
    else:
        fala = f'Não tem {produto.nome} para vender.'
        detalhe = 'Nada para vender'
        if ruins:
            restam = f'A 1 {unidade} que resta está' if ruins == 1 else f'As {ruins} {unidade} que restam estão'
            fala += f' {restam} {vencidas}.'
            detalhe += f' · {ruins} {vencidas}'

    tom = 'critico' if ruins else '' if bons else 'atencao'
    return fala, item(produto.nome, detalhe, 'icon-box', tom, reverse('detalhe_produto', args=[produto.id]))


def falar_dos_produtos(produtos):
    if len(produtos) == 1:
        fala, linha = resumo_do_produto(produtos[0])
        return {'resposta': fala, 'itens': [linha]}

    fala = f'Achei {len(produtos)} produtos com esse nome.'
    if len(produtos) > MAXIMO_DE_PRODUTOS:
        fala += f' Estes são os {MAXIMO_DE_PRODUTOS} primeiros.'
    return {'resposta': fala, 'itens': [resumo_do_produto(p)[1] for p in produtos[:MAXIMO_DE_PRODUTOS]]}
