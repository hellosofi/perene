from django.db.models import Q

from .models import Notificacao


def mercado_do_usuario(user):
    """Devolve o mercado do usuário logado, ou None se ele não tiver perfil."""
    perfil = getattr(user, 'perfil', None)
    return perfil.mercado if perfil else None


def em_demo(user):
    """True se a pessoa está no Descubra, o modo teste (ver demo.py)."""
    mercado = mercado_do_usuario(user)
    return mercado is not None and mercado.demo


# avisos do mercado que a pessoa pode ver
def notificacoes_visiveis(user):
    visiveis = Notificacao.objects.filter(
        Q(destinatario=None) | Q(destinatario=user), mercado=mercado_do_usuario(user),
    )
    # gestor e quem está sem turno veem todos os turnos
    perfil = getattr(user, 'perfil', None)
    if perfil and perfil.papel == 'funcionario' and perfil.turno:
        visiveis = visiveis.filter(publico__in=['todos', perfil.turno])
    return visiveis
