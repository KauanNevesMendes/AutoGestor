"""Testes automatizados do AutoGestor (mapeados para o plano de testes CT01-CT18).

Execução: python manage.py test --settings=config.test_settings
(usa SQLite em memória e chaves temporárias; a lógica de negócio é a mesma do MySQL)
"""
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import connection
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Cliente, OrdemServico, Veiculo
from .seguranca import criptografar, descriptografar

SENHA = "Senha123!"


class BaseTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("funcionario", password=SENHA)
        self.ana = Cliente.objects.create(
            nome="Ana Silva", email="ana@example.com", telefone="11999990001",
            documento_criptografado=criptografar("12345678900"),
        )
        self.bruno = Cliente.objects.create(
            nome="Bruno Lima", email="bruno@example.com", telefone="11999990002",
            documento_criptografado=criptografar("98765432100"),
        )
        self.uno = Veiculo.objects.create(
            cliente=self.ana, placa="ABC1D23", modelo="Uno", ano=2020,
            categoria="PASSEIO", situacao="ATIVO",
        )
        self.gol = Veiculo.objects.create(
            cliente=self.bruno, placa="XYZ9K88", modelo="Gol", ano=2015,
            categoria="PASSEIO", situacao="ATIVO",
        )

    def login(self):
        self.assertTrue(self.client.login(username="funcionario", password=SENHA))

    def dados_ordem(self, **extra):
        agora = timezone.localtime()
        dados = {
            "cliente": self.ana.pk, "veiculo": self.uno.pk,
            "data_abertura": agora.strftime("%Y-%m-%dT%H:%M"),
            "previsao_entrega": (agora + timedelta(days=5)).strftime("%Y-%m-%d"),
            "descricao": "Revisão geral", "situacao": "ABERTA", "observacoes": "",
        }
        dados.update(extra)
        return dados


class AutenticacaoTests(BaseTest):
    def test_ct01_login_valido_acessa_painel(self):
        resposta = self.client.post(reverse("login"), {"username": "funcionario", "password": SENHA})
        self.assertRedirects(resposta, reverse("home"))
        painel = self.client.get(reverse("home"))
        self.assertContains(painel, "funcionario")
        self.assertContains(painel, "Sair")

    def test_ct02_senha_incorreta_mostra_erro(self):
        resposta = self.client.post(reverse("login"), {"username": "funcionario", "password": "errada"})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Usuário ou senha inválidos.")

    def test_ct03_acesso_sem_login_redireciona(self):
        for nome in ["home", "clientes", "veiculos", "ordens", "ordem_nova", "cliente_novo", "veiculo_novo"]:
            resposta = self.client.get(reverse(nome))
            self.assertEqual(resposta.status_code, 302, nome)
            self.assertTrue(resposta["Location"].startswith(reverse("login")), nome)

    def test_ct16_sair_encerra_sessao(self):
        self.login()
        self.assertEqual(self.client.get(reverse("ordens")).status_code, 200)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("ordens")).status_code, 302)

    def test_ct17_sessao_expira_por_inatividade(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 1200)  # 20 minutos
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)  # prazo renovado a cada requisição
        self.login()
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
        # simula 21 minutos sem atividade: a sessão no banco passa a estar vencida
        Session.objects.update(expire_date=timezone.now() - timedelta(minutes=1))
        resposta = self.client.get(reverse("home"))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta["Location"].startswith(reverse("login")))

    def test_sessao_renova_prazo_a_cada_requisicao(self):
        self.login()
        Session.objects.update(expire_date=timezone.now() + timedelta(minutes=1))
        self.client.get(reverse("home"))
        nova = Session.objects.get().expire_date
        self.assertGreater(nova - timezone.now(), timedelta(minutes=19))


class ClienteTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.login()

    def test_ct04_cadastro_valido_persiste(self):
        resposta = self.client.post(reverse("cliente_novo"), {
            "nome": "Carla Dias", "email": "carla@example.com",
            "telefone": "11988887777", "documento": "55566677788",
        })
        self.assertRedirects(resposta, reverse("clientes"))
        carla = Cliente.objects.get(email="carla@example.com")
        self.assertEqual(carla.nome, "Carla Dias")

    def test_cadastro_exige_documento(self):
        resposta = self.client.post(reverse("cliente_novo"), {
            "nome": "Sem Doc", "email": "semdoc@example.com", "telefone": "1", "documento": "",
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Cliente.objects.filter(email="semdoc@example.com").exists())

    def test_ct05_pesquisa_por_trecho_do_nome(self):
        resposta = self.client.get(reverse("clientes"), {"busca": "ilv"})
        self.assertContains(resposta, "Ana Silva")
        self.assertNotContains(resposta, "Bruno Lima")
        completo = self.client.get(reverse("clientes"), {"busca": "Bruno Lima"})
        self.assertContains(completo, "Bruno Lima")
        self.assertNotContains(completo, "Ana Silva")

    def test_ct06_edicao_de_telefone_persiste_e_preserva_documento(self):
        antes = Cliente.objects.get(pk=self.ana.pk).documento_criptografado
        resposta = self.client.post(reverse("cliente_editar", args=[self.ana.pk]), {
            "nome": "Ana Silva", "email": "ana@example.com", "telefone": "11911112222", "documento": "",
        })
        self.assertRedirects(resposta, reverse("clientes"))
        ana = Cliente.objects.get(pk=self.ana.pk)
        self.assertEqual(ana.telefone, "11911112222")
        self.assertEqual(ana.documento_criptografado, antes)  # documento não foi apagado
        self.assertEqual(descriptografar(ana.documento_criptografado), "12345678900")

    def test_edicao_do_documento_substitui_valor_criptografado(self):
        self.client.post(reverse("cliente_editar", args=[self.ana.pk]), {
            "nome": "Ana Silva", "email": "ana@example.com", "telefone": "11999990001", "documento": "00011122233",
        })
        ana = Cliente.objects.get(pk=self.ana.pk)
        self.assertEqual(descriptografar(ana.documento_criptografado), "00011122233")

    def test_ct07_documento_nao_legivel_no_banco_nem_nas_telas(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT documento_criptografado FROM sistema_cliente WHERE id = %s", [self.ana.pk])
            bruto = cursor.fetchone()[0]
        self.assertNotIn("12345678900", bruto)
        self.assertEqual(descriptografar(bruto), "12345678900")  # criptografia reversível
        self.assertNotContains(self.client.get(reverse("clientes")), "12345678900")
        self.assertNotContains(self.client.get(reverse("cliente_editar", args=[self.ana.pk])), "12345678900")


class VeiculoTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.login()

    def novo_veiculo(self, **extra):
        dados = {"cliente": self.ana.pk, "placa": "QWE1R23", "modelo": "Corsa", "ano": 2012,
                 "categoria": "PASSEIO", "situacao": "ATIVO"}
        dados.update(extra)
        return dados

    def test_ct08_placa_repetida_rejeitada(self):
        resposta = self.client.post(reverse("veiculo_novo"), self.novo_veiculo(placa="abc1d23"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(Veiculo.objects.filter(placa="ABC1D23").count(), 1)
        self.assertContains(resposta, "já existe")

    def test_ct09_veiculo_vinculado_ao_cliente(self):
        resposta = self.client.post(reverse("veiculo_novo"), self.novo_veiculo())
        self.assertRedirects(resposta, reverse("veiculos"))
        veiculo = Veiculo.objects.get(placa="QWE1R23")
        self.assertEqual(veiculo.cliente, self.ana)
        self.assertContains(self.client.get(reverse("veiculos")), "Ana Silva")

    def test_validacao_de_ano_e_campos_obrigatorios(self):
        for ruim in [self.novo_veiculo(ano=1700), self.novo_veiculo(placa=""), self.novo_veiculo(modelo=""),
                     self.novo_veiculo(situacao="OUTRA"), self.novo_veiculo(cliente=9999)]:
            resposta = self.client.post(reverse("veiculo_novo"), ruim)
            self.assertEqual(resposta.status_code, 200)
        self.assertEqual(Veiculo.objects.count(), 2)


class OrdemTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.login()

    def test_ct10_ordem_compativel_permitida(self):
        resposta = self.client.post(reverse("ordem_nova"), self.dados_ordem())
        self.assertRedirects(resposta, reverse("ordens"))
        self.assertEqual(OrdemServico.objects.count(), 1)

    def test_ct11_veiculo_de_outro_cliente_rejeitado(self):
        resposta = self.client.post(reverse("ordem_nova"), self.dados_ordem(veiculo=self.gol.pk))  # gol é do Bruno
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "não pertence ao cliente")
        self.assertEqual(OrdemServico.objects.count(), 0)

    def test_ct12_duas_ordens_em_execucao_no_mesmo_veiculo(self):
        primeira = self.client.post(reverse("ordem_nova"), self.dados_ordem(situacao="EM_EXECUCAO"))
        self.assertRedirects(primeira, reverse("ordens"))
        segunda = self.client.post(reverse("ordem_nova"), self.dados_ordem(situacao="EM_EXECUCAO", descricao="Outra"))
        self.assertEqual(segunda.status_code, 200)
        self.assertContains(segunda, "já possui outra ordem EM_EXECUCAO")
        self.assertEqual(OrdemServico.objects.filter(situacao="EM_EXECUCAO").count(), 1)

    def test_ct12_alterar_ordem_existente_para_em_execucao_tambem_e_bloqueado(self):
        self.client.post(reverse("ordem_nova"), self.dados_ordem(situacao="EM_EXECUCAO"))
        self.client.post(reverse("ordem_nova"), self.dados_ordem(descricao="Segunda"))
        segunda = OrdemServico.objects.get(descricao="Segunda")
        resposta = self.client.post(reverse("ordem_editar", args=[segunda.pk]),
                                    self.dados_ordem(descricao="Segunda", situacao="EM_EXECUCAO"))
        self.assertEqual(resposta.status_code, 200)
        segunda.refresh_from_db()
        self.assertEqual(segunda.situacao, "ABERTA")

    def test_ct13_veiculo_inativo_nao_recebe_em_execucao(self):
        self.uno.situacao = "INATIVO"
        self.uno.save()
        resposta = self.client.post(reverse("ordem_nova"), self.dados_ordem(situacao="EM_EXECUCAO"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "INATIVOS não podem")
        self.assertEqual(OrdemServico.objects.count(), 0)
        # uma ordem ABERTA para veículo inativo não viola RN06
        ok = self.client.post(reverse("ordem_nova"), self.dados_ordem(situacao="ABERTA"))
        self.assertRedirects(ok, reverse("ordens"))

    def test_ct14_editar_previsao_descricao_e_situacao(self):
        self.client.post(reverse("ordem_nova"), self.dados_ordem())
        ordem = OrdemServico.objects.get()
        nova_previsao = (timezone.localtime() + timedelta(days=12)).date()
        resposta = self.client.post(reverse("ordem_editar", args=[ordem.pk]), self.dados_ordem(
            previsao_entrega=nova_previsao.strftime("%Y-%m-%d"), descricao="Troca de correia", situacao="EM_EXECUCAO",
        ))
        self.assertRedirects(resposta, reverse("ordens"))
        ordem = OrdemServico.objects.get(pk=ordem.pk)  # relê do banco
        self.assertEqual(ordem.previsao_entrega, nova_previsao)
        self.assertEqual(ordem.descricao, "Troca de correia")
        self.assertEqual(ordem.situacao, "EM_EXECUCAO")

    def test_previsao_anterior_a_abertura_rejeitada(self):
        agora = timezone.localtime()
        resposta = self.client.post(reverse("ordem_nova"), self.dados_ordem(
            previsao_entrega=(agora - timedelta(days=2)).strftime("%Y-%m-%d")))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "não pode ser anterior")

    def test_ct15_listagem_em_ordem_de_abertura_com_cliente_e_veiculo(self):
        base = timezone.now()
        for dias, desc in [(1, "terceira"), (3, "primeira"), (2, "segunda")]:
            OrdemServico.objects.create(
                cliente=self.ana, veiculo=self.uno, data_abertura=base - timedelta(days=dias),
                previsao_entrega=(base + timedelta(days=5)).date(), descricao=desc)
        ordens = list(self.client.get(reverse("ordens")).context["ordens"])
        self.assertEqual([o.descricao for o in ordens], ["primeira", "segunda", "terceira"])
        pagina = self.client.get(reverse("ordens"))
        for texto in ["Ana Silva", "ABC1D23", "Uno"]:
            self.assertContains(pagina, texto)

    def test_regra_valida_tambem_no_modelo_fora_da_interface(self):
        with self.assertRaises(ValidationError):
            OrdemServico.objects.create(
                cliente=self.ana, veiculo=self.gol, data_abertura=timezone.now(),
                previsao_entrega=timezone.localdate() + timedelta(days=3), descricao="x")


class IntegridadeTests(BaseTest):
    def test_ct18_exclusao_de_cliente_ou_veiculo_com_ordens_e_bloqueada(self):
        OrdemServico.objects.create(
            cliente=self.ana, veiculo=self.uno, data_abertura=timezone.now(),
            previsao_entrega=timezone.localdate() + timedelta(days=3), descricao="Revisão")
        with self.assertRaises(ProtectedError):
            self.uno.delete()
        with self.assertRaises(ProtectedError):
            self.ana.delete()
        self.assertTrue(Veiculo.objects.filter(pk=self.uno.pk).exists())
        self.assertTrue(Cliente.objects.filter(pk=self.ana.pk).exists())
        self.assertEqual(OrdemServico.objects.count(), 1)

    def test_cliente_com_veiculo_tambem_nao_pode_ser_excluido(self):
        with self.assertRaises(ProtectedError):
            self.bruno.delete()
