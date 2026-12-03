import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Cliente",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nome", models.CharField(max_length=100)),
                ("email", models.EmailField(max_length=254)),
                ("telefone", models.CharField(max_length=20)),
                ("documento_criptografado", models.TextField()),
            ],
            options={"ordering": ["nome"]},
        ),
        migrations.CreateModel(
            name="Veiculo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("placa", models.CharField(max_length=10, unique=True)),
                ("modelo", models.CharField(max_length=100)),
                ("ano", models.PositiveIntegerField()),
                ("categoria", models.CharField(choices=[("PASSEIO", "Passeio"), ("UTILITARIO", "Utilitário"), ("MOTOCICLETA", "Motocicleta"), ("OUTRO", "Outro")], max_length=20)),
                ("situacao", models.CharField(choices=[("ATIVO", "ATIVO"), ("INATIVO", "INATIVO")], default="ATIVO", max_length=10)),
                ("cliente", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="veiculos", to="sistema.cliente")),
            ],
            options={"ordering": ["placa"]},
        ),
        migrations.CreateModel(
            name="OrdemServico",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("data_abertura", models.DateTimeField()),
                ("previsao_entrega", models.DateField()),
                ("descricao", models.TextField()),
                ("situacao", models.CharField(choices=[("ABERTA", "ABERTA"), ("EM_EXECUCAO", "EM_EXECUCAO"), ("CONCLUIDA", "CONCLUIDA"), ("CANCELADA", "CANCELADA")], default="ABERTA", max_length=20)),
                ("observacoes", models.TextField(blank=True)),
                ("cliente", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ordens", to="sistema.cliente")),
                ("veiculo", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ordens", to="sistema.veiculo")),
            ],
            options={"ordering": ["data_abertura", "id"]},
        ),
    ]
