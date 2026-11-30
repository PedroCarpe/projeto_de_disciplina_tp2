import json
from pathlib import Path

from django.contrib.gis.geos import GEOSGeometry, MultiPolygon
from django.core.management.base import BaseCommand, CommandError

from regioes.models import Regiao


class Command(BaseCommand):
    help = "Carrega polígonos oficiais de Regiões Administrativas."

    def add_arguments(self, parser):
        parser.add_argument(
            "--arquivo",
            type=Path,
            action="append",
            dest="arquivos",
            help="GeoJSON de uma região. Pode ser informado mais de uma vez.",
        )

    def handle(self, *args, **options):
        arquivos = options["arquivos"] or [
            Path(__file__).resolve().parents[2] / "data" / "plano_piloto.geojson"
        ]
        for caminho in arquivos:
            try:
                colecao = json.loads(caminho.read_text(encoding="utf-8"))
                features = colecao["features"]
                if colecao.get("type") != "FeatureCollection" or len(features) != 1:
                    raise ValueError("O GeoJSON deve conter exatamente uma Feature.")
                feature = features[0]
                geometria = GEOSGeometry(json.dumps(feature["geometry"]), srid=4326)
            except (OSError, ValueError, KeyError, IndexError, TypeError) as erro:
                raise CommandError(f"Não foi possível ler {caminho}: {erro}") from erro

            if not geometria.valid:
                raise CommandError(f"O polígono em {caminho} é inválido.")
            if geometria.geom_type == "Polygon":
                geometria = MultiPolygon(geometria, srid=4326)
            elif geometria.geom_type != "MultiPolygon":
                raise CommandError(
                    f"A geometria em {caminho} precisa ser Polygon ou MultiPolygon."
                )

            propriedades = feature.get("properties", {})
            codigo = propriedades.get("ra_codigo")
            nome = propriedades.get("ra_nome")
            if not codigo or not nome:
                raise CommandError(f"{caminho} precisa conter ra_codigo e ra_nome.")

            regiao, criada = Regiao.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nome": nome.title(),
                    "limite": geometria,
                    "fonte": (
                        "https://www.geoservicos.ide.df.gov.br/arcgis/rest/services/"
                        "Publico/LIMITES/FeatureServer/1"
                    ),
                },
            )
            acao = "Criada" if criada else "Atualizada"
            self.stdout.write(
                self.style.SUCCESS(f"{acao} região: {regiao.nome} ({regiao.codigo}).")
            )
