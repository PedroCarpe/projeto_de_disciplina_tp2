import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("regioes", "0001_initial"),
        ("ocorrencias", "0002_ocorrencia_usuario"),
    ]

    operations = [
        migrations.AddField(
            model_name="ocorrencia",
            name="regiao",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="ocorrencias",
                to="regioes.regiao",
            ),
        ),
    ]
