from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from django.db.models import Count, Prefetch, Q
from django.views.decorators.http import require_POST

from perene.decorators import funcionario_required, gestor_required
from perene.utils import mercado_do_usuario
from .forms import TarefaForm
from perene.models import Perfil, TURNO_CHOICES
from .models import Tarefa


def contexto_equipe(mercado):
    funcionarios_do_mercado = Perfil.objects.filter(mercado=mercado, papel='funcionario').select_related('usuario')
    tarefas_do_mercado = Tarefa.objects.filter(mercado=mercado)
    de_hoje = tarefas_do_mercado.de_hoje()

    funcionarios = funcionarios_do_mercado.annotate(
        total_tarefas=Count('tarefas', filter=Q(tarefas__in=de_hoje)),
        tarefas_concluidas=Count('tarefas', filter=Q(tarefas__in=de_hoje, tarefas__concluida=True)),
    ).prefetch_related(Prefetch('tarefas', queryset=de_hoje))

    total_tarefas = de_hoje.count()
    tarefas_concluidas = de_hoje.filter(concluida=True).count()
    pct_conclusao = round(tarefas_concluidas / total_tarefas * 100) if total_tarefas > 0 else 0

    return {
        'funcionarios': funcionarios,
        'pct_conclusao': pct_conclusao,
        'total_tarefas': total_tarefas,
        'tarefas_concluidas': tarefas_concluidas,
        'total_funcionarios': funcionarios_do_mercado.count(),
        'proximos_dias': tarefas_do_mercado.proximos_dias().select_related('responsavel__usuario'),
        'sem_responsavel': de_hoje.filter(responsavel__isnull=True),
        'turnos': TURNO_CHOICES,
        'pagina_atual': 'equipe',
    }


@gestor_required
def equipe(request):
    mercado = mercado_do_usuario(request.user)
    return render(request, 'funcionarios/equipe.html', contexto_equipe(mercado))


@gestor_required
def nova_tarefa(request):
    mercado = mercado_do_usuario(request.user)
    form = TarefaForm(request.POST or None)
    # só dá para escolher como responsável alguém do mesmo mercado
    form.fields['responsavel'].queryset = Perfil.objects.filter(mercado=mercado, papel='funcionario').select_related('usuario')

    if form.is_valid():
        tarefa = form.save(commit=False)
        tarefa.mercado = mercado                                                # 9.5
        tarefa.save()
        messages.success(request, 'Tarefa criada.')
        return redirect('funcionarios')

    contexto = contexto_equipe(mercado)
    contexto['form_tarefa'] = form
    return render(request, 'funcionarios/equipe.html', contexto)


@gestor_required
@require_POST
def mudar_turno(request, perfil_id):
    perfil = get_object_or_404(
        Perfil, pk=perfil_id, mercado=mercado_do_usuario(request.user), papel='funcionario',
    )
    turno = request.POST.get('turno', '')
    # vazio tira a pessoa do turno
    if turno == '' or turno in dict(TURNO_CHOICES):
        perfil.turno = turno
        perfil.save()
        messages.success(request, f'Turno de {perfil.nome} atualizado.')
    return redirect('funcionarios')


@funcionario_required
def minhas_tarefas(request):
    perfil = request.user.perfil
    de_hoje = Tarefa.objects.filter(mercado=perfil.mercado).de_hoje()
    minhas = de_hoje.filter(responsavel=perfil)
    a_fazer = [t for t in minhas if not t.concluida]
    feitas = [t for t in minhas if t.concluida]

    return render(request, 'funcionarios/minhas_tarefas.html', {
        'a_fazer': a_fazer,
        'feitas': feitas,
        'total': len(a_fazer) + len(feitas),
        'sem_responsavel': de_hoje.filter(responsavel=None, concluida=False),
        'pagina_atual': 'minhas_tarefas',
    })


@funcionario_required
@require_POST
def concluir_tarefa(request, tarefa_id):
    """Conclui ou reabre uma tarefa da própria pessoa, ou conclui uma sem responsável."""
    perfil = request.user.perfil
    tarefa = get_object_or_404(
        Tarefa, Q(responsavel=perfil) | Q(responsavel=None, concluida=False),
        pk=tarefa_id, mercado=perfil.mercado,
    )
    tarefa.concluida = request.POST.get('concluida') == '1'
    if tarefa.concluida:
        tarefa.responsavel = perfil  # quem fez a tarefa livre fica registrado
    tarefa.save()
    return redirect('minhas_tarefas')
