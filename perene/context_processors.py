from django.urls import reverse

from .models import nome_de
from .pepe import falas
from .pepe.busca import LIMITE_DA_FRASE
from .pepe.escolhas import fala_da_tela, papel_de, perguntas_da_tela
from .utils import em_demo, notificacoes_visiveis


def notificacoes(request):
    # telas de login não têm usuário: não mostra nada
    if not request.user.is_authenticated:
        return {}

    visiveis = notificacoes_visiveis(request.user)

    return {
        'notificacoes': visiveis[:10],
        'notificacoes_novas': visiveis.exclude(lida_por=request.user).count(),
    }


def url_do_link(destino):
    """'funcionarios', 'index#quem-somos' ou 'mailto:...' vira um endereço."""
    if destino.startswith('mailto:'):
        return destino
    rota, _, ancora = destino.partition('#')
    return reverse(rota) + (f'#{ancora}' if ancora else '')


def para_o_template(pergunta):
    """Acrescenta os endereços: o do botão (link) e o dos dados (funcao)."""
    pronta = dict(pergunta)
    if 'link' in pergunta:
        texto, destino = pergunta['link']
        pronta.update(link_texto=texto, link_url=url_do_link(destino))
    if 'funcao' in pergunta:
        pronta['dados_url'] = reverse('pepe_resposta', args=[pergunta['id']])
    return pronta


def pepe(request):
    """Falas do Pepe para os templates (ver perene/pepe/falas.py)."""
    # nome da rota aberta, para o Pepe dar a dica da tela (None em página de erro)
    tela = request.resolver_match.url_name if request.resolver_match else None

    papel_demo = papel_de(request.user) if em_demo(request.user) else None

    abertura = falas.ABERTURA_VISITANTE
    if request.user.is_authenticated:
        modelo = falas.ABERTURA_DEMO if papel_demo else falas.ABERTURA_LOGADO
        abertura = modelo.format(
            nome=nome_de(request.user),  # admin pode não ter perfil
            fala=fala_da_tela(tela, papel_demo=papel_demo),
        )

    return {
        'pepe_apresentacao': falas.APRESENTACAO,
        'pepe_brincadeiras': falas.BRINCADEIRAS,
        'pepe_perguntas_home': [p for p in falas.PERGUNTAS if p.get('na_home')],
        'pepe_abertura': abertura,
        'pepe_convite': fala_da_tela(tela, falas.CONVITE, papel_demo),
        'pepe_despedida': falas.DESPEDIDA,
        'pepe_carregando': falas.CARREGANDO,
        'pepe_erro': falas.ERRO,
        # só quem trabalha num mercado pode digitar; para os outros fica vazio
        'pepe_campo': falas.CAMPO if papel_de(request.user) != 'visitante' else '',
        'pepe_limite': LIMITE_DA_FRASE,
        'pepe_404_titulo': falas.TITULO_404,
        'pepe_404_texto': falas.TEXTO_404,
        'pepe_perguntas': [
            para_o_template(p) for p in perguntas_da_tela(papel_de(request.user), tela)
        ],
    }
