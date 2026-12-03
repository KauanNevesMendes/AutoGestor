from datetime import date

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone


class Cliente(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField()
    telefone = models.CharField(max_length=20)
    # Documento de identificação armazenado criptografado (Fernet - reversível).
    documento_criptografado = models.TextField()

    def __str__(self):
        return self.nome

    class Meta:
        ordering = ["nome"]


class Veiculo(models.Model):
    CATEGORIAS = [
        ("PASSEIO", "Passeio"),
        ("UTILITARIO", "Utilitário"),
        ("MOTOCICLETA", "Motocicleta"),
        ("OUTRO", "Outro"),
    ]
    SITUACOES = [("ATIVO", "ATIVO"), ("INATIVO", "INATIVO")]

    # PROTECT: não permite excluir um cliente que possua veículos (RN10).
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="veiculos")
    placa = models.CharField(max_length=10, unique=True)
    modelo = models.CharField(max_length=100)
    ano = models.PositiveIntegerField()
    categoria = models.CharField(max_length=20, choices=CATEGORIAS)
    situacao = models.CharField(max_length=10, choices=SITUACOES, default="ATIVO")

    def clean(self):
        if self.ano is not None and not 1886 <= self.ano <= 2100:
            raise ValidationError({"ano": "Informe um ano válido."})

    def __str__(self):
        return f"{self.placa} - {self.modelo}"

    class Meta:
        ordering = ["placa"]


class OrdemServico(models.Model):
    SITUACOES = [
        ("ABERTA", "ABERTA"),
        ("EM_EXECUCAO", "EM_EXECUCAO"),
        ("CONCLUIDA", "CONCLUIDA"),
        ("CANCELADA", "CANCELADA"),
    ]

    # PROTECT: não permite excluir cliente/veículo que possua ordens (RN10).
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="ordens")
    veiculo = models.ForeignKey(Veiculo, on_delete=models.PROTECT, related_name="ordens")
    data_abertura = models.DateTimeField()
    previsao_entrega = models.DateField()
    descricao = models.TextField()
    situacao = models.CharField(max_length=20, choices=SITUACOES, default="ABERTA")
    observacoes = models.TextField(blank=True)

    def clean(self):
        super().clean()
        if not self.cliente_id or not self.veiculo_id:
            return  # campos obrigatórios já são reportados pela validação dos campos

        # RN04: o veículo precisa pertencer ao cliente da ordem.
        if self.veiculo.cliente_id != self.cliente_id:
            raise ValidationError("O veículo selecionado não pertence ao cliente informado.")

        # Previsão de entrega não pode ser anterior à abertura.
        if isinstance(self.previsao_entrega, date) and self.data_abertura:
            abertura = self.data_abertura
            if timezone.is_aware(abertura):
                abertura = timezone.localtime(abertura)
            if self.previsao_entrega < abertura.date():
                raise ValidationError(
                    {"previsao_entrega": "A previsão de entrega não pode ser anterior à data de abertura."}
                )

        if self.situacao == "EM_EXECUCAO":
            # RN06: veículo INATIVO não recebe ordem EM_EXECUCAO.
            if self.veiculo.situacao == "INATIVO":
                raise ValidationError("Veículos INATIVOS não podem receber ordens EM_EXECUCAO.")
            # RN05: apenas uma ordem EM_EXECUCAO por veículo.
            existe = (
                OrdemServico.objects.filter(veiculo_id=self.veiculo_id, situacao="EM_EXECUCAO")
                .exclude(pk=self.pk)
                .exists()
            )
            if existe:
                raise ValidationError("O veículo já possui outra ordem EM_EXECUCAO.")

    def save(self, *args, **kwargs):
        # Valida no servidor sempre que salvar. A linha do veículo é bloqueada
        # (SELECT ... FOR UPDATE no MySQL) para que duas requisições simultâneas
        # não consigam criar duas ordens EM_EXECUCAO para o mesmo veículo.
        with transaction.atomic():
            if self.veiculo_id:
                list(Veiculo.objects.select_for_update().filter(pk=self.veiculo_id))
            self.full_clean()
            return super().save(*args, **kwargs)

    def __str__(self):
        return f"OS #{self.pk}"

    class Meta:
        ordering = ["data_abertura", "id"]
