from django.db import migrations


def criar_tabela_favorito_se_ausente(apps, schema_editor):
    FavoritoOcorrencia = apps.get_model("usuarios", "FavoritoOcorrencia")
    tabela = FavoritoOcorrencia._meta.db_table
    tabelas_existentes = schema_editor.connection.introspection.table_names()

    if tabela not in tabelas_existentes:
        schema_editor.create_model(FavoritoOcorrencia)


class Migration(migrations.Migration):
    dependencies = [
        ("usuarios", "0006_alter_favoritoocorrencia_options_and_more"),
    ]

    operations = [
        migrations.RunPython(
            criar_tabela_favorito_se_ausente,
            migrations.RunPython.noop,
        ),
    ]
