# descubra: modo teste, sem conta (dados em perene/demo.py, falas em perene/pepe/falas.py)
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .. import demo
from ..pepe.falas import CHEGADA
from ..utils import em_demo, mercado_do_usuario


# abre um mercado de teste novo; quem já está logado continua na própria conta
@require_POST
def descubra(request):
    if not request.user.is_authenticated:
        login(request, demo.criar_demo())
        request.session.set_expiry(demo.DURACAO)
    return redirect('visao_geral')


# o gestor vê o app como a equipe dele vê, e volta; só existe no modo teste
@login_required
@require_POST
def trocar_papel(request):
    if not em_demo(request.user):
        raise Http404
    perfil = demo.outro_papel(request.user.perfil)
    login(request, perfil.usuario)
    request.session.set_expiry(demo.DURACAO)
    if perfil.papel == 'gestor':
        return redirect('funcionarios')
    # o funcionário de verdade também começa pelo estoque; trocou=1 abre a explicação
    return redirect(reverse('lista_produtos') + '?trocou=1')


# a pessoa escolhe o que chegou, vê o registro e o lote vai para o estoque
@login_required
def chegada_lote(request):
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
