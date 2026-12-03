from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from sistema.models import Cliente, OrdemServico, Veiculo
from sistema.seguranca import criptografar

# Todos os dados abaixo são FICTÍCIOS.
CLIENTES = [
    ("Ana Beatriz Silva", "ana.silva@exemplo.com", "(17) 99999-0001", "DOC-FICT-0001"),
    ("Carlos Eduardo Pereira", "carlos.pereira@exemplo.com", "(17) 99999-0002", "DOC-FICT-0002"),
    ("Mariana Costa Souza", "mariana.souza@exemplo.com", "(17) 99999-0003", "DOC-FICT-0003"),
    ("João Pedro Almeida", "joao.almeida@exemplo.com", "(17) 99999-0004", "DOC-FICT-0004"),
]

# (e-mail do cliente, placa, modelo, ano, categoria, situação)
VEICULOS = [
    ("ana.silva@exemplo.com", "ABC1D23", "Fiat Uno", 2018, "PASSEIO", "ATIVO"),
    ("ana.silva@exemplo.com", "BRA2E19", "Honda CG 160", 2021, "MOTOCICLETA", "ATIVO"),
    ("carlos.pereira@exemplo.com", "DEF4G56", "Fiat Strada", 2020, "UTILITARIO", "ATIVO"),
    ("mariana.souza@exemplo.com", "GHI7J89", "Chevrolet Onix", 2019, "PASSEIO", "ATIVO"),
    ("joao.almeida@exemplo.com", "JKL0M12", "Volkswagen Gol", 2005, "PASSEIO", "INATIVO"),
]

# (placa, dias atrás da abertura, dias até a previsão, descrição, situação)
ORDENS = [
    ("ABC1D23", 20, 5, "Revisão completa e troca de óleo", "CONCLUIDA"),
    ("DEF4G56", 10, 3, "Substituição de pastilhas e discos de freio", "EM_EXECUCAO"),
    ("GHI7J89", 5, 4, "Diagnóstico de ruído na suspensão dianteira", "ABERTA"),
    ("BRA2E19", 3, 2, "Troca de kit de transmissão", "ABERTA"),
    ("JKL0M12", 15, 1, "Orçamento de funilaria (cancelado pelo cliente)", "CANCELADA"),
]


class Command(BaseCommand):
    help = "Popula o banco com dados fictícios (clientes, veículos, ordens) e um funcionário de demonstração."

    def add_arguments(self, parser):
        parser.add_argument("--usuario", default="funcionario", help="login do funcionário de demonstração")
        parser.add_argument("--senha", default="Oficina@2026", help="senha do funcionário de demonstração (fictícia)")

    @transaction.atomic
    def handle(self, *args, **opcoes):
        User = get_user_model()
        usuario, criado = User.objects.get_or_create(
            username=opcoes["usuario"],
            defaults={"first_name": "Funcionário", "last_name": "Demonstração", "is_staff": True},
        )
        if criado:
            usuario.set_password(opcoes["senha"])  # armazenada com hash pelo Django
            usuario.save()

        clientes = {}
        for nome, email, telefone, documento in CLIENTES:
            cliente, _ = Cliente.objects.get_or_create(
                email=email,
                defaults={"nome": nome, "telefone": telefone,
                          "documento_criptografado": criptografar(documento)},
            )
            clientes[email] = cliente

        veiculos = {}
        for email, placa, modelo, ano, categoria, situacao in VEICULOS:
            veiculo, _ = Veiculo.objects.get_or_create(
                placa=placa,
                defaults={"cliente": clientes[email], "modelo": modelo, "ano": ano,
                          "categoria": categoria, "situacao": situacao},
            )
            veiculos[placa] = veiculo

        agora = timezone.now().replace(second=0, microsecond=0)
        for placa, dias_atras, dias_previsao, descricao, situacao in ORDENS:
            veiculo = veiculos[placa]
            if OrdemServico.objects.filter(veiculo=veiculo, descricao=descricao).exists():
                continue
            abertura = agora - timedelta(days=dias_atras)
            OrdemServico.objects.create(  # save() executa full_clean (regras RN04-RN06)
                cliente=veiculo.cliente,
                veiculo=veiculo,
                data_abertura=abertura,
                previsao_entrega=timezone.localtime(abertura).date() + timedelta(days=dias_previsao),
                descricao=descricao,
                situacao=situacao,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Dados fictícios prontos: {Cliente.objects.count()} clientes, "
            f"{Veiculo.objects.count()} veículos, {OrdemServico.objects.count()} ordens. "
            f"Usuário de demonstração: {opcoes['usuario']}"
        ))
