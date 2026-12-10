from django.urls import path
from . import views

urlpatterns = [
    path('funcionarios/', views.equipe, name='funcionarios'),
    path('funcionarios/tarefas/nova/', views.nova_tarefa, name='nova_tarefa'),
    path('funcionarios/<int:perfil_id>/turno/', views.mudar_turno, name='mudar_turno'),
    path('minhas-tarefas/', views.minhas_tarefas, name='minhas_tarefas'),
    path('minhas-tarefas/<int:tarefa_id>/', views.concluir_tarefa, name='concluir_tarefa'),
]
