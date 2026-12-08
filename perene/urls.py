from django.urls import path
from .views import contas, descubra, mercado, notificacoes, pepe

urlpatterns = [
    path("", contas.index, name="index"),
    path("funcionario/entrar/", contas.LoginFuncionario.as_view(), name="login_funcionario"),
    path("funcionario/cadastro/", contas.CadastroFuncionario.as_view(), name="cadastro_funcionario"),
    path("gestor/entrar/", contas.LoginGestor.as_view(), name="login_gestor"),
    path("gestor/cadastro/", contas.CadastroGestor.as_view(), name="cadastro_gestor"),
    path("sair/", contas.Sair.as_view(), name="sair"),
    path("descubra/", descubra.descubra, name="descubra"),
    path("descubra/lote/", descubra.chegada_lote, name="chegada_lote"),
    path("descubra/papel/", descubra.trocar_papel, name="trocar_papel"),
    path("visao-geral/", mercado.visao_geral, name="visao_geral"),
    path("configuracoes/", mercado.configuracoes, name="configuracoes"),
    path("notificacoes/", notificacoes.notificacoes, name="notificacoes"),
    path("notificacoes/lidas/", notificacoes.marcar_notificacoes_lidas, name="marcar_notificacoes_lidas"),
    path("pepe/digitado/", pepe.pepe_digitado, name="pepe_digitado"),
    path("pepe/<slug:pergunta_id>/", pepe.pepe_resposta, name="pepe_resposta"),
    path("notificacoes/comunicado/", notificacoes.enviar_comunicado, name="enviar_comunicado"),
    # path('adicionar/', views.Add_produto.as_view(), name="inserir_produto"),  # saiu do perene --> estoque
    # path('produtos/', views.Produto_view.as_view(), name="lista_produtos")    # saiu do perene --> estoque
]