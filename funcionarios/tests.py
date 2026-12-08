"""Testes do app funcionarios (tela de equipe, só para gestores).

  - Unidade: modelos Funcionario e Tarefa.
  - Integração: a view equipe, com banco de dados e permissões.
Os testes de sistema (Selenium) ficam em tests_selenium.py.
"""
from datetime import time, timedelta

from django.urls import reverse
from django.utils import timezone

from perene.fabricas import (
    BaseTeste, criar_funcionario, criar_gestor, criar_membro, criar_mercado, criar_tarefa,
    dias_a_partir_de_hoje,
)

from perene.models import Perfil
from .models import Tarefa



# UNIDADE: modelos


class FuncionarioModelTests(BaseTeste):
    def test_str_e_o_nome(self):
        self.assertEqual(criar_membro(nome='Ana Souza').nome, 'Ana Souza')

    def test_apagar_o_mercado_apaga_a_equipe(self):
        mercado = criar_mercado()
        criar_membro(mercado)
        mercado.delete()
        self.assertEqual(Perfil.objects.count(), 0)


class TarefaModelTests(BaseTeste):
    def test_str_e_o_titulo(self):
        self.assertEqual(str(criar_tarefa(None, titulo='Limpar balcão')), 'Limpar balcão')

    def test_tarefa_comeca_nao_concluida(self):
        self.assertFalse(criar_tarefa(None).concluida)

    def test_tarefa_pode_ficar_sem_responsavel(self):
        self.assertIsNone(criar_tarefa(None).responsavel)

    def test_apagar_o_responsavel_mantem_a_tarefa_sem_dono(self):
        membro = criar_membro(None)
        tarefa = criar_tarefa(None, responsavel=membro)
        membro.delete()
        tarefa.refresh_from_db()
        self.assertIsNone(tarefa.responsavel)

    def test_horario_e_opcional(self):
        self.assertIsNone(criar_tarefa(None).horario)

    def test_tarefa_guarda_o_horario(self):
        tarefa = criar_tarefa(None, horario=time(14, 30))
        tarefa.refresh_from_db()
        self.assertEqual(tarefa.horario, time(14, 30))

    def test_funcionario_enxerga_suas_tarefas_pelo_related_name(self):
        membro = criar_membro(None)
        tarefa = criar_tarefa(None, responsavel=membro)
        self.assertEqual(list(membro.tarefas.all()), [tarefa])


# ---------------------------------------------------------------------------
# INTEGRAÇÃO: view equipe
# ---------------------------------------------------------------------------

class EquipeViewTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.client.force_login(criar_gestor(self.mercado))
        self.url = reverse('funcionarios')

    def test_pagina_abre_com_o_template_da_equipe(self):
        self.assertTemplateUsed(self.client.get(self.url), 'funcionarios/equipe.html')

    def test_equipe_vazia_mostra_zeros(self):
        contexto = self.client.get(self.url).context
        self.assertEqual(
            (contexto['total_funcionarios'], contexto['total_tarefas'], contexto['pct_conclusao']),
            (0, 0, 0),
        )

    def test_conta_os_funcionarios_do_mercado(self):
        criar_membro(self.mercado, nome='Ana')
        criar_membro(self.mercado, nome='Bia')
        self.assertEqual(self.client.get(self.url).context['total_funcionarios'], 2)

    def test_porcentagem_de_conclusao_com_uma_de_quatro(self):
        criar_tarefa(self.mercado, concluida=True)
        criar_tarefa(self.mercado)
        criar_tarefa(self.mercado)
        criar_tarefa(self.mercado)
        self.assertEqual(self.client.get(self.url).context['pct_conclusao'], 25)

    def test_porcentagem_de_conclusao_arredonda(self):
        criar_tarefa(self.mercado, concluida=True)
        criar_tarefa(self.mercado)
        criar_tarefa(self.mercado)
        self.assertEqual(self.client.get(self.url).context['pct_conclusao'], 33)

    def test_todas_concluidas_da_cem_por_cento(self):
        criar_tarefa(self.mercado, concluida=True)
        criar_tarefa(self.mercado, concluida=True)
        self.assertEqual(self.client.get(self.url).context['pct_conclusao'], 100)

    def test_conta_tarefas_concluidas_e_totais(self):
        criar_tarefa(self.mercado, concluida=True)
        criar_tarefa(self.mercado)
        contexto = self.client.get(self.url).context
        self.assertEqual((contexto['tarefas_concluidas'], contexto['total_tarefas']), (1, 2))

    def test_cada_funcionario_traz_o_total_de_tarefas_e_as_concluidas(self):
        ana = criar_membro(self.mercado, nome='Ana')
        criar_tarefa(self.mercado, responsavel=ana, concluida=True)
        criar_tarefa(self.mercado, responsavel=ana)
        da_ana = self.client.get(self.url).context['funcionarios'].get(pk=ana.pk)
        self.assertEqual((da_ana.total_tarefas, da_ana.tarefas_concluidas), (2, 1))

    def test_pagina_mostra_o_nome_do_funcionario(self):
        criar_membro(self.mercado, nome='Ana Souza')
        self.assertContains(self.client.get(self.url), 'Ana Souza')

    def test_pagina_mostra_o_titulo_da_tarefa(self):
        criar_tarefa(self.mercado, titulo='Conferir validade dos frios')
        self.assertContains(self.client.get(self.url), 'Conferir validade dos frios')

    def test_pagina_mostra_o_codigo_de_convite_do_mercado(self):
        self.assertContains(self.client.get(self.url), self.mercado.codigo_convite)

    def test_nao_mostra_equipe_de_outro_mercado(self):
        criar_membro(criar_mercado('Outro'), nome='Intrusa')
        self.assertNotContains(self.client.get(self.url), 'Intrusa')

    def test_nao_conta_tarefas_de_outro_mercado(self):
        criar_tarefa(criar_mercado('Outro'))
        self.assertEqual(self.client.get(self.url).context['total_tarefas'], 0)

    def test_nao_mostra_o_codigo_de_convite_de_outro_mercado(self):
        outro = criar_mercado('Outro')
        self.assertNotContains(self.client.get(self.url), outro.codigo_convite)


class EquipePermissaoTests(BaseTeste):
    def test_funcionario_comum_e_barrado(self):
        self.client.force_login(criar_funcionario(criar_mercado()))
        self.assertRedirects(self.client.get(reverse('funcionarios')), reverse('lista_produtos'))

    def test_visitante_e_mandado_para_a_pagina_inicial(self):
        resposta = self.client.get(reverse('funcionarios'))
        self.assertRedirects(
            resposta, f"{reverse('index')}?next={reverse('funcionarios')}",
            fetch_redirect_response=False,
        )


class MinhasTarefasTests(BaseTeste):
    """Tela do funcionário: ver e concluir as próprias tarefas."""

    def setUp(self):
        self.mercado = criar_mercado()
        self.gestor = criar_gestor(self.mercado)
        self.ana = criar_membro(self.mercado, 'Ana Souza')
        self.caio = criar_membro(self.mercado, 'Caio Lima')
        self.client.force_login(self.ana.usuario)
        self.url = reverse('minhas_tarefas')

    def marcar(self, tarefa, valor='1'):
        resposta = self.client.post(reverse('concluir_tarefa', args=[tarefa.pk]), {'concluida': valor})
        tarefa.refresh_from_db()
        return resposta

    def test_mostra_as_minhas_e_as_sem_responsavel_do_meu_mercado(self):
        criar_tarefa(self.mercado, 'Minha', self.ana)
        criar_tarefa(self.mercado, 'Já fiz', self.ana, concluida=True)
        criar_tarefa(self.mercado, 'Livre')
        criar_tarefa(self.mercado, 'Do Caio', self.caio)
        criar_tarefa(criar_mercado('Outro'), 'Do vizinho')
        resposta = self.client.get(self.url)
        for titulo in ('Minha', 'Já fiz', 'Livre'):
            self.assertContains(resposta, f'titulo">{titulo}<')
        self.assertNotContains(resposta, 'Do Caio')
        self.assertNotContains(resposta, 'Do vizinho')
        self.assertContains(resposta, '1 de 2')

    def test_sem_tarefas_a_tela_abre(self):
        self.assertContains(self.client.get(self.url), 'Nenhuma tarefa para você')

    def test_conclui_e_desfaz(self):
        tarefa = criar_tarefa(self.mercado, responsavel=self.ana)
        self.assertRedirects(self.marcar(tarefa), self.url)
        self.assertTrue(tarefa.concluida)
        self.marcar(tarefa, '0')
        self.assertFalse(tarefa.concluida)

    def test_concluir_tarefa_livre_registra_quem_fez(self):
        tarefa = criar_tarefa(self.mercado)
        self.marcar(tarefa)
        self.assertEqual((tarefa.concluida, tarefa.responsavel), (True, self.ana))

    def test_nao_mexe_na_tarefa_de_outra_pessoa_nem_de_outro_mercado(self):
        for tarefa in (criar_tarefa(self.mercado, responsavel=self.caio), criar_tarefa(criar_mercado('Outro'))):
            with self.subTest(tarefa=tarefa.pk):
                self.assertEqual(self.marcar(tarefa).status_code, 404)
                self.assertFalse(tarefa.concluida)

    def test_abrir_o_endereco_nao_conclui(self):
        tarefa = criar_tarefa(self.mercado, responsavel=self.ana)
        self.assertEqual(self.client.get(reverse('concluir_tarefa', args=[tarefa.pk])).status_code, 405)

    def test_tarefa_fora_do_horario_fica_atrasada_ate_ser_feita(self):
        tarefa = criar_tarefa(self.mercado, responsavel=self.ana, horario=time(0))
        self.assertTrue(tarefa.atrasada)
        self.assertContains(self.client.get(self.url), 'tarefa--atrasada')
        tarefa.concluida = True
        self.assertFalse(tarefa.atrasada)

    def test_links_aparecem_para_o_funcionario_e_nao_para_o_gestor(self):
        self.assertContains(self.client.get(reverse('lista_produtos')), self.url)
        self.assertContains(self.client.get(reverse('visao_geral')), 'Ver minhas tarefas')
        self.client.force_login(self.gestor)
        self.assertNotContains(self.client.get(reverse('visao_geral')), self.url)
        self.assertRedirects(self.client.get(self.url), reverse('funcionarios'))

    def test_visitante_nao_entra(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)


class MudarTurnoTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.ana = criar_membro(self.mercado)
        self.client.force_login(criar_gestor(self.mercado))

    def mudar(self, perfil, turno):
        resposta = self.client.post(reverse('mudar_turno', args=[perfil.pk]), {'turno': turno})
        perfil.refresh_from_db()
        return resposta

    def test_gestor_escolhe_e_tira_o_turno(self):
        self.assertRedirects(self.mudar(self.ana, 'tarde'), reverse('funcionarios'))
        self.assertEqual(self.ana.turno, 'tarde')
        self.mudar(self.ana, '')
        self.assertEqual(self.ana.turno, '')

    def test_turno_invalido_e_ignorado(self):
        self.mudar(self.ana, 'madrugada')
        self.assertEqual(self.ana.turno, '')

    def test_nao_muda_pessoa_de_outro_mercado(self):
        alheio = criar_membro(criar_mercado('Outro'), nome='Bia')
        self.assertEqual(self.mudar(alheio, 'tarde').status_code, 404)

    def test_funcionario_nao_muda_o_turno(self):
        self.client.force_login(self.ana.usuario)
        self.mudar(self.ana, 'tarde')
        self.assertEqual(self.ana.turno, '')


class TarefaDoDiaTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.gestor = criar_gestor(self.mercado)
        self.ana = criar_membro(self.mercado)
        self.ontem, self.hoje, self.amanha = (dias_a_partir_de_hoje(d) for d in (-1, 0, 1))

    def nova(self, titulo, data, **campos):
        return criar_tarefa(self.mercado, titulo, self.ana, data=data, **campos)

    def abrir(self, rota, usuario):
        self.client.force_login(usuario)
        return self.client.get(reverse(rota))

    # uma de cada: só a feita em outro dia e a de amanhã ficam fora de hoje
    def criar_todas(self):
        self.nova('Esquecida', self.ontem)
        self.nova('De hoje', self.hoje)
        self.nova('Feita hoje', self.ontem, concluida=True)
        self.nova('Feita ontem', self.ontem, concluida=True, concluida_em=timezone.now() - timedelta(days=1))
        self.nova('De amanhã', self.amanha)

    def test_de_hoje_e_proximos_dias(self):
        self.criar_todas()
        self.assertCountEqual(
            Tarefa.objects.de_hoje().values_list('titulo', flat=True), ['Esquecida', 'De hoje', 'Feita hoje'])
        self.assertEqual(Tarefa.objects.proximos_dias().get().titulo, 'De amanhã')

    def test_todas_as_telas_contam_so_as_de_hoje(self):
        self.criar_todas()
        equipe = self.abrir('funcionarios', self.gestor).context
        ana = equipe['funcionarios'].get()
        geral = self.abrir('visao_geral', self.gestor).context
        minhas = self.abrir('minhas_tarefas', self.ana.usuario).context
        self.assertEqual((equipe['tarefas_concluidas'], equipe['total_tarefas']), (1, 3))
        self.assertEqual((ana.tarefas_concluidas, ana.total_tarefas, len(ana.tarefas.all())), (1, 3, 3))
        self.assertEqual((geral['tarefas_feitas'], geral['tarefas_total']), (1, 3))
        self.assertEqual((len(minhas['feitas']), minhas['total']), (1, 3))

    def test_tarefa_de_amanha_aparece_so_para_o_gestor(self):
        self.nova('De amanhã', self.amanha)
        self.assertContains(self.abrir('funcionarios', self.gestor), 'De amanhã')
        self.assertNotContains(self.abrir('minhas_tarefas', self.ana.usuario), 'De amanhã')

    def test_atrasada_olha_o_dia_e_o_horario(self):
        self.assertTrue(self.nova('a', self.ontem).atrasada)
        self.assertTrue(self.nova('b', self.hoje, horario=time(0)).atrasada)
        self.assertFalse(self.nova('c', self.hoje).atrasada)
        self.assertFalse(self.nova('d', self.amanha, horario=time(0)).atrasada)
        self.assertFalse(self.nova('e', self.ontem, concluida=True).atrasada)

    def test_prazo_mostra_o_dia_so_quando_nao_e_hoje(self):
        self.assertEqual(self.nova('a', self.hoje).prazo, 'sem horário')
        self.assertEqual(self.nova('b', self.hoje, horario=time(14)).prazo, 'até 14:00')
        self.assertEqual(self.nova('c', self.ontem, horario=time(14)).prazo, f'{self.ontem:%d/%m} até 14:00')

    def test_concluir_guarda_quando_e_reabrir_limpa(self):
        tarefa = self.nova('a', self.ontem)
        self.client.force_login(self.ana.usuario)
        for valor, guardou in (('1', True), ('0', False)):
            self.client.post(reverse('concluir_tarefa', args=[tarefa.pk]), {'concluida': valor})
            tarefa.refresh_from_db()
            self.assertEqual(tarefa.concluida_em is not None, guardou)


class NovaTarefaTests(BaseTeste):
    def setUp(self):
        self.mercado = criar_mercado()
        self.client.force_login(criar_gestor(self.mercado))

    def enviar(self, **campos):
        dados = {'titulo': 'Repor arroz', 'data': dias_a_partir_de_hoje(1), **campos}
        return self.client.post(reverse('nova_tarefa'), dados)

    def test_cria_a_tarefa_no_dia_escolhido(self):
        self.assertRedirects(self.enviar(), reverse('funcionarios'))
        tarefa = Tarefa.objects.get()
        self.assertEqual((tarefa.mercado, tarefa.data), (self.mercado, dias_a_partir_de_hoje(1)))

    def test_formulario_abre_com_o_dia_de_hoje(self):
        self.assertContains(
            self.client.get(reverse('nova_tarefa')), f'value="{dias_a_partir_de_hoje(0):%Y-%m-%d}"')

    def test_recusa_dia_que_ja_passou(self):
        self.assertContains(self.enviar(data=dias_a_partir_de_hoje(-1)), 'Escolha hoje ou um dia depois.')
        self.assertFalse(Tarefa.objects.exists())

    def test_recusa_responsavel_de_outro_mercado(self):
        self.enviar(responsavel=criar_membro(criar_mercado('Outro')).pk)
        self.assertFalse(Tarefa.objects.exists())
