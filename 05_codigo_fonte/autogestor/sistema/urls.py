from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("clientes/", views.listar_clientes, name="clientes"),
    path("clientes/novo/", views.cadastrar_cliente, name="cliente_novo"),
    path("clientes/<int:pk>/editar/", views.editar_cliente, name="cliente_editar"),
    path("veiculos/", views.listar_veiculos, name="veiculos"),
    path("veiculos/novo/", views.cadastrar_veiculo, name="veiculo_novo"),
    path("ordens/", views.listar_ordens, name="ordens"),
    path("ordens/nova/", views.cadastrar_ordem, name="ordem_nova"),
    path("ordens/<int:pk>/editar/", views.editar_ordem, name="ordem_editar"),
]
