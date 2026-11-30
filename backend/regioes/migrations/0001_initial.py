import django.contrib.gis.db.models.fields
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Regiao",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("codigo", models.CharField(max_length=20, unique=True)),
                ("nome", models.CharField(max_length=100, unique=True)),
                (
                    "limite",
                    django.contrib.gis.db.models.fields.MultiPolygonField(srid=4326),
                ),
                ("fonte", models.URLField(blank=True)),
                ("atualizada_em", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "região administrativa",
                "verbose_name_plural": "regiões administrativas",
                "ordering": ["nome"],
            },
        ),
    ]
