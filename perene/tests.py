"""Testes do app perene (mercado, perfis, login, cadastro e notificações).

Organização (pirâmide de testes):
  - Unidade: modelos, utilitários, permissões e formulários.
  - Integração: telas de login/cadastro, logout e proteção de acesso.
Os testes de sistema (Selenium) ficam em tests_selenium.py.
"""
from datetime import time
from unittest.mock import patch
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, connection, transaction
from django.test import RequestFactory, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from estoque.models import Produto

from .avisos import atualizar_avisos
from .context_processors import notificacoes, url_do_link
from .decorators import eh_gestor
from .fabricas import (
    SENHA, BaseTeste, criar_funcionario, criar_gestor,
    criar_lote, criar_mercado, criar_produto, criar_tarefa, dias_a_partir_de_hoje,
)
from .forms import (
    CadastroFuncionarioForm, CadastroGestorForm,
    LoginFuncionarioForm, LoginGestorForm,
)
from .models import Mercado, Notificacao, Perfil, gerar_codigo_convite
from .pepe.busca import achar_pergunta, palavras_de
from .pepe.escolhas import perguntas_para
from .pepe.falas import DICAS, NAO_ENTENDI, PERGUNTAS, TITULO_404
from .utils import mercado_do_usuario
from .views.mercado import saudacao

User = get_user_model()

CODIGO_GESTOR = 'codigo-de-teste'



# UNIDADE: modelos e utilitários


class CodigoConviteTests(BaseTeste):
    def test_codigo_tem_8_caracteres_hexadecimais_maiusculos(self):
        self.assertRegex(gerar_codigo_convite(), r'^[0-9A-F]{8}$')

    def test_dois_codigos_gerados_sao_diferentes(self):
        self.assertNotEqual(gerar_codigo_convite(), gerar_codigo_convite())


class MercadoModelTests(BaseTeste):
    def test_mercado_recebe_codigo_de_convite_automaticamente(self):
        self.assertRegex(criar_mercado().codigo_convite, r'^[0-9A-F]{8}$')

    def test_mercados_diferentes_tem_codigos_diferentes(self):
        a, b = criar_mercado('A'), criar_mercado('B')
        self.assertNotEqual(a.codigo_convite, b.codigo_convite)

    def test_codigo_de_convite_nao_e_editavel(self):
        self.assertFalse(Mercado._meta.get_field('codigo_convite').editable)

    def test_str_e_o_nome(self):
        self.assertEqual(str(criar_mercado('Mercado Sol')), 'Mercado Sol')

    def test_cidade_e_opcional(self):
        self.assertEqual(Mercado.objects.create(nome='Sem cidade').cidade, '')


class PerfilModelTests(BaseTeste):
    def test_str_mostra_usuario_papel_e_mercado(self):
        usuario = criar_gestor(criar_mercado('Mercado Sol'), email='ana@x.com')
        self.assertEqual(str(usuario.perfil), 'ana@x.com (Gestor) - Mercado Sol')

    def test_apagar_o_usuario_apaga_o_perfil(self):
        usuario = criar_funcionario(criar_mercado())
        usuario.delete()
        self.assertEqual(Perfil.objects.count(), 0)

    def test_apagar_o_mercado_apaga_os_perfis(self):
        mercado = criar_mercado()
        criar_funcionario(mercado)
        mercado.delete()
        self.assertEqual(Perfil.objects.count(), 0)


class NotificacaoModelTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()

    def nova(self, **campos):
        dados = {'tipo': 'comunicado', 'titulo': 'Aviso', 'mensagem': 'Texto', 'mercado': self.mercado}
        dados.update(campos)
        return Notificacao.objects.create(**dados)

    def test_str_mostra_tipo_e_titulo(self):
        self.assertEqual(str(self.nova(titulo='Reunião')), 'Comunicado: Reunião')

    def test_categoria_de_comunicado(self):
        self.assertEqual(self.nova().categoria, 'comunicado')

    def test_categoria_de_estoque_quando_ha_produto(self):
        produto = criar_produto(self.mercado)
        self.assertEqual(self.nova(tipo='use_soon', produto=produto).categoria, 'estoque')

    def test_categoria_de_equipe_quando_nao_ha_produto(self):
        self.assertEqual(self.nova(tipo='tarefa').categoria, 'equipe')

    def test_nao_foi_lida_no_inicio(self):
        usuario = criar_funcionario(self.mercado)
        self.assertFalse(self.nova().foi_lida_por(usuario))

    def test_foi_lida_depois_de_marcada(self):
        usuario = criar_funcionario(self.mercado)
        notificacao = self.nova()
        notificacao.lida_por.add(usuario)
        self.assertTrue(notificacao.foi_lida_por(usuario))

    def test_leitura_de_um_usuario_nao_vale_para_outro(self):
        lido = criar_funcionario(self.mercado, email='a@x.com')
        outro = criar_funcionario(self.mercado, email='b@x.com')
        notificacao = self.nova()
        notificacao.lida_por.add(lido)
        self.assertFalse(notificacao.foi_lida_por(outro))

    def test_publico_padrao_e_toda_a_equipe(self):
        self.assertEqual(self.nova().publico, 'todos')

    def test_mais_recentes_aparecem_primeiro(self):
        antiga = self.nova(titulo='Antiga')
        recente = self.nova(titulo='Recente')
        self.assertEqual(list(Notificacao.objects.all()), [recente, antiga])


class MercadoDoUsuarioTests(BaseTeste):
    def test_devolve_o_mercado_do_perfil(self):
        mercado = criar_mercado()
        self.assertEqual(mercado_do_usuario(criar_gestor(mercado)), mercado)

    def test_usuario_sem_perfil_devolve_none(self):
        sem_perfil = User.objects.create_user(username='admin', password=SENHA)
        self.assertIsNone(mercado_do_usuario(sem_perfil))


class EhGestorTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()

    def test_gestor(self):
        self.assertTrue(eh_gestor(criar_gestor(self.mercado)))

    def test_funcionario_nao_e_gestor(self):
        self.assertFalse(eh_gestor(criar_funcionario(self.mercado)))

    def test_usuario_sem_perfil_nao_e_gestor(self):
        sem_perfil = User.objects.create_superuser(username='root', password=SENHA)
        self.assertFalse(eh_gestor(sem_perfil))


class ContextProcessorNotificacoesTests(BaseTeste):
    def setUp(self):
        self.fabrica = RequestFactory()
        self.mercado = criar_mercado()
        self.usuario = criar_funcionario(self.mercado)

    def contexto_de(self, usuario):
        requisicao = self.fabrica.get('/')
        requisicao.user = usuario
        return notificacoes(requisicao)

    def nova(self, **campos):
        dados = {'tipo': 'comunicado', 'titulo': 'Aviso', 'mensagem': 'Texto', 'mercado': self.mercado}
        dados.update(campos)
        return Notificacao.objects.create(**dados)

    def test_visitante_anonimo_nao_recebe_nada(self):
        self.assertEqual(self.contexto_de(AnonymousUser()), {})

    def test_conta_notificacoes_novas_do_mercado(self):
        self.nova()
        self.nova()
        self.assertEqual(self.contexto_de(self.usuario)['notificacoes_novas'], 2)

    def test_notificacao_lida_nao_conta_como_nova(self):
        self.nova().lida_por.add(self.usuario)
        self.assertEqual(self.contexto_de(self.usuario)['notificacoes_novas'], 0)

    def test_nao_mostra_notificacao_de_outro_mercado(self):
        self.nova(mercado=criar_mercado('Outro'))
        self.assertEqual(self.contexto_de(self.usuario)['notificacoes_novas'], 0)

    def test_mostra_notificacao_enviada_so_para_o_usuario(self):
        self.nova(destinatario=self.usuario)
        self.assertEqual(self.contexto_de(self.usuario)['notificacoes_novas'], 1)

    def test_esconde_notificacao_enviada_para_outra_pessoa(self):
        colega = criar_funcionario(self.mercado, email='colega@x.com')
        self.nova(destinatario=colega)
        self.assertEqual(self.contexto_de(self.usuario)['notificacoes_novas'], 0)

    def test_lista_limitada_a_10_notificacoes(self):
        Notificacao.objects.bulk_create(
            [Notificacao(tipo='comunicado', titulo=f'Aviso {n}', mensagem='x', mercado=self.mercado)
             for n in range(12)]
        )
        self.assertEqual(len(self.contexto_de(self.usuario)['notificacoes']), 10)


# ---------------------------------------------------------------------------
# UNIDADE: formulários de cadastro
# ---------------------------------------------------------------------------

class CadastroFuncionarioFormTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.dados = {
            'nome': 'Maria Souza', 'email': 'maria@mercado.com',
            'senha': SENHA, 'confirmar_senha': SENHA,
            'codigo_mercado': self.mercado.codigo_convite,
        }

    def form(self, **alteracoes):
        return CadastroFuncionarioForm({**self.dados, **alteracoes})

    def test_dados_corretos_sao_validos(self):
        self.assertTrue(self.form().is_valid())

    def test_email_repetido_e_recusado(self):
        criar_funcionario(self.mercado, email='maria@mercado.com')
        self.assertIn('email', self.form().errors)

    def test_email_repetido_com_outra_caixa_tambem_e_recusado(self):
        criar_funcionario(self.mercado, email='maria@mercado.com')
        self.assertIn('email', self.form(email='MARIA@Mercado.com').errors)

    def test_senhas_diferentes_sao_recusadas(self):
        self.assertIn('confirmar_senha', self.form(confirmar_senha='Outra-Senha-9').errors)

    def test_senha_so_com_numeros_e_recusada(self):
        self.assertIn('senha', self.form(senha='83920174', confirmar_senha='83920174').errors)

    def test_senha_curta_e_recusada(self):
        self.assertIn('senha', self.form(senha='Ab1!', confirmar_senha='Ab1!').errors)

    def test_senha_muito_comum_e_recusada(self):
        self.assertIn('senha', self.form(senha='password', confirmar_senha='password').errors)

    def test_senha_parecida_com_o_email_e_recusada(self):
        dados = {'email': 'mariasouza@mercado.com', 'senha': 'mariasouza', 'confirmar_senha': 'mariasouza'}
        self.assertIn('senha', self.form(**dados).errors)

    def test_codigo_de_mercado_inexistente_e_recusado(self):
        self.assertIn('codigo_mercado', self.form(codigo_mercado='ZZZZZZZZ').errors)

    def test_codigo_aceita_minusculas_e_espacos(self):
        codigo = f'  {self.mercado.codigo_convite.lower()} '
        self.assertTrue(self.form(codigo_mercado=codigo).is_valid())

    def test_nome_e_obrigatorio(self):
        self.assertIn('nome', self.form(nome='').errors)

    def test_email_invalido_e_recusado(self):
        self.assertIn('email', self.form(email='isso-nao-e-email').errors)

    def test_finalizar_cria_usuario_comum(self):
        formulario = self.form()
        formulario.is_valid()
        self.assertFalse(formulario.finalizar().is_staff)

    def test_finalizar_cria_perfil_de_funcionario_no_mercado_do_codigo(self):
        formulario = self.form()
        formulario.is_valid()
        perfil = formulario.finalizar().perfil
        self.assertEqual((perfil.papel, perfil.mercado), ('funcionario', self.mercado))

    def test_finalizar_guarda_o_email_em_minusculas_como_usuario(self):
        formulario = self.form(email='Maria@Mercado.COM')
        formulario.is_valid()
        self.assertEqual(formulario.finalizar().username, 'maria@mercado.com')

    def test_finalizar_nao_guarda_a_senha_em_texto_puro(self):
        formulario = self.form()
        formulario.is_valid()
        self.assertNotEqual(formulario.finalizar().password, SENHA)


@override_settings(GESTOR_CODIGO_CONVITE=CODIGO_GESTOR)
class CadastroGestorFormTests(BaseTeste):
    def setUp(self):
        self.dados = {
            'nome': 'Carlos Lima', 'email': 'carlos@mercado.com',
            'senha': SENHA, 'confirmar_senha': SENHA,
            'codigo': CODIGO_GESTOR, 'nome_mercado': 'Mercado Sol', 'cidade_mercado': 'Olinda',
        }

    def form(self, **alteracoes):
        return CadastroGestorForm({**self.dados, **alteracoes})

    def test_dados_corretos_sao_validos(self):
        self.assertTrue(self.form().is_valid())

    def test_codigo_errado_e_recusado(self):
        self.assertIn('codigo', self.form(codigo='errado').errors)

    def test_codigo_vazio_e_recusado(self):
        self.assertIn('codigo', self.form(codigo='').errors)

    @override_settings(GESTOR_CODIGO_CONVITE=None)
    def test_sem_codigo_configurado_o_cadastro_fica_desativado(self):
        self.assertIn('desativado', self.form().errors['codigo'][0])

    def test_nome_do_mercado_e_obrigatorio(self):
        self.assertIn('nome_mercado', self.form(nome_mercado='').errors)

    def test_cidade_e_opcional(self):
        self.assertTrue(self.form(cidade_mercado='').is_valid())

    def test_senhas_diferentes_sao_recusadas(self):
        self.assertIn('confirmar_senha', self.form(confirmar_senha='Outra-Senha-9').errors)

    def test_finalizar_cria_usuario_de_equipe_gestora(self):
        formulario = self.form()
        formulario.is_valid()
        self.assertTrue(formulario.finalizar().is_staff)

    def test_finalizar_cria_o_mercado_com_os_dados_informados(self):
        formulario = self.form()
        formulario.is_valid()
        mercado = formulario.finalizar().perfil.mercado
        self.assertEqual((mercado.nome, mercado.cidade), ('Mercado Sol', 'Olinda'))

    def test_finalizar_cria_perfil_de_gestor(self):
        formulario = self.form()
        formulario.is_valid()
        self.assertEqual(formulario.finalizar().perfil.papel, 'gestor')


# ---------------------------------------------------------------------------
# UNIDADE: formulários de login
# ---------------------------------------------------------------------------

class LoginFuncionarioFormTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.funcionario = criar_funcionario(self.mercado, email='func@mercado.com')

    def form(self, email='func@mercado.com', senha=SENHA):
        return LoginFuncionarioForm({'email': email, 'senha': senha})

    def test_credenciais_corretas_sao_validas(self):
        self.assertTrue(self.form().is_valid())

    def test_finalizar_devolve_o_usuario_autenticado(self):
        formulario = self.form()
        formulario.is_valid()
        self.assertEqual(formulario.finalizar(), self.funcionario)

    def test_email_em_outra_caixa_funciona(self):
        self.assertTrue(self.form(email='FUNC@Mercado.com').is_valid())

    def test_senha_errada_e_recusada(self):
        self.assertIn('incorretos', self.form(senha='errada').non_field_errors()[0])

    def test_email_inexistente_e_recusado(self):
        self.assertIn('incorretos', self.form(email='ninguem@x.com').non_field_errors()[0])

    def test_mensagem_nao_revela_se_o_email_existe(self):
        senha_errada = self.form(senha='errada').non_field_errors()
        email_inexistente = self.form(email='ninguem@x.com').non_field_errors()
        self.assertEqual(senha_errada, email_inexistente)

    def test_conta_de_gestor_e_encaminhada_ao_login_de_gestor(self):
        criar_gestor(self.mercado, email='chefe@mercado.com')
        formulario = self.form(email='chefe@mercado.com')
        self.assertIn('gestor', formulario.non_field_errors()[0])

    def test_conta_inativa_nao_entra(self):
        self.funcionario.is_active = False
        self.funcionario.save()
        self.assertFalse(self.form().is_valid())


class LoginGestorFormTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.gestor = criar_gestor(self.mercado, email='chefe@mercado.com')

    def form(self, usuario='chefe@mercado.com', senha=SENHA):
        return LoginGestorForm({'usuario': usuario, 'senha': senha})

    def test_entra_pelo_nome_de_usuario(self):
        self.assertTrue(self.form(usuario='chefe@mercado.com').is_valid())

    def test_entra_pelo_email_quando_o_usuario_e_diferente(self):
        chefe = User.objects.create_user(username='chefao', email='chefao@x.com', password=SENHA)
        Perfil.objects.create(usuario=chefe, mercado=self.mercado, papel='gestor')
        self.assertTrue(self.form(usuario='CHEFAO@x.com').is_valid())

    def test_quem_decide_e_o_papel_e_nao_o_is_staff(self):
        self.gestor.is_staff = False
        self.gestor.save()
        self.assertTrue(self.form().is_valid())

        funcionario = criar_funcionario(self.mercado, email='func@mercado.com')
        funcionario.is_staff = True
        funcionario.save()
        self.assertFalse(self.form(usuario='func@mercado.com').is_valid())

    def test_superusuario_sem_perfil_nao_entra(self):
        # ele usa o /admin/; no app, não teria mercado para mostrar
        User.objects.create_superuser(username='admin', password=SENHA)
        self.assertFalse(self.form(usuario='admin').is_valid())

    def test_senha_errada_e_recusada(self):
        self.assertIn('incorretos', self.form(senha='errada').non_field_errors()[0])

    def test_usuario_inexistente_e_recusado(self):
        self.assertIn('incorretos', self.form(usuario='fantasma').non_field_errors()[0])

    def test_funcionario_e_encaminhado_ao_login_de_funcionario(self):
        criar_funcionario(self.mercado, email='func@mercado.com')
        formulario = self.form(usuario='func@mercado.com')
        self.assertIn('funcionário', formulario.non_field_errors()[0])

    def test_finalizar_devolve_o_usuario_autenticado(self):
        formulario = self.form()
        formulario.is_valid()
        self.assertEqual(formulario.finalizar(), self.gestor)


# ---------------------------------------------------------------------------
# INTEGRAÇÃO: telas de entrada
# ---------------------------------------------------------------------------

class PaginasPublicasTests(BaseTeste):
    def test_raiz_do_site_redireciona_para_a_pagina_inicial(self):
        self.assertRedirects(self.client.get('/'), reverse('index'), fetch_redirect_response=False)

    def test_pagina_inicial_abre(self):
        self.assertTemplateUsed(self.client.get(reverse('index')), 'index.html')

    def test_login_de_funcionario_abre(self):
        self.assertEqual(self.client.get(reverse('login_funcionario')).status_code, 200)

    def test_cadastro_de_funcionario_abre(self):
        self.assertEqual(self.client.get(reverse('cadastro_funcionario')).status_code, 200)

    def test_login_de_gestor_abre(self):
        self.assertEqual(self.client.get(reverse('login_gestor')).status_code, 200)

    def test_cadastro_de_gestor_abre(self):
        self.assertEqual(self.client.get(reverse('cadastro_gestor')).status_code, 200)

    def test_telas_de_entrada_usam_o_mesmo_template(self):
        self.assertTemplateUsed(self.client.get(reverse('login_gestor')), 'auth.html')

    def test_tema_do_login_de_gestor(self):
        self.assertEqual(self.client.get(reverse('login_gestor')).context['tema'], 'gestor')

    def test_tema_do_login_de_funcionario(self):
        self.assertEqual(self.client.get(reverse('login_funcionario')).context['tema'], 'funcionario')

    def test_url_inexistente_da_404(self):
        self.assertEqual(self.client.get('/nao-existe/').status_code, 404)


class LoginFuncionarioViewTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        criar_funcionario(self.mercado, email='func@mercado.com')
        self.url = reverse('login_funcionario')

    def test_login_correto_leva_ao_estoque(self):
        resposta = self.client.post(self.url, {'email': 'func@mercado.com', 'senha': SENHA})
        self.assertRedirects(resposta, reverse('lista_produtos'))

    def test_login_correto_abre_a_sessao(self):
        self.client.post(self.url, {'email': 'func@mercado.com', 'senha': SENHA})
        self.assertIn('_auth_user_id', self.client.session)

    def test_senha_errada_fica_na_tela_com_erro(self):
        resposta = self.client.post(self.url, {'email': 'func@mercado.com', 'senha': 'errada'})
        self.assertContains(resposta, 'E-mail ou senha incorretos.')

    def test_senha_errada_nao_abre_a_sessao(self):
        self.client.post(self.url, {'email': 'func@mercado.com', 'senha': 'errada'})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_campos_vazios_mostram_erro_de_obrigatorio(self):
        resposta = self.client.post(self.url, {'email': '', 'senha': ''})
        self.assertEqual(sorted(resposta.context['form'].errors), ['email', 'senha'])


class LoginGestorViewTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        criar_gestor(self.mercado, email='chefe@mercado.com')
        self.url = reverse('login_gestor')

    def test_senha_errada_fica_na_tela_com_erro(self):
        resposta = self.client.post(self.url, {'usuario': 'chefe@mercado.com', 'senha': 'errada'})
        self.assertContains(resposta, 'Usuário ou senha incorretos.')

    def test_funcionario_nao_entra_pelo_login_de_gestor(self):
        criar_funcionario(self.mercado, email='func@mercado.com')
        self.client.post(self.url, {'usuario': 'func@mercado.com', 'senha': SENHA})
        self.assertNotIn('_auth_user_id', self.client.session)


class CadastroFuncionarioViewTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.url = reverse('cadastro_funcionario')
        self.dados = {
            'nome': 'Maria Souza', 'email': 'maria@mercado.com',
            'senha': SENHA, 'confirmar_senha': SENHA,
            'codigo_mercado': self.mercado.codigo_convite,
        }

    def test_cadastro_correto_leva_ao_estoque(self):
        self.assertRedirects(self.client.post(self.url, self.dados), reverse('lista_produtos'))

    def test_cadastro_correto_ja_deixa_a_pessoa_logada(self):
        self.client.post(self.url, self.dados)
        self.assertIn('_auth_user_id', self.client.session)

    def test_cadastro_correto_cria_o_usuario(self):
        self.client.post(self.url, self.dados)
        self.assertTrue(User.objects.filter(email='maria@mercado.com').exists())

    def test_codigo_invalido_nao_cria_usuario(self):
        self.client.post(self.url, {**self.dados, 'codigo_mercado': 'ZZZZZZZZ'})
        self.assertEqual(User.objects.count(), 0)

    def test_codigo_invalido_mostra_o_erro_na_tela(self):
        resposta = self.client.post(self.url, {**self.dados, 'codigo_mercado': 'ZZZZZZZZ'})
        self.assertContains(resposta, 'Código de mercado inválido.')

    def test_cadastro_repetido_nao_duplica_usuario(self):
        self.client.post(self.url, self.dados)
        self.client.logout()
        self.client.post(self.url, self.dados)
        self.assertEqual(User.objects.count(), 1)

    def test_senhas_diferentes_nao_criam_usuario(self):
        self.client.post(self.url, {**self.dados, 'confirmar_senha': 'Outra-Senha-9'})
        self.assertEqual(User.objects.count(), 0)

    def test_tela_mostra_o_aviso_do_codigo_do_mercado(self):
        self.assertContains(self.client.get(self.url), 'Você vai precisar do código do mercado')


@override_settings(GESTOR_CODIGO_CONVITE=CODIGO_GESTOR)
class CadastroGestorViewTests(BaseTeste):
    def setUp(self):
        self.url = reverse('cadastro_gestor')
        self.dados = {
            'nome': 'Carlos Lima', 'email': 'carlos@mercado.com',
            'senha': SENHA, 'confirmar_senha': SENHA,
            'codigo': CODIGO_GESTOR, 'nome_mercado': 'Mercado Sol', 'cidade_mercado': 'Olinda',
        }

    def test_cadastro_correto_cria_o_mercado(self):
        self.client.post(self.url, self.dados)
        self.assertTrue(Mercado.objects.filter(nome='Mercado Sol').exists())

    def test_cadastro_correto_cria_gestor_com_perfil(self):
        self.client.post(self.url, self.dados)
        usuario = User.objects.get(email='carlos@mercado.com')
        self.assertEqual((usuario.is_staff, usuario.perfil.papel), (True, 'gestor'))

    def test_codigo_errado_nao_cria_usuario(self):
        self.client.post(self.url, {**self.dados, 'codigo': 'errado'})
        self.assertEqual(User.objects.count(), 0)

    def test_codigo_errado_nao_cria_mercado(self):
        self.client.post(self.url, {**self.dados, 'codigo': 'errado'})
        self.assertEqual(Mercado.objects.count(), 0)

    def test_codigo_errado_mostra_o_erro_na_tela(self):
        resposta = self.client.post(self.url, {**self.dados, 'codigo': 'errado'})
        self.assertContains(resposta, 'Código de acesso inválido.')

    @override_settings(GESTOR_CODIGO_CONVITE=None)
    def test_cadastro_desativado_sem_codigo_configurado(self):
        self.client.post(self.url, self.dados)
        self.assertEqual(User.objects.count(), 0)

    def test_gestor_novo_ve_o_codigo_do_mercado_na_tela_de_equipe(self):
        self.client.post(self.url, self.dados)
        codigo = Mercado.objects.get().codigo_convite
        self.assertContains(self.client.get(reverse('funcionarios')), codigo)


class LogoutTests(BaseTeste):
    def setUp(self):
        self.client.force_login(criar_funcionario(criar_mercado()))

    def test_sair_por_post_encerra_a_sessao(self):
        self.client.post(reverse('sair'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_sair_leva_para_a_pagina_inicial(self):
        resposta = self.client.post(reverse('sair'))
        self.assertRedirects(resposta, reverse('index'))

    def test_sair_por_get_nao_e_permitido(self):
        self.assertEqual(self.client.get(reverse('sair')).status_code, 405)

    def test_sair_por_get_nao_encerra_a_sessao(self):
        self.client.get(reverse('sair'))
        self.assertIn('_auth_user_id', self.client.session)


class ProtecaoDeAcessoTests(BaseTeste):
    """Quem não está logado volta para a página inicial; funcionário não vê a Equipe."""

    def setUp(self):
        self.mercado = criar_mercado()

    def assertVoltaParaInicio(self, url):
        esperado = f"{reverse('index')}?next={url}"
        self.assertRedirects(self.client.get(url), esperado, fetch_redirect_response=False)

    def test_visitante_nao_abre_o_estoque(self):
        self.assertVoltaParaInicio(reverse('lista_produtos'))

    def test_visitante_nao_abre_o_cadastro_de_produto(self):
        self.assertVoltaParaInicio(reverse('adicionar_produto'))

    def test_visitante_nao_abre_o_registro_de_lote(self):
        self.assertVoltaParaInicio(reverse('adicionar_lote', args=[1]))

    def test_visitante_nao_abre_a_equipe(self):
        self.assertVoltaParaInicio(reverse('funcionarios'))

    def test_visitante_nao_consegue_criar_produto_por_post(self):
        self.client.post(reverse('adicionar_produto'), {'nome': 'Invasor'})
        self.assertEqual(Produto.objects.count(), 0)

    def test_funcionario_nao_abre_a_equipe(self):
        self.client.force_login(criar_funcionario(self.mercado))
        resposta = self.client.get(reverse('funcionarios'))
        self.assertRedirects(resposta, reverse('lista_produtos'))

    def test_funcionario_barrado_recebe_aviso(self):
        self.client.force_login(criar_funcionario(self.mercado))
        resposta = self.client.get(reverse('funcionarios'), follow=True)
        self.assertContains(resposta, 'Acesso restrito')

    def test_gestor_abre_a_equipe(self):
        self.client.force_login(criar_gestor(self.mercado))
        self.assertEqual(self.client.get(reverse('funcionarios')).status_code, 200)

    def test_menu_do_gestor_tem_o_link_da_equipe(self):
        self.client.force_login(criar_gestor(self.mercado))
        self.assertContains(self.client.get(reverse('lista_produtos')), reverse('funcionarios'))

    def test_menu_do_funcionario_nao_tem_o_link_da_equipe(self):
        self.client.force_login(criar_funcionario(self.mercado))
        self.assertNotContains(self.client.get(reverse('lista_produtos')), reverse('funcionarios'))


class ConfiguracoesTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado('Mercado Sol')
        self.url = reverse('configuracoes')
        self.client.force_login(criar_gestor(self.mercado))

    def test_menu_leva_para_configuracoes_e_nao_para_o_admin(self):
        resposta = self.client.get(reverse('visao_geral'))
        self.assertContains(resposta, f'href="{self.url}"')
        self.assertNotContains(resposta, f'href="{reverse("admin:index")}"')

    def test_iniciais_do_topo_sao_as_mesmas_da_equipe(self):
        gestor = self.mercado.perfis.get().usuario
        gestor.first_name = 'Ana Souza'
        gestor.save()
        resposta = self.client.get(self.url)
        self.assertContains(resposta, 'aria-label="Configurações">AS</a>')
        self.assertContains(resposta, 'Gestor · Ana Souza')

    def test_gestor_muda_so_o_proprio_mercado(self):
        outro = criar_mercado('Outro')
        codigo = self.mercado.codigo_convite
        self.assertRedirects(self.client.post(self.url, {'nome': 'Mercado Lua', 'cidade': 'Olinda'}), self.url)
        self.mercado.refresh_from_db()
        outro.refresh_from_db()
        self.assertEqual((self.mercado.nome, self.mercado.cidade), ('Mercado Lua', 'Olinda'))
        self.assertEqual((self.mercado.codigo_convite, outro.nome), (codigo, 'Outro'))

    def test_nome_vazio_nao_salva(self):
        self.assertTrue(self.client.post(self.url, {'nome': ' ', 'cidade': ''}).context['form'].errors)
        self.mercado.refresh_from_db()
        self.assertEqual(self.mercado.nome, 'Mercado Sol')

    def test_funcionario_nao_entra_nem_ve_o_link(self):
        self.client.force_login(criar_funcionario(self.mercado))
        self.assertRedirects(self.client.get(self.url), reverse('lista_produtos'))
        self.assertNotContains(self.client.get(reverse('lista_produtos')), self.url)


# mais produtos não podem virar mais consultas ao banco
class ConsultasAoBancoTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.client.force_login(criar_gestor(self.mercado))
        self.produto = criar_produto(self.mercado)
        self.encher(2)

    def encher(self, quantos):
        for numero in range(quantos):
            criar_lote(criar_produto(self.mercado, nome=f'Produto {numero}'))
            criar_lote(self.produto)
        atualizar_avisos(self.mercado)

    def contar(self, url, metodo='get'):
        with CaptureQueriesContext(connection) as consultas:
            getattr(self.client, metodo)(url)
        return len(consultas)

    def test_telas_fazem_sempre_o_mesmo_numero(self):
        urls = [
            reverse('visao_geral'), reverse('lista_produtos'),
            reverse('detalhe_produto', args=[self.produto.pk]), reverse('pepe_resposta', args=['hoje']),
        ]
        antes = [self.contar(url) for url in urls]
        self.encher(10)
        self.assertEqual([self.contar(url) for url in urls], antes)

    def test_marcar_como_lidas_grava_tudo_de_uma_vez(self):
        url = reverse('marcar_notificacoes_lidas')
        Notificacao.objects.create(mercado=self.mercado, tipo='comunicado', titulo='a', mensagem='a')
        antes = self.contar(url, 'post')
        for _ in range(10):
            Notificacao.objects.create(mercado=self.mercado, tipo='comunicado', titulo='b', mensagem='b')
        self.assertEqual(self.contar(url, 'post'), antes)


class ContaSemMercadoTests(BaseTeste):
    TELAS = ['visao_geral', 'lista_produtos', 'adicionar_produto', 'notificacoes', 'funcionarios', 'minhas_tarefas']

    def test_administrador_vai_para_o_admin(self):
        self.client.force_login(User.objects.create_superuser(username='root', password=SENHA))
        for rota in self.TELAS:
            with self.subTest(rota):
                self.assertRedirects(self.client.get(reverse(rota)), reverse('admin:index'))

    def test_conta_comum_sai_e_volta_para_o_inicio(self):
        self.client.force_login(User.objects.create_user(username='ana', password=SENHA))
        self.assertRedirects(self.client.get(reverse('lista_produtos')), reverse('index'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_nao_cria_produto(self):
        self.client.force_login(User.objects.create_superuser(username='root', password=SENHA))
        self.client.post(reverse('adicionar_produto'), {'nome': 'Leite', 'estoque_minimo': 0, 'dias_alerta': 7})
        self.assertEqual(Produto.objects.count(), 0)

    def test_nao_entra_pelo_login_de_funcionario(self):
        User.objects.create_user(username='ana', email='ana@x.com', password=SENHA)
        formulario = LoginFuncionarioForm({'email': 'ana@x.com', 'senha': SENHA})
        self.assertIn('não tem mercado', formulario.non_field_errors()[0])

    def test_o_banco_recusa_produto_sem_mercado(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Produto.objects.create(nome='Sem dono')


class AvisosDeEstoqueTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.client.force_login(criar_gestor(self.mercado))
        self.produto = criar_produto(self.mercado, 'Leite')

    def tipos(self):
        return sorted(self.mercado.notificacoes.values_list('tipo', flat=True))

    def test_primeiro_acesso_do_dia_cria_os_avisos(self):
        criar_lote(self.produto, validade=dias_a_partir_de_hoje(-1))
        criar_lote(self.produto, validade=dias_a_partir_de_hoje(3))
        criar_lote(self.produto, validade=dias_a_partir_de_hoje(90))
        criar_lote(self.produto, avariado=True)
        criar_produto(self.mercado, 'Arroz', estoque_minimo=5)
        resposta = self.client.get(reverse('visao_geral'))
        self.assertEqual(self.tipos(), ['damaged', 'expired', 'low_stock', 'use_soon'])
        self.assertEqual(resposta.context['notificacoes_novas'], 4)

    def test_nao_repete_e_continua_lido(self):
        criar_lote(self.produto, avariado=True)
        self.client.get(reverse('visao_geral'))
        self.client.post(reverse('marcar_notificacoes_lidas'))
        Mercado.objects.update(avisos_em=dias_a_partir_de_hoje(-1))
        resposta = self.client.get(reverse('visao_geral'))
        self.assertEqual(self.tipos(), ['damaged'])
        self.assertEqual(resposta.context['notificacoes_novas'], 0)

    def test_lote_que_venceu_de_um_dia_para_o_outro_troca_de_aviso(self):
        lote = criar_lote(self.produto, validade=dias_a_partir_de_hoje(1))
        atualizar_avisos(self.mercado)
        self.assertEqual(self.tipos(), ['use_soon'])
        lote.validade = dias_a_partir_de_hoje(-1)
        lote.save()
        atualizar_avisos(self.mercado)
        self.assertEqual(self.tipos(), ['expired'])

    def test_registrar_editar_e_dar_baixa_atualizam_na_hora(self):
        self.client.get(reverse('visao_geral'))
        dados = {'quantidade': 5, 'local': 'Balcão', 'avariado': 'on'}
        self.client.post(reverse('adicionar_lote', args=[self.produto.pk]), dados)
        self.assertEqual(self.tipos(), ['damaged'])

        lote = self.produto.lotes.get()
        self.client.post(reverse('editar_lote', args=[lote.pk]), {**dados, 'local': 'Câmara fria'})
        self.assertIn('Câmara fria', self.mercado.notificacoes.get().mensagem)

        self.client.post(reverse('dar_baixa', args=[lote.pk]), {'quantidade': 5, 'motivo': 'avariado'})
        self.assertEqual(self.tipos(), [])

    def test_nao_apaga_comunicado_nem_aviso_de_outro_mercado(self):
        outro = criar_mercado('Outro')
        criar_lote(criar_produto(outro), avariado=True)
        atualizar_avisos(outro)
        self.client.post(reverse('enviar_comunicado'), {'mensagem': 'Reunião'})
        atualizar_avisos(self.mercado)
        self.assertEqual(self.tipos(), ['comunicado'])
        self.assertEqual(outro.notificacoes.count(), 1)


class LinkParaEquipeTests(BaseTeste):
    """A tela Equipe é só para gestores: o funcionário não pode ver link para ela."""

    def setUp(self):
        mercado = criar_mercado()
        self.gestor = criar_gestor(mercado)
        self.funcionario = criar_funcionario(mercado)
        tarefa = criar_tarefa(mercado, horario=time(0))  # sempre atrasada
        Notificacao.objects.create(
            mercado=mercado, tipo='tarefa', tarefa=tarefa, titulo='Tarefa nova', mensagem='Repor iogurtes',
        )

    def test_so_o_gestor_ve_o_link(self):
        for rota in ('visao_geral', 'notificacoes'):
            with self.subTest(rota=rota):
                self.client.force_login(self.gestor)
                self.assertContains(self.client.get(reverse(rota)), 'Ver tarefas')
                self.client.force_login(self.funcionario)
                resposta = self.client.get(reverse(rota))
                self.assertNotContains(resposta, 'Ver tarefas')
                self.assertNotContains(resposta, f'href="{reverse("funcionarios")}"')


class VisaoGeralPorMercadoTests(BaseTeste):
    """A Visão geral só mostra dados do mercado de quem está logado."""

    def setUp(self):
        self.meu = criar_mercado('Meu mercado')
        self.outro = criar_mercado('Outro mercado')
        self.client.force_login(criar_gestor(self.meu))

    def abrir(self):
        return self.client.get(reverse('visao_geral'))

    def test_conta_os_lotes_do_meu_mercado(self):
        criar_lote(criar_produto(self.meu), avariado=True)
        self.assertEqual(self.abrir().context['criticos'], 1)

    def test_nao_conta_lotes_de_outro_mercado(self):
        criar_lote(criar_produto(self.outro), avariado=True)
        self.assertEqual(self.abrir().context['criticos'], 0)

    def test_nao_conta_produtos_de_outro_mercado(self):
        criar_produto(self.outro, estoque_minimo=5)
        self.assertEqual(self.abrir().context['abaixo_minimo'], 0)

    def test_nao_mostra_tarefas_de_outro_mercado(self):
        criar_tarefa(self.outro, titulo='Tarefa do vizinho')
        self.assertNotContains(self.abrir(), 'Tarefa do vizinho')


class NotificacoesPorMercadoTests(BaseTeste):
    """A página de Notificações e os comunicados ficam dentro do mercado."""

    def setUp(self):
        self.meu = criar_mercado('Meu mercado')
        self.outro = criar_mercado('Outro mercado')
        self.client.force_login(criar_gestor(self.meu))

    def avisar(self, mercado, mensagem):
        return Notificacao.objects.create(
            tipo='comunicado', titulo='Aviso', mensagem=mensagem, mercado=mercado,
        )

    def test_mostra_aviso_do_meu_mercado(self):
        self.avisar(self.meu, 'Aviso da casa')
        self.assertContains(self.client.get(reverse('notificacoes')), 'Aviso da casa')

    def test_nao_mostra_aviso_de_outro_mercado(self):
        self.avisar(self.outro, 'Aviso do vizinho')
        self.assertNotContains(self.client.get(reverse('notificacoes')), 'Aviso do vizinho')

    def test_marcar_como_lidas_nao_mexe_em_outro_mercado(self):
        aviso = self.avisar(self.outro, 'Aviso do vizinho')
        self.client.post(reverse('marcar_notificacoes_lidas'))
        self.assertEqual(aviso.lida_por.count(), 0)

    def test_comunicado_chega_no_sininho_do_mesmo_mercado(self):
        self.client.post(reverse('enviar_comunicado'), {'mensagem': 'Reunião às 10h'})
        self.client.force_login(criar_funcionario(self.meu))
        resposta = self.client.get(reverse('lista_produtos'))
        self.assertEqual(resposta.context['notificacoes_novas'], 1)

    def test_comunicado_nao_chega_em_outro_mercado(self):
        self.client.post(reverse('enviar_comunicado'), {'mensagem': 'Reunião às 10h'})
        self.client.force_login(criar_funcionario(self.outro))
        resposta = self.client.get(reverse('lista_produtos'))
        self.assertEqual(resposta.context['notificacoes_novas'], 0)


class ComunicadoPorTurnoTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.gestor = criar_gestor(self.mercado)
        self.ana = criar_funcionario(self.mercado, email='ana@x.com')
        self.ana.perfil.turno = 'manha'
        self.ana.perfil.save()

    def enviar(self, publico, mensagem='Reunião'):
        self.client.force_login(self.gestor)
        return self.client.post(
            reverse('enviar_comunicado'), {'mensagem': mensagem, 'publico': publico}, follow=True)

    # quantos comunicados a pessoa vê no sininho e na tela
    def recebidos(self, usuario):
        self.client.force_login(usuario)
        contexto = self.client.get(reverse('notificacoes')).context
        self.assertEqual(contexto['notificacoes_novas'], contexto['novas'])
        return contexto['novas']

    def test_funcionario_recebe_o_do_turno_dele_e_o_de_todos(self):
        for publico in ('todos', 'manha', 'tarde', 'noite'):
            self.enviar(publico)
        self.assertEqual(self.recebidos(self.ana), 2)

    def test_gestor_e_quem_esta_sem_turno_recebem_todos(self):
        sem_turno = criar_funcionario(self.mercado, email='caio@x.com')
        for publico in ('todos', 'manha', 'tarde', 'noite'):
            self.enviar(publico)
        self.assertEqual(self.recebidos(self.gestor), 4)
        self.assertEqual(self.recebidos(sem_turno), 4)

    def test_mostra_para_quem_foi(self):
        self.assertContains(self.enviar('manha'), 'Para: turno da manhã.')

    def test_turno_invalido_vai_para_todos_e_vazio_nao_envia(self):
        self.enviar('madrugada')
        self.enviar('todos', mensagem='  ')
        self.assertEqual(Notificacao.objects.get().publico, 'todos')


class SaudacaoTests(BaseTeste):
    def test_saudacao_muda_com_a_hora(self):
        for hora, texto in [(0, 'Bom dia'), (11, 'Bom dia'), (12, 'Boa tarde'), (17, 'Boa tarde'), (18, 'Boa noite')]:
            agora = timezone.localtime().replace(hour=hora)
            with self.subTest(hora), patch('perene.views.mercado.timezone.localtime', return_value=agora):
                self.assertEqual(saudacao(), texto)


class ListaDoPepeTests(BaseTeste):
    """Confere os blocos de perene/pepe/falas.py quando alguém cria uma pergunta nova."""

    def test_ids_nao_se_repetem(self):
        ids = [p['id'] for p in PERGUNTAS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_toda_pergunta_tem_resposta(self):
        for p in PERGUNTAS:
            with self.subTest(p['id']):
                self.assertTrue(p['pergunta'])
                self.assertTrue(p.get('resposta') or callable(p.get('funcao')))

    def test_para_so_tem_papeis_conhecidos(self):
        for p in PERGUNTAS:
            with self.subTest(p['id']):
                self.assertTrue(p['para'])
                self.assertLessEqual(set(p['para']), {'visitante', 'gestor', 'funcionario'})

    def test_icones_existem(self):
        icones = (Path(__file__).parent / 'templates' / 'icons.html').read_text(encoding='utf-8')
        for p in PERGUNTAS:
            with self.subTest(p['id']):
                self.assertIn(f'id="{p["icone"]}"', icones)

    def test_home_mostra_as_perguntas_marcadas(self):
        resposta = self.client.get(reverse('index'))
        for p in PERGUNTAS:
            if p.get('na_home'):
                self.assertContains(resposta, escape(p['resposta']))

    def test_links_levam_a_paginas_que_existem(self):
        for p in PERGUNTAS:
            if 'link' in p:
                with self.subTest(p['id']):
                    self.assertTrue(url_do_link(p['link'][1]))


class ChatDoPepeTests(BaseTeste):
    """Cada papel vê só as suas perguntas."""

    def setUp(self):
        self.mercado = criar_mercado()

    def ids(self, rota):
        return [p['id'] for p in self.client.get(reverse(rota)).context['pepe_perguntas']]

    def test_visitante_ve_como_cadastrar_o_mercado(self):
        self.assertIn('cadastro', self.ids('index'))

    def test_visitante_nao_ve_perguntas_de_quem_trabalha_no_mercado(self):
        ids = self.ids('index')
        self.assertNotIn('equipe', ids)
        self.assertNotIn('lote', ids)

    def test_gestor_ve_como_convidar_a_equipe(self):
        self.client.force_login(criar_gestor(self.mercado))
        ids = self.ids('visao_geral')
        self.assertIn('equipe', ids)
        self.assertNotIn('cadastro', ids)

    def test_funcionario_nao_ve_perguntas_do_gestor(self):
        self.client.force_login(criar_funcionario(self.mercado))
        ids = self.ids('lista_produtos')
        self.assertIn('lote', ids)
        self.assertNotIn('equipe', ids)

    def test_pepe_chama_a_pessoa_pelo_nome(self):
        self.client.force_login(criar_gestor(self.mercado, nome='Sônia'))
        self.assertContains(self.client.get(reverse('visao_geral')), 'Oi, Sônia!')


class DicaEmCadaTelaTests(BaseTeste):
    """O Pepe fala da tela aberta e mostra primeiro as perguntas dela."""

    def setUp(self):
        self.mercado = criar_mercado()
        self.produto = criar_produto(self.mercado)
        self.gestor = criar_gestor(self.mercado)
        self.funcionario = criar_funcionario(self.mercado)

    def abrir(self, usuario, rota):
        self.client.force_login(usuario)
        args = [self.produto.id] if rota in ('detalhe_produto', 'adicionar_lote') else []
        return self.client.get(reverse(rota, args=args))

    def ids(self, usuario, rota):
        return [p['id'] for p in self.abrir(usuario, rota).context['pepe_perguntas']]

    def test_dicas_citam_telas_e_perguntas_que_existem(self):
        existentes = {p['id'] for p in PERGUNTAS}
        for rota, dica in DICAS.items():
            with self.subTest(rota):
                self.assertLessEqual(set(dica['perguntas']), existentes)
                pessoa = self.funcionario if rota == 'minhas_tarefas' else self.gestor
                resposta = self.abrir(pessoa, rota)
                self.assertEqual(resposta.context['pepe_convite'], dica['fala'])  # balão
                self.assertIn(dica['fala'], resposta.context['pepe_abertura'])    # chat

    def test_pergunta_so_na_tela_esta_em_alguma_dica(self):
        citadas = {i for dica in DICAS.values() for i in dica['perguntas']}
        for p in PERGUNTAS:
            if p.get('so_na_tela'):
                self.assertIn(p['id'], citadas)

    def test_perguntas_da_tela_vem_primeiro(self):
        casos = [
            (self.gestor, 'visao_geral', ['hoje', 'repor']),
            (self.gestor, 'lista_produtos', ['vence', 'repor', 'atencao']),
            (self.gestor, 'detalhe_produto', ['atencao', 'avariado', 'lote']),
            (self.gestor, 'adicionar_lote', ['avariado', 'atencao']),
            (self.gestor, 'funcionarios', ['equipe', 'nova-tarefa']),
            (self.gestor, 'notificacoes', ['comunicado', 'hoje']),
            (self.funcionario, 'visao_geral', ['tarefas', 'vence']),
            (self.funcionario, 'lista_produtos', ['vence', 'atencao', 'lote']),
            (self.funcionario, 'detalhe_produto', ['atencao', 'avariado', 'lote']),
            (self.funcionario, 'adicionar_lote', ['avariado', 'atencao']),
            (self.funcionario, 'notificacoes', ['tarefas', 'vence']),
        ]
        for usuario, rota, primeiras in casos:
            with self.subTest(papel=usuario.perfil.papel, rota=rota):
                ids = self.ids(usuario, rota)
                self.assertEqual(ids[:len(primeiras)], primeiras)
                self.assertEqual(len(ids), len(set(ids)))
                self.assertIn('outra', ids)

    def test_pergunta_so_na_tela_nao_aparece_nas_outras(self):
        ids = self.ids(self.gestor, 'visao_geral')
        for pergunta in ('avariado', 'nova-tarefa', 'comunicado'):
            self.assertNotIn(pergunta, ids)


class FraseDigitadaTests(BaseTeste):
    """O Pepe entende o que a pessoa escreve, dentro do mercado e do papel dela."""

    def setUp(self):
        self.meu = criar_mercado('Meu mercado')
        self.gestor = criar_gestor(self.meu)
        self.funcionario = criar_funcionario(self.meu)

    def escrever(self, frase, usuario=None):
        self.client.force_login(usuario or self.gestor)
        return self.client.post(reverse('pepe_digitado'), {'frase': frase}).json()

    def resposta(self, frase, usuario=None):
        return self.escrever(frase, usuario)['resposta']

    def titulos(self, frase):
        return [i['titulo'] for i in self.escrever(frase)['itens']]

    def test_visitante_nao_tem_campo_nem_resposta(self):
        self.assertNotContains(self.client.get(reverse('index')), 'data-pepe-campo')
        self.assertEqual(self.client.post(reverse('pepe_digitado'), {'frase': 'leite'}).status_code, 302)

    def test_quem_esta_logado_tem_o_campo(self):
        self.client.force_login(self.funcionario)
        self.assertContains(self.client.get(reverse('lista_produtos')), 'data-pepe-campo')

    def test_um_produto(self):
        criar_lote(criar_produto(self.meu, 'Leite integral'), quantidade=12)
        for frase in ('tem leite no estoque?', 'LEITE', 'quantos leites ainda temos', 'qual a validade do leite?'):
            with self.subTest(frase):
                self.assertEqual(self.resposta(frase), 'Tem 12 un. de Leite integral para vender.')

    def test_lote_vencido_ou_avariado_nao_conta_para_vender(self):
        leite = criar_produto(self.meu, 'Leite integral')
        criar_lote(leite, quantidade=2, validade=dias_a_partir_de_hoje(-1))
        criar_lote(leite, quantidade=1, avariado=True)
        self.assertEqual(
            self.resposta('tem leite?'),
            'Não tem Leite integral para vender. As 3 un. que restam estão vencidas ou avariadas.')
        criar_lote(leite, quantidade=12)
        self.assertEqual(
            self.resposta('tem leite?'),
            'Tem 12 un. de Leite integral para vender. Outras 3 estão vencidas ou avariadas: não venda nem doe.')

    def test_produto_sem_lote(self):
        criar_produto(self.meu, 'Leite integral')
        self.assertEqual(self.resposta('leite'), 'Leite integral está cadastrado, mas não tem nenhum lote.')

    def test_varios_produtos(self):
        for nome in ('Leite integral', 'Leite em pó', 'Pão'):
            criar_produto(self.meu, nome)
        self.assertEqual(self.resposta('leite'), 'Achei 2 produtos com esse nome.')
        self.assertEqual(self.titulos('leite'), ['Leite em pó', 'Leite integral'])
        self.assertEqual(self.titulos('tem leite em po'), ['Leite em pó'])
        self.assertEqual(self.titulos('pao'), ['Pão'])

    def test_lista_no_maximo_5_produtos(self):
        for n in range(7):
            criar_produto(self.meu, f'Leite {n}')
        dados = self.escrever('leite')
        self.assertEqual(dados['resposta'], 'Achei 7 produtos com esse nome. Estes são os 5 primeiros.')
        self.assertEqual(len(dados['itens']), 5)

    def test_nao_confunde_produtos_parecidos(self):
        criar_produto(self.meu, 'Salsicha')
        criar_produto(self.meu, 'Leite de coco')
        self.assertEqual(self.titulos('tem sal?'), [])
        self.assertEqual(self.titulos('tem óleo de coco?'), [])

    def test_nao_mostra_produto_de_outro_mercado(self):
        criar_lote(criar_produto(criar_mercado('Outro'), 'Leite'))
        self.assertEqual(self.resposta('leite'), NAO_ENTENDI)

    def test_entende_duvidas(self):
        dados = self.escrever('como chamo um funcionário?')
        self.assertIn('copie o código do mercado', dados['resposta'])
        self.assertEqual(dados['link_url'], reverse('funcionarios'))
        self.assertIn('7 dias', self.resposta('o que tá vencendo?'))

    def test_escrever_a_propria_pergunta_da_a_resposta_dela(self):
        for usuario in (self.gestor, self.funcionario):
            papel = usuario.perfil.papel
            for p in perguntas_para(papel):
                with self.subTest(papel=papel, pergunta=p['id']):
                    self.assertEqual(achar_pergunta(papel, palavras_de(p['pergunta']))['id'], p['id'])

    def test_funcionario_nao_recebe_resposta_do_gestor(self):
        self.assertEqual(self.resposta('como chamo um funcionário?', self.funcionario), NAO_ENTENDI)

    def test_nao_entendeu_mostra_os_contatos(self):
        for frase in ('qual a previsão do tempo?', '', '???', 'x' * 500):
            with self.subTest(frase[:10]):
                dados = self.escrever(frase)
                self.assertEqual(dados['resposta'], NAO_ENTENDI)
                self.assertTrue(dados['link_url'])


class PaginaNaoEncontradaTests(BaseTeste):
    """O Pepe aparece no 404 e leva cada pessoa para o seu começo."""

    def conferir(self, rota, endereco='/nao-existe/'):
        resposta = self.client.get(endereco)
        self.assertContains(resposta, TITULO_404, status_code=404)
        self.assertContains(resposta, f'href="{reverse(rota)}" class="botao"', status_code=404)

    def test_visitante_volta_para_o_inicio(self):
        self.conferir('index')

    def test_gestor_volta_para_a_visao_geral(self):
        self.client.force_login(criar_gestor(criar_mercado()))
        self.conferir('visao_geral')

    def test_funcionario_volta_para_o_estoque(self):
        self.client.force_login(criar_funcionario(criar_mercado()))
        self.conferir('lista_produtos')

    def test_produto_de_outro_mercado_mostra_o_pepe(self):
        produto = criar_produto(criar_mercado('Outro'))
        self.client.force_login(criar_gestor(criar_mercado('Meu')))
        self.conferir('visao_geral', reverse('detalhe_produto', args=[produto.id]))


class RespostasComDadosDoPepeTests(BaseTeste):
    """As respostas com dados respeitam o login, o papel e o mercado."""

    def setUp(self):
        self.meu = criar_mercado('Meu mercado')
        self.outro = criar_mercado('Outro mercado')
        self.gestor = criar_gestor(self.meu)
        self.funcionario = criar_funcionario(self.meu)

    def perguntar(self, pergunta_id, usuario=None):
        if usuario:
            self.client.force_login(usuario)
        return self.client.get(reverse('pepe_resposta', args=[pergunta_id]))

    def titulos(self, pergunta_id, usuario):
        return [i['titulo'] for i in self.perguntar(pergunta_id, usuario).json()['itens']]

    def test_visitante_nao_recebe_dados(self):
        self.assertEqual(self.perguntar('hoje').status_code, 302)

    def test_funcionario_nao_recebe_resposta_do_gestor(self):
        self.assertEqual(self.perguntar('hoje', self.funcionario).status_code, 404)

    def test_pergunta_sem_dados_da_404(self):
        self.assertEqual(self.perguntar('esg', self.gestor).status_code, 404)

    def test_hoje_mostra_o_mesmo_que_a_visao_geral(self):
        criar_lote(criar_produto(self.meu, estoque_minimo=50), avariado=True)
        titulos = self.titulos('hoje', self.gestor)
        prioridades = self.client.get(reverse('visao_geral')).context['prioridades']
        self.assertTrue(titulos)
        self.assertEqual(titulos, [p['titulo'] for p in prioridades])

    def test_sem_nada_pendente_o_pepe_avisa(self):
        for pergunta, usuario, fala in [
            ('hoje', self.gestor, 'Tudo em dia por aqui!'),
            ('repor', self.gestor, 'Nenhum produto está abaixo'),
            ('vence', self.funcionario, 'Nenhum lote vence'),
            ('tarefas', self.funcionario, 'Você não tem nenhuma tarefa pendente'),
        ]:
            with self.subTest(pergunta):
                dados = self.perguntar(pergunta, usuario).json()
                self.assertIn(fala, dados['resposta'])
                self.assertEqual(dados['itens'], [])

    def test_hoje_nao_mostra_outro_mercado(self):
        criar_lote(criar_produto(self.outro), avariado=True)
        self.assertEqual(self.titulos('hoje', self.gestor), [])

    def test_tarefas_mostra_so_as_minhas_pendentes(self):
        colega = criar_funcionario(self.meu, email='colega@x.com')
        criar_tarefa(self.meu, 'Minha tarefa', self.funcionario.perfil)
        criar_tarefa(self.meu, 'Já fiz', self.funcionario.perfil, concluida=True)
        criar_tarefa(self.meu, 'Do colega', colega.perfil)
        self.assertEqual(self.titulos('tarefas', self.funcionario), ['Minha tarefa'])

    def test_vence_mostra_so_os_proximos_7_dias(self):
        for nome, dias in [('Vencido', -1), ('Hoje', 0), ('Em 7 dias', 7), ('Em 8 dias', 8)]:
            criar_lote(criar_produto(self.meu, nome), validade=dias_a_partir_de_hoje(dias))
        self.assertEqual(self.titulos('vence', self.funcionario), ['Hoje', 'Em 7 dias'])

    def test_vence_nao_mostra_outro_mercado(self):
        criar_lote(criar_produto(self.outro), validade=dias_a_partir_de_hoje(1))
        self.assertEqual(self.titulos('vence', self.gestor), [])

    def test_repor_mostra_so_os_abaixo_do_minimo_do_meu_mercado(self):
        criar_produto(self.meu, 'Arroz', estoque_minimo=5)
        criar_produto(self.meu, 'Feijão')
        criar_produto(self.outro, 'Do vizinho', estoque_minimo=5)
        self.assertEqual(self.titulos('repor', self.gestor), ['Arroz'])
