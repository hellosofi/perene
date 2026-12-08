# import
from django.db import models
from django.conf import settings 
import secrets

from estoque.models import Produto, Lote
from funcionarios.models import Tarefa

# Create your models here.

# 
def gerar_codigo_convite():
    return secrets.token_hex(4).upper()

class Mercado(models.Model):
    nome = models.CharField(max_length=200)
    cidade = models.CharField(max_length=100, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    demo = models.BooleanField('mercado de teste', default=False, editable=False)  # ver demo.py
    avisos_em = models.DateField(null=True, editable=False)  # último dia em que os avisos foram conferidos
    codigo_convite = models.CharField(
        max_length=8, unique=True, default=gerar_codigo_convite, editable=False
    )    

    def __str__(self):
        return self.nome
        
TURNO_CHOICES = [
    ('manha', 'Turno da manhã'),
    ('tarde', 'Turno da tarde'),
    ('noite', 'Turno da noite'),
]


# nome do cadastro; sem ele, o nome de usuário
def nome_de(usuario):
    return usuario.first_name or usuario.username


class Perfil(models.Model):
    PAPEL_CHOICES = [
        ('gestor', 'Gestor'),
        ('funcionario', 'Funcionário'),
    ]

    @property
    def nome(self):
        return nome_de(self.usuario)

    @property
    def iniciais(self):
        partes = self.nome.split()
        if len(partes) > 1:
            return (partes[0][0] + partes[-1][0]).upper()
        return self.nome[:2].upper()

    usuario = models.OneToOneField( 
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='perfil'
    )
    mercado = models.ForeignKey(
        Mercado, on_delete=models.CASCADE, related_name='perfis'
    )
    papel = models.CharField(max_length=20, choices=PAPEL_CHOICES)
    turno = models.CharField(max_length=10, choices=TURNO_CHOICES, blank=True)  # vazio = sem turno

    def __str__(self):
        return f'{self.usuario} ({self.get_papel_display()}) - {self.mercado}'


class Notificacao(models.Model):

    TIPO_CHOICES = [
        ('Estoque', [
            ('use_soon', 'Vencimento próximo'),
            ('expired', 'Lote vencido'),
            ('low_stock', 'Estoque baixo'),
            ('damaged', 'Lote danificado'),
            ('undocumented', 'Não cadastrado'),
            ('surplus', 'Excedente'),
            
        ]),

        ('Equipe', [
            ('tarefa', 'Tarefa'),
        ]),
        
        # escrita à mão pelo gestor
        ('Comunicação', [
            ('comunicado', 'Comunicado'),
        ]),
    ]

    PUBLICO_CHOICES = [('todos', 'Toda a equipe'), *TURNO_CHOICES]

    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    titulo = models.CharField(max_length=250)
    mensagem = models.TextField()
    criada_em = models.DateTimeField(auto_now_add=True)
    lida_por = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='notificacoes_lidas'
    )
    publico = models.CharField(max_length=10, choices=PUBLICO_CHOICES, default='todos')


    # origem
    produto = models.ForeignKey(
        Produto, null=True, blank=True, on_delete=models.CASCADE, related_name='notificacoes'
    )

    lote = models.ForeignKey(
        Lote, null=True, blank=True, on_delete=models.CASCADE, related_name='notificacoes'
    )    

    tarefa = models.ForeignKey(
        Tarefa, null=True, blank=True, on_delete=models.CASCADE, related_name='notificacoes'
    )

    # enviado para:
    destinatario = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
        related_name='notificacoes_recebidas'
    )

    # criada por:  
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='notificacoes_enviadas'
    )
    mercado = models.ForeignKey(                                  
        Mercado, on_delete=models.CASCADE,
        related_name='notificacoes',
    )
    class Meta:
        ordering = ['-criada_em']

    def __str__(self):
        return f'{self.get_tipo_display()}: {self.titulo}'

    @property
    def categoria(self):
        if self.tipo == 'comunicado':
            return 'comunicado'
        return 'estoque' if self.produto_id else 'equipe'

    def foi_lida_por(self, usuario):
        return self.lida_por.filter(pk=usuario.pk).exists()
