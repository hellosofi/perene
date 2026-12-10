# tela de notificações e comunicados
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from ..decorators import gestor_required, mercado_required
from ..models import Notificacao
from ..utils import mercado_do_usuario, notificacoes_visiveis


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
    request.user.notificacoes_lidas.add(*notificacoes_visiveis(request.user))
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
        Notificacao.objects.create(
            tipo='comunicado',
            titulo=f'Comunicado de {request.user.perfil.nome}'[:120],
            mensagem=mensagem,
            publico=publico,
            autor=request.user,
            mercado=mercado_do_usuario(request.user),
        )
        para_quem = dict(Notificacao.PUBLICO_CHOICES)[publico]
        messages.success(request, f'Comunicado enviado. Para: {para_quem.lower()}.')
    return redirect('notificacoes')
