# visão geral e configurações do mercado
from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from estoque.models import Lote
from ..decorators import gestor_required, mercado_required
from ..forms import MercadoForm
from ..situacao import situacao_do_mercado
from ..utils import mercado_do_usuario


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


@gestor_required
def configuracoes(request):
    form = MercadoForm(request.POST or None, instance=mercado_do_usuario(request.user))
    if form.is_valid():
        form.save()
        messages.success(request, 'Dados do mercado atualizados.')
        return redirect('configuracoes')
    return render(request, 'configuracoes.html', {'form': form, 'pagina_atual': 'configuracoes'})
