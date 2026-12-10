# o que o pepe mostra para cada pessoa, em cada tela
from .falas import DICAS, FALA_PADRAO, FALAS_DEMO, PERGUNTAS


# 'gestor' ou 'funcionario'; quem não tem perfil é tratado como visitante
def papel_de(user):
    perfil = getattr(user, 'perfil', None)
    return perfil.papel if perfil else 'visitante'


def perguntas_para(papel):
    return [p for p in PERGUNTAS if papel in p['para']]


# papel_demo: 'gestor' ou 'funcionario' no modo teste; None fora dele
def fala_da_tela(tela, padrao=FALA_PADRAO, papel_demo=None):
    padrao = DICAS.get(tela, {}).get('fala', padrao)
    return FALAS_DEMO.get(papel_demo, {}).get(tela, padrao)


# as perguntas da dica da tela primeiro, depois as outras
def perguntas_da_tela(papel, tela):
    ids = DICAS.get(tela, {}).get('perguntas', [])
    perguntas = perguntas_para(papel)
    primeiro = sorted((p for p in perguntas if p['id'] in ids), key=lambda p: ids.index(p['id']))
    outras = [p for p in perguntas if p['id'] not in ids and not p.get('so_na_tela')]
    return primeiro + outras
