# respostas do pepe no chat (ver a pasta perene/pepe)
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.views.decorators.http import require_POST

from ..context_processors import para_o_template
from ..pepe.busca import responder_frase
from ..pepe.escolhas import papel_de, perguntas_para


# chama a função da pergunta, se ela existir e for para o papel da pessoa
@login_required
def pepe_resposta(request, pergunta_id):
    for pergunta in perguntas_para(papel_de(request.user)):
        if pergunta['id'] == pergunta_id and 'funcao' in pergunta:
            return JsonResponse(pergunta['funcao'](request.user))
    raise Http404


# responde ao que a pessoa escreveu no chat; a frase não é guardada
@login_required
@require_POST
def pepe_digitado(request):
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
