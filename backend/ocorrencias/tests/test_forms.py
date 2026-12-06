from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase

from ocorrencias.forms import OcorrenciaForm
from ocorrencias.models import Ocorrencia


class OcorrenciaFormUnitTests(SimpleTestCase):
    def test_formulario_valida_dados_corretos_sem_salvar(self) -> None:
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "descricao": "Buraco na calçada",
                "latitude": "-23.550500",
                "longitude": "-46.633300",
            }
        )

        regiao = patch("ocorrencias.forms.Regiao.objects.filter").start()
        regiao.return_value.first.return_value.limite.covers.return_value = True
        try:
            self.assertTrue(formulario.is_valid())
        finally:
            patch.stopall()
        self.assertEqual(formulario.cleaned_data["tipo"], "buraco")
        self.assertEqual(formulario.cleaned_data["descricao"], "Buraco na calçada")
        self.assertEqual(str(formulario.cleaned_data["latitude"]), "-23.550500")
        self.assertEqual(str(formulario.cleaned_data["longitude"]), "-46.633300")


class OcorrenciaFormSaveTests(TestCase):
    def setUp(self) -> None:
        self.usuario = User.objects.create_user(
            username="ana@exemplo.com",
            email="ana@exemplo.com",
            password="senhaSegura123",
        )

    def test_save_cria_ocorrencia_com_localizacao(self) -> None:
        import json
        from pathlib import Path

        from django.contrib.gis.geos import GEOSGeometry, MultiPolygon

        from regioes.models import Regiao

        dados_geojson = json.loads(
            (
                Path(__file__).resolve().parents[2]
                / "regioes/data/plano_piloto.geojson"
            ).read_text(encoding="utf-8")
        )
        limite = GEOSGeometry(
            json.dumps(dados_geojson["features"][0]["geometry"]), srid=4326
        )
        if limite.geom_type == "Polygon":
            limite = MultiPolygon(limite, srid=4326)
        Regiao.objects.create(codigo="RA-I", nome="Plano Piloto", limite=limite)
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "descricao": "Buraco na calçada",
                "latitude": "-15.793900",
                "longitude": "-47.882800",
            }
        )

        self.assertTrue(formulario.is_valid())

        ocorrencia = formulario.save(self.usuario)

        self.assertIsNotNone(ocorrencia.pk)
        self.assertEqual(Ocorrencia.objects.count(), 1)
        self.assertEqual(ocorrencia.usuario, self.usuario)
        self.assertEqual(ocorrencia.tipo, "buraco")
        self.assertAlmostEqual(ocorrencia.localizacao.x, -47.8828)
        self.assertAlmostEqual(ocorrencia.localizacao.y, -15.7939)
