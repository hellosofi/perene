"""Testes do Descubra, o modo teste sem conta (ver demo.py)."""
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from estoque.models import Lote, Produto

from . import demo
from .fabricas import BaseTeste, criar_funcionario, criar_gestor, criar_mercado
from .models import Mercado
from .pepe.falas import CHEGADA, DICAS, FALAS_DEMO

User = get_user_model()


class EntrarNoDescubraTest(BaseTeste):
    def test_visitante_entra_como_gestor_do_mercadinho(self):
        resposta = self.client.post(reverse('descubra'), follow=True)
        self.assertRedirects(resposta, reverse('visao_geral'))
        self.assertContains(resposta, 'Mercadinho do Pepe')
        self.assertContains(resposta, 'Modo teste')
        self.assertEqual(resposta.context['user'].perfil.papel, 'gestor')

    def test_abrir_o_endereco_direto_nao_cria_nada(self):
        self.assertEqual(self.client.get(reverse('descubra')).status_code, 405)
        self.assertFalse(Mercado.objects.exists())

    def test_quem_esta_logado_continua_na_propria_conta(self):
        gestor = criar_gestor(criar_mercado())
        self.client.force_login(gestor)
        self.assertNotContains(self.client.get(reverse('index')), 'Descubra sem criar conta')
        resposta = self.client.post(reverse('descubra'), follow=True)
        self.assertEqual(resposta.context['user'], gestor)
        self.assertFalse(Mercado.objects.filter(demo=True).exists())

    def test_home_mostra_o_botao_para_o_visitante(self):
        self.assertContains(self.client.get(reverse('index')), 'Descubra sem criar conta')


class RegrasDoDescubraTest(BaseTeste):
    def setUp(self):
        self.client.post(reverse('descubra'))
        self.mercado = Mercado.objects.get(demo=True)

    def test_contas_sem_senha_e_sem_admin(self):
        for usuario in User.objects.all():
            self.assertFalse(usuario.is_staff)
            self.assertFalse(usuario.has_usable_password())
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)

    def test_telas_abrem_sem_convite_nem_configuracoes(self):
        for rota in ('visao_geral', 'lista_produtos', 'funcionarios', 'notificacoes', 'chegada_lote'):
            with self.subTest(rota=rota):
                resposta = self.client.get(reverse(rota))
                self.assertContains(resposta, 'Sair do teste')
                self.assertNotContains(resposta, self.mercado.codigo_convite)
                self.assertNotContains(resposta, 'Configurações')

    def test_codigo_do_mercado_de_teste_nao_serve_para_cadastro(self):
        resposta = self.client.post(reverse('cadastro_funcionario'), {
            'nome': 'Bia', 'email': 'bia@mercado.com', 'senha': 'Senha-Forte-123',
            'confirmar_senha': 'Senha-Forte-123', 'codigo_mercado': self.mercado.codigo_convite,
        })
        self.assertContains(resposta, 'Código de mercado inválido.')

    def test_sair_apaga_o_teste_e_preserva_os_outros(self):
        real = criar_gestor(criar_mercado())
        outro = demo.criar_demo()
        self.assertRedirects(self.client.post(reverse('sair')), reverse('index'))
        self.assertFalse(Mercado.objects.filter(pk=self.mercado.pk).exists())
        self.assertFalse(User.objects.filter(perfil__isnull=True).exists())
        self.assertTrue(User.objects.filter(pk=real.pk).exists())
        self.assertTrue(User.objects.filter(pk=outro.pk).exists())

    def test_criar_minha_conta_encerra_o_teste(self):
        cadastro = reverse('cadastro_gestor')
        self.assertRedirects(self.client.post(reverse('sair'), {'next': cadastro}), cadastro)
        self.assertFalse(Mercado.objects.exists())

    def test_sair_de_conta_real_nao_apaga_nada(self):
        gestor = criar_gestor(criar_mercado())
        self.client.force_login(gestor)
        self.client.post(reverse('sair'))
        self.assertTrue(User.objects.filter(pk=gestor.pk).exists())

    def test_teste_vencido_e_apagado_e_mercado_real_antigo_fica(self):
        real = criar_mercado()
        Mercado.objects.update(criado_em=timezone.now() - timedelta(hours=25))
        demo.criar_demo()
        self.assertFalse(Mercado.objects.filter(pk=self.mercado.pk).exists())
        self.assertTrue(Mercado.objects.filter(pk=real.pk).exists())
        self.assertEqual(User.objects.count(), 3)

    def test_passou_do_limite_apaga_o_mais_antigo(self):
        with patch.object(demo, 'LIMITE', 2):
            demo.criar_demo()
            demo.criar_demo()
        self.assertEqual(Mercado.objects.filter(demo=True).count(), 2)
        self.assertFalse(Mercado.objects.filter(pk=self.mercado.pk).exists())


class ChegadaDoLoteTest(BaseTeste):
    def setUp(self):
        self.client.post(reverse('descubra'))

    def test_cada_modelo_cai_na_coluna_certa(self):
        esperado = {'ok': 'ok', 'vence-logo': 'atencao', 'vencido': 'critico', 'avariado': 'critico'}
        self.assertEqual(set(esperado), set(demo.MODELOS))
        for chave, situacao in esperado.items():
            with self.subTest(modelo=chave):
                resposta = self.client.post(reverse('chegada_lote'), {'modelo': chave}, follow=True)
                self.assertEqual(Lote.objects.latest('pk').situacao, situacao)
                self.assertContains(resposta, CHEGADA['modelos'][chave]['explicacao'])
                self.assertContains(resposta, 'data-chegou', count=1)

    def test_a_chegada_aparece_uma_vez_so(self):
        self.client.post(reverse('chegada_lote'), {'modelo': 'ok'}, follow=True)
        self.assertNotContains(self.client.get(reverse('lista_produtos')), 'data-chegou')

    def test_modelo_desconhecido_nao_registra(self):
        antes = Lote.objects.count()
        self.assertEqual(self.client.post(reverse('chegada_lote'), {'modelo': 'x'}).status_code, 404)
        self.assertEqual(Lote.objects.count(), antes)

    def test_lote_de_um_visitante_nao_aparece_para_o_outro(self):
        outro = demo.criar_demo()
        antes = Lote.objects.filter(produto__mercado=outro.perfil.mercado).count()
        self.client.post(reverse('chegada_lote'), {'modelo': 'ok'})
        self.assertEqual(Lote.objects.filter(produto__mercado=outro.perfil.mercado).count(), antes)

    def test_conta_real_nao_abre_a_chegada(self):
        self.client.force_login(criar_gestor(criar_mercado()))
        self.assertEqual(self.client.get(reverse('chegada_lote')).status_code, 404)
        self.assertEqual(self.client.post(reverse('chegada_lote'), {'modelo': 'ok'}).status_code, 404)

    def test_registrar_lote_comum_leva_aos_lotes_prontos(self):
        url = reverse('adicionar_lote', args=[Produto.objects.first().pk])
        antes = Lote.objects.count()
        self.assertRedirects(self.client.get(url), reverse('chegada_lote'))
        self.assertRedirects(self.client.post(url, {'quantidade': 999}), reverse('chegada_lote'))
        self.assertEqual(Lote.objects.count(), antes)

    def test_falas_e_dados_combinam(self):
        self.assertEqual(set(CHEGADA['modelos']), set(demo.MODELOS))
        for telas in FALAS_DEMO.values():
            self.assertLessEqual(set(telas), set(DICAS))
        self.assertTrue(all(m['produto'] in demo.PRODUTOS for m in demo.MODELOS.values()))
        self.assertEqual(Produto.objects.count(), len(demo.PRODUTOS))


class VerComoFuncionarioTest(BaseTeste):
    def setUp(self):
        self.client.post(reverse('descubra'))
        self.mercado = Mercado.objects.get(demo=True)

    def trocar(self):
        return self.client.post(reverse('trocar_papel'), follow=True)

    def test_gestor_ve_a_tela_da_equipe_com_o_contexto(self):
        resposta = self.trocar()
        perfil = resposta.context['user'].perfil
        self.assertEqual((perfil.papel, perfil.mercado), ('funcionario', self.mercado))
        self.assertEqual(resposta.request['PATH_INFO'], reverse('lista_produtos'))
        self.assertContains(resposta, 'É isto que a sua equipe vê')
        self.assertContains(resposta, 'O que muda para a sua equipe?')
        self.assertNotContains(resposta, 'Oi, Ana')
        self.assertContains(resposta, FALAS_DEMO['funcionario']['lista_produtos'])

    def test_explicacao_abre_so_na_chegada(self):
        self.assertContains(self.trocar(), 'faixa-demo__contexto" open')
        self.assertNotContains(self.client.get(reverse('lista_produtos')), 'faixa-demo__contexto" open')

    def test_na_visao_da_equipe_a_tela_equipe_e_bloqueada(self):
        self.trocar()
        self.assertRedirects(self.client.get(reverse('funcionarios')), reverse('lista_produtos'))

    def test_volta_para_o_mesmo_gestor(self):
        gestor = self.client.get(reverse('visao_geral')).context['user']
        self.trocar()
        resposta = self.trocar()
        self.assertEqual(resposta.context['user'], gestor)
        self.assertRedirects(resposta, reverse('funcionarios'))

    def test_lote_registrado_como_equipe_aparece_para_o_gestor(self):
        self.trocar()
        resposta = self.client.post(reverse('chegada_lote'), {'modelo': 'ok'}, follow=True)
        self.assertContains(resposta, CHEGADA['equipe'])
        lote = Lote.objects.latest('pk')
        self.trocar()
        self.assertIn(lote, self.client.get(reverse('lista_produtos')).context['lotes'])

    def test_sair_na_visao_da_equipe_apaga_o_teste(self):
        self.trocar()
        self.client.post(reverse('sair'))
        self.assertFalse(Mercado.objects.exists())
        self.assertFalse(User.objects.exists())

    def test_conta_real_nunca_troca_de_papel(self):
        mercado = criar_mercado()
        criar_gestor(mercado)
        funcionario = criar_funcionario(mercado)
        self.client.force_login(funcionario)
        self.assertEqual(self.client.post(reverse('trocar_papel')).status_code, 404)
        self.assertEqual(self.client.get(reverse('visao_geral')).context['user'], funcionario)

    def test_link_direto_nao_troca(self):
        self.assertEqual(self.client.get(reverse('trocar_papel')).status_code, 405)
