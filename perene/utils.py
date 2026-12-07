def mercado_do_usuario(user):
    """Devolve o mercado do usuário logado, ou None se ele não tiver perfil."""
    perfil = getattr(user, 'perfil', None)
    return perfil.mercado if perfil else None


def em_demo(user):
    """True se a pessoa está no Descubra, o modo teste (ver demo.py)."""
    mercado = mercado_do_usuario(user)
    return mercado is not None and mercado.demo
