from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Cliente, OrdemServico, Veiculo
from .seguranca import criptografar

FORMATO_DATA_HORA = "%Y-%m-%dT%H:%M"


class ClienteForm(forms.ModelForm):
    documento = forms.CharField(
        label="Documento de identificação",
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )

    class Meta:
        model = Cliente
        fields = ["nome", "email", "telefone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # O documento nunca é exibido em texto simples. Em branco = manter o atual.
            self.fields["documento"].help_text = (
                "Deixe em branco para manter o documento já armazenado."
            )

    def clean_documento(self):
        documento = self.cleaned_data["documento"].strip()
        if not self.instance.pk and not documento:
            raise ValidationError("Informe o documento.")
        return documento

    def save(self, commit=True):
        cliente = super().save(commit=False)
        documento = self.cleaned_data["documento"]
        if documento:  # só substitui quando um novo valor é informado
            cliente.documento_criptografado = criptografar(documento)
        if commit:
            cliente.save()
        return cliente


class VeiculoForm(forms.ModelForm):
    class Meta:
        model = Veiculo
        fields = ["cliente", "placa", "modelo", "ano", "categoria", "situacao"]

    def clean_placa(self):
        return self.cleaned_data["placa"].strip().upper()


class OrdemServicoForm(forms.ModelForm):
    data_abertura = forms.DateTimeField(
        label="Data de abertura",
        input_formats=[FORMATO_DATA_HORA, "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format=FORMATO_DATA_HORA),
    )
    previsao_entrega = forms.DateField(
        label="Previsão de entrega",
        input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )

    class Meta:
        model = OrdemServico
        fields = [
            "cliente", "veiculo", "data_abertura", "previsao_entrega",
            "descricao", "situacao", "observacoes",
        ]
        widgets = {
            "descricao": forms.Textarea(attrs={"rows": 3}),
            "observacoes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["veiculo"].queryset = Veiculo.objects.select_related("cliente")
        self.fields["veiculo"].label_from_instance = (
            lambda v: f"{v.placa} - {v.modelo} ({v.cliente.nome})"
        )
        if not self.instance.pk:
            self.fields["data_abertura"].initial = timezone.localtime().replace(
                second=0, microsecond=0
            )
