# campo para digitar: sem ia, procura palavras conhecidas
import re
import unicodedata

from estoque.models import Produto

from ..utils import mercado_do_usuario
from .dados import falar_dos_produtos
from .escolhas import papel_de, perguntas_para
from .falas import NAO_ENTENDI, PERGUNTAS

LIMITE_DA_FRASE = 100

# frases que começam assim costumam ser dúvidas, não busca de produto
COMECO_DE_DUVIDA = ('como ', 'por que ', 'porque ', 'o que e ')


# 'Tem PÃES?' vira ['tem', 'pae']: minúsculas, sem acento, pontuação nem s do plural
def palavras_de(texto):
    sem_acento = unicodedata.normalize('NFKD', texto.lower()).encode('ascii', 'ignore').decode()
    return [p[:-1] if len(p) > 3 and p.endswith('s') else p for p in re.findall(r'[a-z0-9]+', sem_acento)]


# não ajudam a achar o produto
COMUNS = set(palavras_de(
    'a o as os um uma e de do da dos das no na nos nas em com para pra por que qual quais '
    'quanto quanta quantos quantas quando onde como cade tem temos tenho ter ha existe ainda sobrou '
    'resta restam esta estao ta tao meu minha nosso nossa eu me voce pepe oi ola favor produto '
    'estoque mercado unidade preciso quero saber ver'
))


def combina(palavra, conhecida):
    if conhecida.endswith('*'):
        return palavra.startswith(conhecida[:-1])
    return [palavra] == palavras_de(conhecida)


# a pergunta do papel com mais palavras em comum; no empate, a primeira da lista
def achar_pergunta(papel, palavras):
    def pontos(pergunta):
        return sum(any(combina(p, c) for c in pergunta.get('palavras', [])) for p in set(palavras))

    melhor = max(perguntas_para(papel), key=pontos, default=None)
    return melhor if melhor and pontos(melhor) else None


# produtos do mercado que têm no nome (ou no código) tudo o que a pessoa procurou
def achar_produtos(mercado, palavras):
    busca = [p for p in palavras if p not in COMUNS]
    # 'qual a validade do leite': na segunda tentativa, 'validade' sai da busca
    conhecidas = [c for pergunta in PERGUNTAS for c in pergunta.get('palavras', [])]
    so_nomes = [p for p in busca if not any(combina(p, c) for c in conhecidas)]

    produtos = [
        (produto, palavras_de(f'{produto.nome} {produto.codigo}'))
        for produto in Produto.objects.filter(mercado=mercado).prefetch_related('lotes').order_by('nome')
    ]

    def igual(procurada, nome):
        return procurada == nome

    def comeco(procurada, nome):  # 'refri' acha refrigerante, mas 'sal' não acha salsicha
        return procurada == nome or (len(procurada) > 3 and nome.startswith(procurada))

    for termos in (busca, so_nomes):
        for compara in (igual, comeco):
            achados = [
                produto for produto, nomes in produtos
                if termos and all(any(compara(t, n) for n in nomes) for t in termos)
            ]
            if achados:
                return achados
    return []


# devolve (resposta, pergunta); a pergunta traz o botão de link, se houver
def responder_frase(user, frase):
    palavras = palavras_de(frase[:LIMITE_DA_FRASE])
    pergunta = achar_pergunta(papel_de(user), palavras)
    e_duvida = (' '.join(palavras) + ' ').startswith(COMECO_DE_DUVIDA)

    if not (e_duvida and pergunta):
        produtos = achar_produtos(mercado_do_usuario(user), palavras)
        if produtos:
            return falar_dos_produtos(produtos), None

    if pergunta is None:
        outra = next(p for p in PERGUNTAS if p['id'] == 'outra')
        return {'resposta': NAO_ENTENDI, 'itens': []}, outra
    if 'funcao' in pergunta:
        return pergunta['funcao'](user), pergunta
    return {'resposta': pergunta['resposta'], 'itens': []}, pergunta
