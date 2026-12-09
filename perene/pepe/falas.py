# tudo o que o pepe, o assistente do perene, fala
#
# Para criar uma pergunta nova, copie um bloco de PERGUNTAS e troque os textos.
# Não precisa mexer no HTML nem no JavaScript.
#
# Campos de cada pergunta:
#   id        nome curto, sem repetir
#   pergunta  texto do botão
#   resposta  o que o Pepe responde
#   icone     precisa existir em templates/icons.html
#   para      quem vê a pergunta no chat: visitante, gestor e/ou funcionario
#   na_home   (opcional) True para aparecer na seção "Conheça o Pepe" da página inicial
#   link      (opcional) botão depois da resposta: (texto, destino)
#             destino é o nome de uma rota ('funcionarios'), uma rota com âncora
#             ('index#quem-somos') ou um e-mail ('mailto:alguem@exemplo.com')
#
#   funcao    (opcional, no lugar de resposta) função que recebe o usuário e devolve
#             {'resposta': texto, 'itens': [item(...), ...]} com os dados do mercado dele (ver dados.py)
#
#   palavras  (opcional) o que faz o Pepe reconhecer a pergunta quando a pessoa digita.
#             Sem acento e em minúsculas. Com * no fim vale o começo da palavra:
#             'convid*' serve para convidar, convido e convidado
#   so_na_tela (opcional) True para aparecer só nas telas que citam a pergunta em DICAS
#
# As perguntas aparecem no chat na ordem desta lista. As que estão na dica da tela
# aberta (ver DICAS, no fim do arquivo) vêm primeiro.
from .dados import minhas_tarefas, o_que_repor, resolver_hoje, vence_esta_semana

# \n\n separa a fala: no chat, cada parte vira um balão
# aparece na página inicial e na abertura do chat de quem não entrou na conta
APRESENTACAO = (
    "Oi! Como vai? Meu nome é 'Pepe', sou seu guia por aqui no site da Perene. Seja bem-vindo(a)!\n\n"
    'Estarei aqui para te ajudar com qualquer dúvida que você tiver. Se eu não puder ajudar por algum '
    'motivo, te passo nosso contato, para que você pergunte diretamente a um de nossos profissionais.'
)

# o que ele diz, em ordem, quando alguém toca nele na página inicial
BRINCADEIRAS = ['Hihi, faz cócegas!', 'De novo!', 'Oiê!']

# primeira fala do chat
ABERTURA_VISITANTE = APRESENTACAO
ABERTURA_LOGADO = 'Oi, {nome}! {fala}'
FALA_PADRAO = 'Como posso ajudar?'  # nas telas que não têm dica

# balão ao lado do botão flutuante, nas telas que não têm dica
CONVITE = 'Oi! Precisa de ajuda?'
DESPEDIDA = 'OK! Se precisar, só dar um toque.'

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
        'pergunta': 'O que é a Perene?',
        'resposta': "Opa! A Perene é um projeto de aplicação das políticas 'ESG' para empresas no ramo de "
                    'varejo alimentício - Mercados.\n\n'
                    'Esse site aqui te oferece funcionalidades variadas, para gestores ou para os funcionários, '
                    'para manter um negócio vivo e bem acompanhado, usando sistemas avançados para te ajudar a '
                    'cuidar do seu espaço de trabalho.',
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
        'pergunta': 'Me explique sobre a ESG',
        'resposta': "Ah, boa pergunta. O que seria 'ESG'? Se trata de uma série de objetivos e políticas de "
                    'trabalho sustentáveis para garantir que o seu negócio se mantenha sintonizado com as '
                    'necessidades do mercado, do planeta e da sua equipe.\n\n'
                    'A sigla ESG representa os pilares de sustentabilidade Ecoambiental, Social e de Governança '
                    'para comércios. Usando dessas boas práticas apresentadas aqui no site de forma fácil e '
                    'intuitiva, você pode gerar valor (monetário e organizacional) real para seu mercado, sem '
                    'gastar um real.',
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
                    'escolha o responsável, o dia e o horário.',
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
        'pergunta': 'Minha dúvida não está listada',
        'resposta': 'Sinto em ouvir isso, mas não se preocupe. Aqui estão alguns links interessantes para '
                    'você se comunicar diretamente com a equipe:',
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
