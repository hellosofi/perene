"""Testes de sistema (ponta a ponta) da tela de equipe.

Como rodar só estes:   python manage.py test funcionarios.tests_selenium
Como pular estes:      python manage.py test --exclude-tag=selenium
"""
from django.test import tag

from perene.fabricas import criar_funcionario, criar_mercado
from perene.selenium_base import BaseTestCase


@tag('selenium')
class EquipeSeleniumTests(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.mercado = criar_mercado('Mercado Sol')

    def test_funcionario_que_digita_o_endereco_da_equipe_volta_ao_estoque_com_aviso(self):
        criar_funcionario(self.mercado, email='func@mercado.com')
        self.entrar_como_funcionario('func@mercado.com')
        self.abrir('funcionarios')
        self.esperar_url('/estoque/')
        self.esperar_texto('Acesso restrito')
