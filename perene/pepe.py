"""Tudo o que o Pepe, o assistente do Perene, sabe falar.

Para criar uma pergunta nova, copie um bloco de PERGUNTAS e troque os textos.
Não precisa mexer no HTML nem no JavaScript.

Campos de cada pergunta:
  id        nome curto, sem repetir
  pergunta  texto do botão
  resposta  o que o Pepe responde
  icone     precisa existir em templates/icons.html
  para      quem vê a pergunta no chat: visitante, gestor e/ou funcionario
  na_home   (opcional) True para aparecer na seção "Conheça o Pepe" da página inicial
  link      (opcional) botão depois da resposta: (texto, destino)
            destino é o nome de uma rota ('funcionarios'), uma rota com âncora
            ('index#quem-somos') ou um e-mail ('mailto:alguem@exemplo.com')

  funcao    (opcional, no lugar de resposta) função que recebe o usuário e devolve
            {'resposta': texto, 'itens': [item(...), ...]} com os dados do mercado dele

  palavras  (opcional) o que faz o Pepe reconhecer a pergunta quando a pessoa digita.
            Sem acento e em minúsculas. Com * no fim vale o começo da palavra:
            'convid*' serve para convidar, convido e convidado
  so_na_tela (opcional) True para aparecer só nas telas que citam a pergunta em DICAS

As perguntas aparecem no chat na ordem desta lista. As que estão na dica da tela
aberta (ver DICAS, no fim do arquivo) vêm primeiro.
"""
import re
import unicodedata
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from estoque.models import Lote, Produto

from .situacao import situacao_do_mercado
from .utils import mercado_do_usuario

APRESENTACAO = (
    'Eu sou uma pequena água-viva em forma de cesta de compras e o assistente '
    'virtual do Perene. Toque numa pergunta que eu respondo aqui mesmo!'
)

# o que ele diz, em ordem, quando alguém toca nele na página inicial
BRINCADEIRAS = ['Hihi, faz cócegas!', 'De novo!', 'Oiê!']

# primeira fala do chat
ABERTURA_VISITANTE = 'Oi! Eu sou o Pepe, seu guia no Perene. Como posso ajudar?'
ABERTURA_LOGADO = 'Oi, {nome}! {fala}'
FALA_PADRAO = 'Como posso ajudar?'  # nas telas que não têm dica

# balão ao lado do botão flutuante, nas telas que não têm dica
CONVITE = 'Oi! Precisa de ajuda?'
DESPEDIDA = 'Combinado! Se precisar, é só me chamar.'

# enquanto busca os dados, e se a busca falhar
CARREGANDO = 'Só um instante, estou olhando…'
ERRO = 'Não consegui ver isso agora. Confira sua internet e tente de novo.'

# campo para digitar
CAMPO = 'Escreva sua dúvida'
NAO_ENTENDI = 'Essa eu não entendi. Tente o nome de um produto ou escolha uma pergunta.'

# página não encontrada (404.html)
TITULO_404 = 'Ops, essa página não está na cesta!'
TEXTO_404 = 'Procurei por aqui e não achei. O endereço pode estar errado ou a página mudou de lugar.'


# ---------------------------------------------------------------------------
# Respostas com dados do mercado
# ---------------------------------------------------------------------------

def item(titulo, texto='', icone='icon-box', tom='', url=''):
    """Uma linha da resposta. tom: 'critico', 'atencao' ou vazio."""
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
    tarefas = list(user.perfil.tarefas.filter(concluida=False).order_by('horario'))
    if not tarefas:
        return {'resposta': 'Você não tem nenhuma tarefa pendente. Bom trabalho!', 'itens': []}

    itens = []
    for t in tarefas:
        prazo = f'até {t.horario:%H:%M}' if t.horario else 'sem horário'
        detalhes = [t.area, prazo, 'atrasada' if t.atrasada else '']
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


# ---------------------------------------------------------------------------
# Perguntas
# ---------------------------------------------------------------------------

PERGUNTAS = [
    {
        'id': 'hoje',
        'palavras': ['resolver', 'hoje', 'prioridade', 'urgente', 'atrasad*', 'vencid*', 'venceu', 'venceram'],
        'pergunta': 'O que preciso resolver hoje?',
        'funcao': resolver_hoje,
        'icone': 'icon-spark',
        'para': ['gestor'],
    },
    {
        'id': 'perene',
        'pergunta': 'O que é o Perene?',
        'resposta': 'O Perene ajuda mercados de bairro a perder menos alimento e organizar a equipe. '
                    'Ele mostra o que está perto de vencer e o que precisa ser feito no dia.',
        'icone': 'icon-store',
        'para': ['visitante'],
    },
    {
        'id': 'tarefas',
        'palavras': ['tarefa', 'hoje', 'pendente', 'atrasad*'],
        'pergunta': 'Quais são as minhas tarefas?',
        'funcao': minhas_tarefas,
        'icone': 'icon-list-check',
        'para': ['funcionario'],
    },
    {
        'id': 'vence',
        'palavras': ['vence', 'vencem', 'vencer', 'vencendo', 'vencimento', 'validade', 'semana', 'hoje'],
        'pergunta': 'O que vence esta semana?',
        'funcao': vence_esta_semana,
        'icone': 'icon-calendar',
        'para': ['gestor', 'funcionario'],
    },
    {
        'id': 'repor',
        'palavras': ['repor', 'reposicao', 'falta', 'faltando', 'acabando', 'minimo', 'comprar'],
        'pergunta': 'O que preciso repor?',
        'funcao': o_que_repor,
        'icone': 'icon-box',
        'para': ['gestor'],
    },
    {
        'id': 'equipe',
        'palavras': ['equipe', 'convid*', 'convite', 'funcionario', 'chamo', 'chamar', 'codigo'],
        'pergunta': 'Como convido minha equipe?',
        'resposta': 'Na tela Equipe, copie o código do mercado e mande para quem vai entrar.',
        'icone': 'icon-users',
        'para': ['gestor'],
        'link': ('Abrir a Equipe', 'funcionarios'),
    },
    {
        'id': 'lote',
        'palavras': ['lote', 'registr*', 'cadastr*', 'adicion*'],
        'pergunta': 'Como registro um lote?',
        'resposta': 'Abra o produto no Estoque e toque em Registrar lote. Informe a quantidade, '
                    'a validade e o local.',
        'icone': 'icon-plus',
        'para': ['gestor', 'funcionario'],
        'link': ('Abrir o Estoque', 'lista_produtos'),
    },
    {
        'id': 'esg',
        'palavras': ['esg', 'sustentab*', 'ambiente', 'governanca'],
        'pergunta': 'O que é ESG?',
        'resposta': 'É cuidar de três coisas: ambiente, pessoas e gestão. No mercado, isso é '
                    'desperdiçar menos, apoiar a equipe e o bairro e manter tudo registrado.',
        'icone': 'icon-leaf',
        'para': ['visitante', 'gestor', 'funcionario'],
        'na_home': True,
    },
    {
        'id': 'doacao',
        'pergunta': 'Como faço uma doação?',
        'resposta': 'Essa parte ainda está chegando! Por enquanto, veja no Estoque o que está perto '
                    'de vencer e combine direto com uma instituição. Só não vale doar o que já venceu.',
        'icone': 'icon-heart',
        'para': ['visitante'],
        'na_home': True,
    },
    {
        'id': 'atencao',
        'palavras': ['atencao', 'alerta', 'lote'],
        'pergunta': 'Por que meu lote está em Atenção?',
        'resposta': 'Porque ele vence logo ou o produto está acabando. Eu aviso antes para dar tempo '
                    'de fazer promoção, doar ou repor.',
        'icone': 'icon-clock',
        'para': ['gestor', 'funcionario'],
        'na_home': True,
    },
    {
        'id': 'avariado',
        'palavras': ['avari*', 'danific*', 'amassad*', 'lote'],
        'pergunta': 'O que é um lote avariado?',
        'resposta': 'É um lote com a embalagem danificada. Ele entra como Crítico: retire da venda e não doe.',
        'icone': 'icon-box',
        'para': ['gestor', 'funcionario'],
        'so_na_tela': True,
    },
    {
        'id': 'nova-tarefa',
        'palavras': ['tarefa', 'crio', 'criar', 'nova'],
        'pergunta': 'Como crio uma tarefa?',
        'resposta': 'Na tela Equipe, toque em Nova tarefa. Diga o que precisa ser feito e, se quiser, '
                    'escolha o responsável e o horário.',
        'icone': 'icon-list-check',
        'para': ['gestor'],
        'so_na_tela': True,
    },
    {
        'id': 'comunicado',
        'palavras': ['comunicado', 'aviso', 'avisar', 'mensagem', 'envio', 'enviar'],
        'pergunta': 'Como envio um comunicado?',
        'resposta': 'Em Notificações, escreva a mensagem, escolha para quem vai e toque em Enviar.',
        'icone': 'icon-message',
        'para': ['gestor'],
        'so_na_tela': True,
    },
    {
        'id': 'cadastro',
        'pergunta': 'Como cadastro meu mercado?',
        'resposta': 'Crie sua conta de gestor com os seus dados e os do mercado. Depois é só convidar '
                    'a equipe com o código.',
        'icone': 'icon-plus',
        'para': ['visitante'],
        'link': ('Cadastrar meu mercado', 'cadastro_gestor'),
    },
    {
        'id': 'convite',
        'pergunta': 'Tenho um código de convite',
        'resposta': 'Então você já pode criar sua conta de funcionário. O código tem 8 letras e números.',
        'icone': 'icon-login',
        'para': ['visitante'],
        'link': ('Criar minha conta', 'cadastro_funcionario'),
    },
    {
        'id': 'outra',
        'palavras': ['duvida', 'contato', 'email', 'ajuda'],
        'pergunta': 'Minha dúvida não está aqui',
        'resposta': 'Essa eu ainda não sei. Quer falar com a equipe do Perene?',
        'icone': 'icon-help',
        'para': ['visitante', 'gestor', 'funcionario'],
        # quando o projeto tiver um e-mail: ('Enviar e-mail', 'mailto:...')
        'link': ('Ver os contatos', 'index#quem-somos'),
    },
]


# ---------------------------------------------------------------------------
# Dica em cada tela
# ---------------------------------------------------------------------------

# nome da rota (urls.py): a fala, que aparece no balão ao lado do Pepe e na abertura
# do chat, e as perguntas que vêm primeiro.
# Cada pessoa só vê as perguntas do seu papel, então dá para misturar as duas listas.
DICAS = {
    'visao_geral': {
        'fala': 'Aqui fica o resumo do mercado. Por onde começamos?',
        'perguntas': ['hoje', 'repor', 'tarefas', 'vence'],
    },
    'lista_produtos': {
        'fala': 'Aqui ficam os produtos e os lotes. O que você quer saber?',
        'perguntas': ['vence', 'repor', 'atencao', 'lote'],
    },
    'detalhe_produto': {
        'fala': 'Aqui ficam os lotes deste produto. Ficou com alguma dúvida?',
        'perguntas': ['atencao', 'avariado', 'lote'],
    },
    'adicionar_lote': {
        'fala': 'Vai registrar um lote? Confira a validade na embalagem.',
        'perguntas': ['avariado', 'atencao'],
    },
    'funcionarios': {
        'fala': 'Aqui você organiza a equipe e as tarefas. Como posso ajudar?',
        'perguntas': ['equipe', 'nova-tarefa'],
    },
    'minhas_tarefas': {
        'fala': 'Terminou uma tarefa? Toque nela para marcar como feita.',
        'perguntas': ['tarefas', 'vence', 'lote'],
    },
    'notificacoes': {
        'fala': 'Aqui ficam os avisos do mercado. Como posso ajudar?',
        'perguntas': ['comunicado', 'hoje', 'tarefas', 'vence'],
    },
}
# estas rotas abrem um formulário por cima da mesma tela
DICAS['adicionar_produto'] = DICAS['lista_produtos']
DICAS['nova_tarefa'] = DICAS['funcionarios']


# ---------------------------------------------------------------------------
# Descubra: modo teste (ver demo.py)
# ---------------------------------------------------------------------------

# No teste, estas falas entram no lugar das falas de DICAS. Quem lê é sempre um gestor
# conhecendo o Perene, mesmo quando ele está vendo a tela da funcionária.
ABERTURA_DEMO = 'Oi! {fala}'
FALAS_DEMO = {
    'gestor': {
        'visao_geral': 'Este é o meu mercadinho de teste! Aqui você vê o que precisa resolver no dia.',
        'lista_produtos': 'Aqui cada lote fica na coluna da situação dele. Toque em Receber um lote para testar!',
        'funcionarios': 'Aqui você divide as tarefas e acompanha o que cada pessoa já fez.',
        'notificacoes': 'Aqui ficam os avisos do estoque e os comunicados que você envia para a equipe.',
    },
    'funcionario': {
        'visao_geral': 'A sua equipe vê o mesmo resumo que você. Assim, todo mundo sabe o que é urgente.',
        'lista_produtos': 'É por aqui que a sua equipe começa. Veja também as tarefas da Ana, no menu!',
        'minhas_tarefas': 'Aqui a sua equipe marca o que já fez, e você acompanha na tela Equipe. Toque numa tarefa!',
        'notificacoes': 'Os comunicados que você envia chegam aqui. A equipe lê, mas não envia.',
    },
}

# chegada do lote de teste. As chaves de 'modelos' são as mesmas de demo.MODELOS
CHEGADA = {
    'pergunta': 'O que chegou hoje?',
    # entra depois da explicação quando o gestor registra o lote como a Ana
    'equipe': 'Quando a sua equipe registra, você vê na hora na sua conta.',
    'modelos': {
        'ok': {
            'comentario': 'Vence só daqui a 60 dias. Esse está tranquilo!',
            'explicacao': 'Ficou em Tudo certo: a validade está longe e tem bastante no estoque.',
        },
        'vence-logo': {
            'comentario': 'Vence em 3 dias. Vou ficar de olho!',
            'explicacao': 'Ficou em Atenção porque vence logo. Dá tempo de fazer promoção ou doar.',
        },
        'vencido': {
            'comentario': 'Opa, esse venceu ontem!',
            'explicacao': 'Ficou em Crítico porque já venceu. Retire da venda e não doe.',
        },
        'avariado': {
            'comentario': 'A validade está boa, mas a embalagem chegou danificada.',
            'explicacao': 'Ficou em Crítico porque está avariado. Retire da venda e não doe.',
        },
    },
}


def papel_de(user):
    """'gestor' ou 'funcionario'; quem não tem perfil é tratado como visitante."""
    perfil = getattr(user, 'perfil', None)
    return perfil.papel if perfil else 'visitante'


def perguntas_para(papel):
    return [p for p in PERGUNTAS if papel in p['para']]


def fala_da_tela(tela, padrao=FALA_PADRAO, papel_demo=None):
    """papel_demo: 'gestor' ou 'funcionario' no modo teste; None fora dele."""
    padrao = DICAS.get(tela, {}).get('fala', padrao)
    return FALAS_DEMO.get(papel_demo, {}).get(tela, padrao)


def perguntas_da_tela(papel, tela):
    """As perguntas da dica da tela primeiro, depois as outras."""
    ids = DICAS.get(tela, {}).get('perguntas', [])
    perguntas = perguntas_para(papel)
    primeiro = sorted((p for p in perguntas if p['id'] in ids), key=lambda p: ids.index(p['id']))
    outras = [p for p in perguntas if p['id'] not in ids and not p.get('so_na_tela')]
    return primeiro + outras


# ---------------------------------------------------------------------------
# Campo para digitar: sem IA, procura palavras conhecidas
# ---------------------------------------------------------------------------

LIMITE_DA_FRASE = 100
MAXIMO_DE_PRODUTOS = 5

# frases que começam assim costumam ser dúvidas, não busca de produto
COMECO_DE_DUVIDA = ('como ', 'por que ', 'porque ', 'o que e ')


def palavras_de(texto):
    """'Tem PÃES?' vira ['tem', 'pae']: minúsculas, sem acento, pontuação nem s do plural."""
    sem_acento = unicodedata.normalize('NFKD', texto.lower()).encode('ascii', 'ignore').decode()
    return [p[:-1] if len(p) > 3 and p.endswith('s') else p for p in re.findall(r'[a-z0-9]+', sem_acento)]


# não ajudam a achar o produto
COMUNS = set(palavras_de(
    'a o as os um uma e de do da dos das no na nos nas em com para pra por que qual quais '
    'quanto quanta quantos quantas quando onde como cade tem temos tenho ter ha existe ainda sobrou '
    'resta restam esta estao ta tao meu minha nosso nossa eu me voce pepe oi ola favor produto '
    'estoque mercado unidade preciso quero saber ver'
))


def combina(palavra, conhecida):
    if conhecida.endswith('*'):
        return palavra.startswith(conhecida[:-1])
    return [palavra] == palavras_de(conhecida)


def achar_pergunta(papel, palavras):
    """A pergunta do papel com mais palavras em comum. No empate, a primeira da lista."""
    def pontos(pergunta):
        return sum(any(combina(p, c) for c in pergunta.get('palavras', [])) for p in set(palavras))

    melhor = max(perguntas_para(papel), key=pontos, default=None)
    return melhor if melhor and pontos(melhor) else None


def achar_produtos(mercado, palavras):
    """Produtos do mercado que têm no nome (ou no código) tudo o que a pessoa procurou."""
    busca = [p for p in palavras if p not in COMUNS]
    # 'qual a validade do leite': na segunda tentativa, 'validade' sai da busca
    conhecidas = [c for pergunta in PERGUNTAS for c in pergunta.get('palavras', [])]
    so_nomes = [p for p in busca if not any(combina(p, c) for c in conhecidas)]

    produtos = [
        (produto, palavras_de(f'{produto.nome} {produto.codigo}'))
        for produto in Produto.objects.filter(mercado=mercado).prefetch_related('lotes').order_by('nome')
    ]

    def igual(procurada, nome):
        return procurada == nome

    def comeco(procurada, nome):  # 'refri' acha refrigerante, mas 'sal' não acha salsicha
        return procurada == nome or (len(procurada) > 3 and nome.startswith(procurada))

    for termos in (busca, so_nomes):
        for compara in (igual, comeco):
            achados = [
                produto for produto, nomes in produtos
                if termos and all(any(compara(t, n) for n in nomes) for t in termos)
            ]
            if achados:
                return achados
    return []


def resumo_do_produto(produto):
    """Devolve (fala, item). Lote vencido ou avariado não conta como disponível."""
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


def responder_frase(user, frase):
    """Devolve (resposta, pergunta). A pergunta traz o botão de link, se houver."""
    palavras = palavras_de(frase[:LIMITE_DA_FRASE])
    pergunta = achar_pergunta(papel_de(user), palavras)
    e_duvida = (' '.join(palavras) + ' ').startswith(COMECO_DE_DUVIDA)

    if not (e_duvida and pergunta):
        produtos = achar_produtos(mercado_do_usuario(user), palavras)
        if produtos:
            return falar_dos_produtos(produtos), None

    if pergunta is None:
        outra = next(p for p in PERGUNTAS if p['id'] == 'outra')
        return {'resposta': NAO_ENTENDI, 'itens': []}, outra
    if 'funcao' in pergunta:
        return pergunta['funcao'](user), pergunta
    return {'resposta': pergunta['resposta'], 'itens': []}, pergunta
