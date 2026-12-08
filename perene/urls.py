from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("funcionario/entrar/", views.LoginFuncionario.as_view(), name="login_funcionario"),
    path("funcionario/cadastro/", views.CadastroFuncionario.as_view(), name="cadastro_funcionario"),
    path("gestor/entrar/", views.LoginGestor.as_view(), name="login_gestor"),
    path("gestor/cadastro/", views.CadastroGestor.as_view(), name="cadastro_gestor"),
    path("sair/", views.Sair.as_view(), name="sair"),
    path("descubra/", views.descubra, name="descubra"),
    path("descubra/lote/", views.chegada_lote, name="chegada_lote"),
    path("descubra/papel/", views.trocar_papel, name="trocar_papel"),
    path("visao-geral/", views.visao_geral, name="visao_geral"),
    path("configuracoes/", views.configuracoes, name="configuracoes"),
    path("notificacoes/", views.notificacoes, name="notificacoes"),
    path("notificacoes/lidas/", views.marcar_notificacoes_lidas, name="marcar_notificacoes_lidas"),
    path("pepe/digitado/", views.pepe_digitado, name="pepe_digitado"),
    path("pepe/<slug:pergunta_id>/", views.pepe_resposta, name="pepe_resposta"),
    path("notificacoes/comunicado/", views.enviar_comunicado, name="enviar_comunicado"),
    # path('adicionar/', views.Add_produto.as_view(), name="inserir_produto"),  # saiu do perene --> estoque
    # path('produtos/', views.Produto_view.as_view(), name="lista_produtos")    # saiu do perene --> estoque
]