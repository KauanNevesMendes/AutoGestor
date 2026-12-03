from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ClienteForm, OrdemServicoForm, VeiculoForm
from .models import Cliente, OrdemServico, Veiculo


@login_required
def home(request):
    return render(request, "home.html")


# ---------------------------------------------------------------- Clientes
@login_required
def listar_clientes(request):
    termo = request.GET.get("busca", "").strip()
    clientes = Cliente.objects.all()
    if termo:
        clientes = clientes.filter(nome__icontains=termo)  # nome completo ou parcial
    return render(request, "clientes.html", {"clientes": clientes, "busca": termo})


@login_required
def cadastrar_cliente(request):
    form = ClienteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cliente cadastrado com sucesso.")
        return redirect("clientes")
    return render(request, "formulario.html", {"form": form, "titulo": "Cadastrar Cliente", "voltar": "clientes"})


@login_required
def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    form = ClienteForm(request.POST or None, instance=cliente)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Cliente atualizado com sucesso.")
        return redirect("clientes")
    return render(request, "formulario.html", {"form": form, "titulo": "Editar Cliente", "voltar": "clientes"})


# ---------------------------------------------------------------- Veículos
@login_required
def listar_veiculos(request):
    return render(request, "veiculos.html", {"veiculos": Veiculo.objects.select_related("cliente")})


@login_required
def cadastrar_veiculo(request):
    form = VeiculoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Veículo cadastrado com sucesso.")
        return redirect("veiculos")
    return render(request, "formulario.html", {"form": form, "titulo": "Cadastrar Veículo", "voltar": "veiculos"})


# ---------------------------------------------------------------- Ordens
def _processar_ordem(request, form, titulo):
    """Valida e salva a ordem. As regras de negócio são verificadas no servidor
    (formulário + OrdemServico.clean/save), nunca apenas na interface."""
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except ValidationError as erro:  # ex.: conflito detectado dentro da transação
            form.add_error(None, erro)
        else:
            messages.success(request, "Ordem de serviço salva com sucesso.")
            return redirect("ordens")
    return render(request, "formulario.html", {"form": form, "titulo": titulo, "voltar": "ordens"})


@login_required
def listar_ordens(request):
    ordens = OrdemServico.objects.select_related("cliente", "veiculo").order_by("data_abertura", "id")
    return render(request, "ordens.html", {"ordens": ordens})


@login_required
def cadastrar_ordem(request):
    form = OrdemServicoForm(request.POST or None)
    return _processar_ordem(request, form, "Cadastrar Ordem de Serviço")


@login_required
def editar_ordem(request, pk):
    ordem = get_object_or_404(OrdemServico, pk=pk)
    form = OrdemServicoForm(request.POST or None, instance=ordem)
    return _processar_ordem(request, form, "Editar Ordem de Serviço")
