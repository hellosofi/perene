from django.shortcuts import render

# Create your views here.


from django.http import HttpResponse, Http404
from django.views import View

from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from .forms import (
    LoginFuncionarioForm, CadastroFuncionarioForm,
    LoginGestorForm, CadastroGestorForm, MercadoForm,
)
        
def index(request):
  	return render(request, 'index.html') 


class AuthView(View):
    # telas login e cadastro
    
    form_class = None
    template_name = 'auth.html'
    pagina = {}  # textos e links da tela (ver auth.html)

    def render_form(self, request, form):
        return render(request, self.template_name, {**self.pagina, 'form': form})

    def get(self, request):
        return self.render_form(request, self.form_class(request=request))

    def post(self, request):
        form = self.form_class(request.POST, request=request)
        if form.is_valid():
            user = form.finalizar()
            login(request, user)
            # gestor começa pela Visão geral; funcionário, pelo estoque
            if eh_gestor(user):
                return redirect('visao_geral')
            return redirect('lista_produtos')
        return self.render_form(request, form)


# Textos e links de cada tela de entrada (ver auth.html).
# url_gestor / url_funcionario: para onde levam as opções do seletor de perfil.
SELETOR_LOGIN = {'url_gestor': 'login_gestor', 'url_funcionario': 'login_funcionario'}
SELETOR_CADASTRO = {'url_gestor': 'cadastro_gestor', 'url_funcionario': 'cadastro_funcionario'}


class LoginFuncionario(AuthView):
    form_class = LoginFuncionarioForm
    pagina = {
        **SELETOR_LOGIN,
        'tipo': 'login',
        'tema': 'funcionario',
        'aba': 'Login de funcionário',
        'titulo': 'Que bom ter você aqui',
        'descricao': 'Escolha seu perfil e entre na sua conta.',
        'botao': 'Entrar',
        'troca_pergunta': 'Ainda não tem conta?',
        'troca_texto': 'Criar minha conta',
        'troca_url': 'cadastro_funcionario',
        'painel_frase': 'Seu mercado mais sustentável, um dia de cada vez.',
    }


class CadastroFuncionario(AuthView):
    form_class = CadastroFuncionarioForm
    pagina = {
        **SELETOR_CADASTRO,
        'tipo': 'cadastro',
        'tema': 'funcionario',
        'aba': 'Cadastro de funcionário',
        'titulo': 'Crie sua conta',
        'descricao': 'Leva menos de 1 minuto.',
        'aviso_titulo': 'Você vai precisar do código do mercado',
        'aviso_texto': 'O gestor encontra o código na tela Equipe. Se ainda não recebeu, peça a ele antes de continuar.',
        'botao': 'Criar minha conta',
        'troca_pergunta': 'Já tem conta?',
        'troca_texto': 'Entrar',
        'troca_url': 'login_funcionario',
        'painel_titulo': 'Sua equipe, no mesmo ritmo',
        'painel_texto': 'Você entra no mercado com o código de convite que o gestor compartilha. Sem formulário longo.',
        'painel_passos': [
            ('Peça o código ao gestor', 'São 8 letras e números, como A1B2C3D4.'),
            ('Crie sua conta', 'Nome, e-mail e uma senha.'),
            ('Pronto para o turno', 'Veja suas tarefas e registre lotes.'),
        ],
    }


class LoginGestor(AuthView):
    form_class = LoginGestorForm
    pagina = {
        **SELETOR_LOGIN,
        'tipo': 'login',
        'tema': 'gestor',
        'aba': 'Login de gestor',
        'titulo': 'Que bom ter você aqui',
        'descricao': 'Escolha seu perfil e entre na sua conta.',
        'botao': 'Entrar',
        'troca_pergunta': 'Ainda não tem conta?',
        'troca_texto': 'Cadastrar meu mercado',
        'troca_url': 'cadastro_gestor',
        'painel_frase': 'Seu mercado mais sustentável, um dia de cada vez.',
    }


class CadastroGestor(AuthView):
    form_class = CadastroGestorForm
    pagina = {
        **SELETOR_CADASTRO,
        'tipo': 'cadastro',
        'tema': 'gestor',
        'aba': 'Cadastro de gestor',
        'titulo': 'Crie sua conta',
        'descricao': 'Leva menos de 2 minutos.',
        'botao': 'Criar conta',
        'troca_pergunta': 'Já tem conta?',
        'troca_texto': 'Entrar',
        'troca_url': 'login_gestor',
        'painel_titulo': 'Comece em 2 passos',
        'painel_passos': [
            ('Crie sua conta', 'Seus dados e os do mercado.'),
            ('Convide a equipe', 'Compartilhe o código do mercado.'),
        ],
    }


# ---------------------------------------------------------------------------
# Notificações (tela 09)
# ---------------------------------------------------------------------------

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST

from .decorators import eh_gestor, gestor_required, mercado_required
from .models import Notificacao
from .utils import mercado_do_usuario, notificacoes_visiveis

GRUPOS_NOTIFICACAO = [
    ('estoque', 'Estoque', 'icon-box'),
    ('equipe', 'Equipe', 'icon-users'),
    ('comunicado', 'Comunicados', 'icon-bell'),
]


@mercado_required
def notificacoes(request):
    filtro = request.GET.get('categoria', '')
    todas = list(notificacoes_visiveis(request.user).select_related('produto', 'autor'))
    lidas = set(request.user.notificacoes_lidas.values_list('id', flat=True))

    contagens = {'todas': len(todas)}
    grupos = []
    for chave, titulo, icone in GRUPOS_NOTIFICACAO:
        itens = [n for n in todas if n.categoria == chave]
        contagens[chave] = len(itens)
        if itens and filtro in ('', chave):
            grupos.append({'chave': chave, 'titulo': titulo, 'icone': icone, 'itens': itens})

    return render(request, 'notificacoes.html', {
        'grupos': grupos,
        'contagens': contagens,
        'filtro': filtro,
        'lidas': lidas,
        'novas': len([n for n in todas if n.id not in lidas]),
        'publicos': Notificacao.PUBLICO_CHOICES,
        'pagina_atual': 'notificacoes',
    })


@mercado_required
@require_POST
def marcar_notificacoes_lidas(request):
    for n in notificacoes_visiveis(request.user):
        n.lida_por.add(request.user)
    return redirect('notificacoes')


@gestor_required
@require_POST
def enviar_comunicado(request):
    mensagem = request.POST.get('mensagem', '').strip()
    publico = request.POST.get('publico', 'todos')
    if publico not in dict(Notificacao.PUBLICO_CHOICES):
        publico = 'todos'

    if not mensagem:
        messages.error(request, 'Escreva o comunicado antes de enviar.')
    else:
        nome = request.user.first_name or request.user.username
        Notificacao.objects.create(
            tipo='comunicado',
            titulo=f'Comunicado de {nome}'[:120],
            mensagem=mensagem,
            publico=publico,
            autor=request.user,
            mercado=mercado_do_usuario(request.user),
        )
        para_quem = dict(Notificacao.PUBLICO_CHOICES)[publico]
        messages.success(request, f'Comunicado enviado. Para: {para_quem.lower()}.')
    return redirect('notificacoes')


# ---------------------------------------------------------------------------
# Configurações do mercado
# ---------------------------------------------------------------------------

@gestor_required
def configuracoes(request):
    form = MercadoForm(request.POST or None, instance=mercado_do_usuario(request.user))
    if form.is_valid():
        form.save()
        messages.success(request, 'Dados do mercado atualizados.')
        return redirect('configuracoes')
    return render(request, 'configuracoes.html', {'form': form, 'pagina_atual': 'configuracoes'})


# ---------------------------------------------------------------------------
# Visão geral (tela 03)
# ---------------------------------------------------------------------------

from django.utils import timezone

from estoque.models import Lote
from .situacao import situacao_do_mercado


def saudacao():
    hora = timezone.localtime().hour
    if hora < 12:
        return 'Bom dia'
    if hora < 18:
        return 'Boa tarde'
    return 'Boa noite'


@mercado_required
def visao_geral(request):
    agora = timezone.localtime()

    situacao = situacao_do_mercado(mercado_do_usuario(request.user))

    com_lotes = [p for p in situacao['produtos'] if p.situacao != 'sem_lotes']
    em_dia = [p for p in com_lotes if p.situacao == 'ok']
    pct_em_dia = round(len(em_dia) / len(com_lotes) * 100) if com_lotes else 0
    # conta também os lotes que já acabaram
    registrados_mes = Lote.todos.filter(
        produto__mercado=mercado_do_usuario(request.user),
        criado_em__year=agora.year, criado_em__month=agora.month,
    ).count()

    return render(request, 'visao_geral.html', {
        'saudacao': saudacao(),
        'pct_em_dia': pct_em_dia,
        'total_em_dia': len(em_dia),
        'total_com_lotes': len(com_lotes),
        'criticos': len(situacao['criticos']),
        'atencao': len(situacao['atencao']),
        'abaixo_minimo': len(situacao['abaixo_minimo']),
        'registrados_mes': registrados_mes,
        'prioridades': situacao['prioridades'],
        'tarefas_total': len(situacao['tarefas']),
        'tarefas_feitas': len(situacao['tarefas']) - len(situacao['pendentes']),
        'proximas_tarefas': situacao['pendentes'][:3],
        'pagina_atual': 'visao_geral',
    })


# ---------------------------------------------------------------------------
# Pepe: respostas com dados do mercado (falas e funções em pepe.py)
# ---------------------------------------------------------------------------

from django.http import JsonResponse

from .context_processors import para_o_template
from .pepe import papel_de, perguntas_para, responder_frase


@login_required
def pepe_resposta(request, pergunta_id):
    """Chama a função da pergunta, se ela existir e for para o papel da pessoa."""
    for pergunta in perguntas_para(papel_de(request.user)):
        if pergunta['id'] == pergunta_id and 'funcao' in pergunta:
            return JsonResponse(pergunta['funcao'](request.user))
    raise Http404


@login_required
@require_POST
def pepe_digitado(request):
    """Responde ao que a pessoa escreveu no chat. A frase não é guardada."""
    if papel_de(request.user) == 'visitante':
        raise Http404
    resposta, pergunta = responder_frase(request.user, request.POST.get('frase', ''))
    pronta = para_o_template(pergunta) if pergunta else {}
    return JsonResponse({
        **resposta,
        'link_texto': pronta.get('link_texto', ''),
        'link_url': pronta.get('link_url', ''),
        # o desenho do Pepe aparece quando está tudo em dia
        'arte': 'dados_url' in pronta and not resposta['itens'],
    })


# ---------------------------------------------------------------------------
# Descubra: modo teste, sem conta (dados em demo.py, falas em pepe.py)
# ---------------------------------------------------------------------------

from django.contrib.auth.views import LogoutView

from . import demo
from .models import Mercado
from .pepe import CHEGADA
from .utils import em_demo


@require_POST
def descubra(request):
    """Abre um mercado de teste novo. Quem já está logado continua na própria conta."""
    if not request.user.is_authenticated:
        login(request, demo.criar_demo())
        request.session.set_expiry(demo.DURACAO)
    return redirect('visao_geral')


@login_required
@require_POST
def trocar_papel(request):
    """O gestor vê o app como a equipe dele vê, e volta. Só existe no modo teste."""
    if not em_demo(request.user):
        raise Http404
    perfil = demo.outro_papel(request.user.perfil)
    login(request, perfil.usuario)
    request.session.set_expiry(demo.DURACAO)
    if perfil.papel == 'gestor':
        return redirect('funcionarios')
    # o funcionário de verdade também começa pelo estoque; trocou=1 abre a explicação
    return redirect(reverse('lista_produtos') + '?trocou=1')


class Sair(LogoutView):
    """Sai da conta. No modo teste, também apaga o mercado de teste."""

    def post(self, request, *args, **kwargs):
        mercado = mercado_do_usuario(request.user) if em_demo(request.user) else None
        resposta = super().post(request, *args, **kwargs)
        if mercado:
            demo.apagar(Mercado.objects.filter(pk=mercado.pk))
        return resposta


@login_required
def chegada_lote(request):
    """A pessoa escolhe o que chegou, vê o registro e o lote vai para o estoque."""
    if not em_demo(request.user):
        raise Http404

    if request.method == 'POST':
        chave = request.POST.get('modelo')
        if chave not in demo.MODELOS:
            raise Http404
        lote = demo.registrar_chegada(mercado_do_usuario(request.user), chave)
        # o estoque lê isto uma vez só, para mostrar o lote chegando
        request.session['chegada'] = {'lote': lote.pk, 'modelo': chave}
        return redirect('lista_produtos')

    return render(request, 'chegada_lote.html', {
        'pergunta': CHEGADA['pergunta'],
        'modelos': [
            {**modelo, **CHEGADA['modelos'][chave], 'chave': chave, 'validade': demo.validade_em(modelo['dias'])}
            for chave, modelo in demo.MODELOS.items()
        ],
        'pagina_atual': 'inventario',
    })
