from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.utils import timezone

from .avisos import atualizar_avisos
from .utils import mercado_do_usuario


def eh_gestor(user):
    """True se o usuário tem perfil de gestor."""
    perfil = getattr(user, 'perfil', None)
    return perfil is not None and perfil.papel == 'gestor'


# só passa quem tem mercado; admin sem perfil vai para o admin
def mercado_required(view):
    @wraps(view)
    @login_required
    def protegida(request, *args, **kwargs):
        mercado = mercado_do_usuario(request.user)
        if mercado is None:
            if request.user.is_staff:
                messages.error(request, 'Sua conta não tem mercado. Para usar o app, ela precisa de um Perfil.')
                return redirect('admin:index')
            logout(request)
            return redirect('index')
        # o primeiro acesso do dia confere o que venceu
        if mercado.avisos_em != timezone.localdate():
            atualizar_avisos(mercado)
        return view(request, *args, **kwargs)
    return protegida


def gestor_required(view):
    """Deixa passar só gestores. Os outros voltam para o estoque com um aviso."""
    @wraps(view)
    @mercado_required
    def protegida(request, *args, **kwargs):
        if not eh_gestor(request.user):
            messages.error(request, 'Acesso restrito: esta página é só para gestores.')
            return redirect('lista_produtos')
        return view(request, *args, **kwargs)
    return protegida


def funcionario_required(view):
    """Deixa passar só funcionários. O gestor vai para a tela Equipe."""
    @wraps(view)
    @mercado_required
    def protegida(request, *args, **kwargs):
        if eh_gestor(request.user):
            return redirect('funcionarios')
        return view(request, *args, **kwargs)
    return protegida
