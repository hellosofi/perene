from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista_produtos, name='lista_produtos'),
    path('adicionar/', views.adicionar_produto, name='adicionar_produto'),
    path('<int:produto_id>/', views.detalhe_produto, name='detalhe_produto'),
    path('<int:produto_id>/lotes/adicionar/', views.adicionar_lote, name='adicionar_lote'),
    path('<int:produto_id>/lotes/previa/', views.previa_lote, name='previa_lote'),
    path('lotes/<int:lote_id>/editar/', views.editar_lote, name='editar_lote'),
    path('lotes/<int:lote_id>/baixa/', views.dar_baixa, name='dar_baixa'),
]
