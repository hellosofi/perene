from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from estoque.models import Lote, Produto
from perene.models import Mercado, Notificacao, Perfil

User = get_user_model()


class SeparacaoPorMercadoTests(TestCase):
    def setUp(self):
        # dois mercados, cada um com um produto e um lote
        self.mercado_a = Mercado.objects.create(nome='Mercado A')
        self.mercado_b = Mercado.objects.create(nome='Mercado B')

        self.produto_a = Produto.objects.create(nome='Arroz do A', mercado=self.mercado_a)
        self.produto_b = Produto.objects.create(nome='Feijão do B', mercado=self.mercado_b)
        Lote.objects.create(produto=self.produto_a, quantidade=5, local='Prateleira do A')
        Lote.objects.create(produto=self.produto_b, quantidade=5, local='Prateleira do B')

        # um gestor do mercado A, já logado
        self.usuario_a = User.objects.create_user(username='a@teste.com', password='senha-de-teste-123')
        Perfil.objects.create(usuario=self.usuario_a, mercado=self.mercado_a, papel='gestor')
        self.client.force_login(self.usuario_a)

    # Cenário 1: listar apenas dados do próprio mercado
    def test_estoque_mostra_so_o_mercado_do_usuario(self):
        resposta = self.client.get(reverse('lista_produtos'))
        self.assertContains(resposta, 'Prateleira do A')
        self.assertNotContains(resposta, 'Prateleira do B')

    # Cenário 2: tentar acessar registro de outro mercado
    def test_produto_de_outro_mercado_responde_404(self):
        url = reverse('adicionar_lote', args=[self.produto_b.id])
        resposta = self.client.get(url)
        self.assertEqual(resposta.status_code, 404)

    # 9.5: registro novo fica no mercado do usuário
    def test_produto_novo_fica_no_mercado_do_usuario(self):
        self.client.post(reverse('adicionar_produto'), {
            'nome': 'Café', 'estoque_minimo': 0, 'dias_alerta': 7,
        })
        self.assertEqual(Produto.objects.get(nome='Café').mercado, self.mercado_a)

    # 9.4: notificações de outro mercado não aparecem no sino
    def test_notificacao_de_outro_mercado_nao_aparece(self):
        Notificacao.objects.create(tipo='comunicado', titulo='Aviso do A', mensagem='-', mercado=self.mercado_a)
        Notificacao.objects.create(tipo='comunicado', titulo='Aviso do B', mensagem='-', mercado=self.mercado_b)
        resposta = self.client.get(reverse('lista_produtos'))
        titulos = [n.titulo for n in resposta.context['notificacoes']]
        self.assertIn('Aviso do A', titulos)
        self.assertNotIn('Aviso do B', titulos)