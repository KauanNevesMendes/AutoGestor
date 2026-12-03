from django.contrib import admin

from .models import Cliente, OrdemServico, Veiculo


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nome", "email", "telefone")
    search_fields = ("nome",)
    readonly_fields = ("documento_criptografado",)

    def has_add_permission(self, request):
        # O cadastro deve ser feito pelo sistema, que criptografa o documento.
        return False


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ("placa", "modelo", "ano", "categoria", "situacao", "cliente")


@admin.register(OrdemServico)
class OrdemServicoAdmin(admin.ModelAdmin):
    list_display = ("cliente", "veiculo", "data_abertura", "previsao_entrega", "situacao")
