"""Descubra: o mercado de teste que o visitante explora sem criar conta.

Cada visita ganha uma conta temporária e uma cópia só dela do Mercadinho do Pepe.
As falas ficam em pepe/falas.py (CHEGADA e FALAS_DEMO).
"""
import secrets
from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from estoque.models import Lote, Produto
from funcionarios.models import Tarefa

from .avisos import atualizar_avisos
from .models import Mercado, Notificacao, Perfil
from .pepe.falas import CHEGADA

NOME = 'Mercadinho do Pepe'
DURACAO = timedelta(hours=24)
LIMITE = 200  # testes guardados ao mesmo tempo; passou disso, apaga os mais antigos

# nome: (categoria, unidade, estoque mínimo, lotes)
# cada lote: (quantidade, dias até vencer, local)
PRODUTOS = {
    'Leite integral 1 L': ('Frios e laticínios', 'un.', 20, [(48, 45, 'Corredor 2')]),
    'Iogurte natural 170 g': ('Frios e laticínios', 'un.', 10, [(24, 4, 'Geladeira 1')]),
    'Pão de forma': ('Padaria', 'un.', 5, [(12, -2, 'Padaria')]),
    'Molho de tomate': ('Mercearia', 'un.', 10, [(40, 180, 'Corredor 3')]),
    'Arroz branco 5 kg': ('Mercearia', 'un.', 15, [(6, 200, 'Corredor 1')]),
    'Feijão carioca 1 kg': ('Mercearia', 'un.', 10, [(35, 150, 'Corredor 1')]),
}

# O que pode chegar no teste. A chave é a mesma das falas em CHEGADA.
MODELOS = {
    'ok': {'rotulo': 'Tudo certo', 'icone': 'icon-check', 'produto': 'Leite integral 1 L',
           'quantidade': 24, 'dias': 60, 'local': 'Corredor 2', 'avariado': False},
    'vence-logo': {'rotulo': 'Vence logo', 'icone': 'icon-clock', 'produto': 'Iogurte natural 170 g',
                   'quantidade': 30, 'dias': 3, 'local': 'Geladeira 1', 'avariado': False},
    'vencido': {'rotulo': 'Vencido', 'icone': 'icon-calendar', 'produto': 'Pão de forma',
                'quantidade': 8, 'dias': -1, 'local': 'Padaria', 'avariado': False},
    'avariado': {'rotulo': 'Avariado', 'icone': 'icon-box', 'produto': 'Molho de tomate',
                 'quantidade': 12, 'dias': 60, 'local': 'Corredor 3', 'avariado': True},
}


def validade_em(dias):
    return timezone.localdate() + timedelta(days=dias)


def criar_pessoa(mercado, nome, papel, turno=''):
    """Conta sem senha e sem acesso ao admin, diferente do gestor de verdade."""
    usuario = get_user_model().objects.create_user(
        username=f'demo-{secrets.token_hex(8)}', first_name=nome,
    )
    return Perfil.objects.create(usuario=usuario, mercado=mercado, papel=papel, turno=turno)


@transaction.atomic
def criar_demo():
    """Monta um Mercadinho do Pepe novo e devolve o usuário gestor dele."""
    apagar_antigos()

    mercado = Mercado.objects.create(nome=NOME, cidade='Recife', demo=True)
    gestor = criar_pessoa(mercado, 'Visitante', 'gestor')
    ana = criar_pessoa(mercado, 'Ana Souza', 'funcionario', 'manha')
    caio = criar_pessoa(mercado, 'Caio Lima', 'funcionario', 'tarde')

    for nome, (categoria, unidade, minimo, lotes) in PRODUTOS.items():
        produto = Produto.objects.create(
            mercado=mercado, nome=nome, categoria=categoria, unidade=unidade, estoque_minimo=minimo,
        )
        for quantidade, dias, local in lotes:
            Lote.objects.create(
                produto=produto, quantidade=quantidade, validade=validade_em(dias), local=local,
            )

    for titulo, area, responsavel, horario, concluida in [
        ('Conferir a temperatura dos refrigerados', 'Frios', ana, time(8), True),
        ('Retirar os pães vencidos', 'Padaria', ana, time(10), False),
        ('Repor o arroz', 'Mercearia', caio, time(14), False),
        ('Organizar o corredor 3', 'Mercearia', caio, time(17), False),
    ]:
        Tarefa.objects.create(
            mercado=mercado, titulo=titulo, area=area, responsavel=responsavel,
            horario=horario, concluida=concluida,
        )

    atualizar_avisos(mercado)
    Notificacao.objects.create(
        mercado=mercado, tipo='comunicado', autor=gestor.usuario,
        titulo='Comunicado de Visitante', mensagem='Hoje chega mercadoria. Confiram a validade de tudo!',
    )
    return gestor.usuario


def outro_papel(perfil):
    """Do gestor para a Ana, e da Ana de volta para o gestor, no mesmo mercado de teste."""
    papel = 'funcionario' if perfil.papel == 'gestor' else 'gestor'
    return perfil.mercado.perfis.filter(papel=papel).order_by('pk').first()


def apagar(mercados):
    """Apaga os mercados de teste e as contas deles. Nunca toca em mercado de verdade."""
    ids = list(mercados.filter(demo=True).values_list('pk', flat=True))
    get_user_model().objects.filter(perfil__mercado__in=ids).delete()
    Mercado.objects.filter(pk__in=ids).delete()


def apagar_antigos():
    demos = Mercado.objects.filter(demo=True)
    apagar(demos.filter(criado_em__lt=timezone.now() - DURACAO))
    sobrando = list(demos.order_by('-criado_em').values_list('pk', flat=True)[LIMITE - 1:])
    apagar(Mercado.objects.filter(pk__in=sobrando))


def registrar_chegada(mercado, chave):
    """Salva no mercado de teste o lote do modelo escolhido."""
    modelo = MODELOS[chave]
    # a pessoa pode ter criado outro produto com o mesmo nome: vale o primeiro
    produto = Produto.objects.filter(mercado=mercado, nome=modelo['produto']).order_by('pk').first()
    lote = Lote.objects.create(
        produto=produto, quantidade=modelo['quantidade'], validade=validade_em(modelo['dias']),
        local=modelo['local'], avariado=modelo['avariado'],
    )
    atualizar_avisos(mercado)
    return lote


# o lote que acabou de chegar e a fala do pepe, para a tela de estoque
def lote_que_chegou(request):
    chegada = request.session.pop('chegada', None)  # mostra uma vez só
    if not chegada:
        return {}

    explicacao = CHEGADA['modelos'][chegada['modelo']]['explicacao']
    if request.user.perfil.papel == 'funcionario':
        explicacao += ' ' + CHEGADA['equipe']
    return {'chegou': chegada['lote'], 'chegada_explicacao': explicacao}
