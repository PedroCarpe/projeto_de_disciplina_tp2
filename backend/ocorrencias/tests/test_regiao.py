import json
from pathlib import Path

from django.contrib.auth.models import User
from django.contrib.gis.geos import GEOSGeometry, MultiPolygon, Point
from django.test import TestCase

from ocorrencias.forms import OcorrenciaForm
from ocorrencias.models import Ocorrencia
from regioes.models import Regiao


class OcorrenciaRegiaoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        caminho = (
            Path(__file__).resolve().parents[2]
            / "regioes"
            / "data"
            / "plano_piloto.geojson"
        )
        colecao = json.loads(caminho.read_text(encoding="utf-8"))
        geometria = GEOSGeometry(
            json.dumps(colecao["features"][0]["geometry"]), srid=4326
        )
        if geometria.geom_type == "Polygon":
            geometria = MultiPolygon(geometria, srid=4326)
        cls.regiao = Regiao.objects.create(
            codigo="RA-I",
            nome="Plano Piloto",
            limite=geometria,
        )
        caminho_tag = (
            Path(__file__).resolve().parents[2] / "regioes/data/taguatinga.geojson"
        )
        taguatinga = json.loads(caminho_tag.read_text(encoding="utf-8"))
        geometria_tag = GEOSGeometry(
            json.dumps(taguatinga["features"][0]["geometry"]), srid=4326
        )
        if geometria_tag.geom_type == "Polygon":
            geometria_tag = MultiPolygon(geometria_tag, srid=4326)
        cls.taguatinga = Regiao.objects.create(
            codigo="RA-III", nome="Taguatinga", limite=geometria_tag
        )
        caminho_ceil = (
            Path(__file__).resolve().parents[2] / "regioes/data/ceilandia.geojson"
        )
        ceilandia = json.loads(caminho_ceil.read_text(encoding="utf-8"))
        geometria_ceil = GEOSGeometry(
            json.dumps(ceilandia["features"][0]["geometry"]), srid=4326
        )
        if geometria_ceil.geom_type == "Polygon":
            geometria_ceil = MultiPolygon(geometria_ceil, srid=4326)
        cls.ceilandia = Regiao.objects.create(
            codigo="RA-IX", nome="Ceilândia", limite=geometria_ceil
        )
        cls.usuario = User.objects.create_user(
            username="ana@exemplo.com",
            email="ana@exemplo.com",
            password="senhaSegura123",
        )

    def test_formulario_aceita_ponto_dentro_da_regiao(self):
        ponto = self.regiao.limite.point_on_surface
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "descricao": "Buraco na via",
                "latitude": f"{ponto.y:.6f}",
                "longitude": f"{ponto.x:.6f}",
            }
        )

        self.assertTrue(formulario.is_valid(), formulario.errors)
        ocorrencia = formulario.save(self.usuario)
        self.assertEqual(ocorrencia.regiao, self.regiao)

    def test_formulario_rejeita_ponto_fora_da_regiao(self):
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "descricao": "Fora da área coberta",
                "latitude": "-15.7939",
                "longitude": "-48.5",
            }
        )

        self.assertFalse(formulario.is_valid())
        self.assertIn("__all__", formulario.errors)
        self.assertEqual(Ocorrencia.objects.count(), 0)

    def test_formulario_identifica_taguatinga_pelas_coordenadas(self):
        ponto = self.taguatinga.limite.point_on_surface
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "latitude": f"{ponto.y:.6f}",
                "longitude": f"{ponto.x:.6f}",
            }
        )

        self.assertTrue(formulario.is_valid(), formulario.errors)
        ocorrencia = formulario.save(self.usuario)
        self.assertEqual(ocorrencia.regiao, self.taguatinga)

    def test_formulario_identifica_ceilandia_pelas_coordenadas(self):
        ponto = self.ceilandia.limite.point_on_surface
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "latitude": f"{ponto.y:.6f}",
                "longitude": f"{ponto.x:.6f}",
            }
        )

        self.assertTrue(formulario.is_valid(), formulario.errors)
        ocorrencia = formulario.save(self.usuario)
        self.assertEqual(ocorrencia.regiao, self.ceilandia)

    def test_ponto_na_borda_e_considerado_dentro(self):
        linha = self.regiao.limite[0][0]
        ponto = Point(
            (linha[0][0] + linha[1][0]) / 2,
            (linha[0][1] + linha[1][1]) / 2,
            srid=4326,
        )
        formulario = OcorrenciaForm(
            {
                "tipo": "buraco",
                "latitude": f"{ponto.y:.6f}",
                "longitude": f"{ponto.x:.6f}",
            }
        )

        self.assertTrue(formulario.is_valid(), formulario.errors)
