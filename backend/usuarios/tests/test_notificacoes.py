from pathlib import Path
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao


class NotificacoesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(username="usuario")

        limite = MultiPolygon(
            Polygon(((-48, -16), (-47, -16), (-47, -15), (-48, -15), (-48, -16))),
            srid=4326,
        )

        cls.regiao = Regiao.objects.create(
            codigo="RA-TESTE",
            nome="Região Teste",
            limite=limite,
        )

    def setUp(self):
        self.url = reverse("notificacoes")
        self.client.force_login(self.usuario)

    def test_exigir_autenticacao(self):
        self.client.logout()
        resposta = self.client.get(self.url)

        self.assertEqual(resposta.status_code, 302)

        destino = urlparse(resposta.url)
        self.assertEqual(destino.path, reverse("login"))
        self.assertEqual(parse_qs(destino.query)["next"], [self.url])

    def test_acessar_pagina(self):
        resposta = self.client.get(self.url)

        self.assertFalse(self.usuario.is_staff)
        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "usuarios/notificacoes.html")
        self.assertContains(resposta, "static/js/notificacoes.js")

    def test_estrutura_das_abas(self):
        resposta = self.client.get(self.url)

        self.assertContains(resposta, 'role="tablist"')

        for aba in ("notificacoes", "favoritos", "preferencias"):
            self.assertContains(resposta, f'data-notificacao-aba="{aba}"')
            self.assertContains(resposta, f'id="painel-{aba}"')
            self.assertContains(resposta, f'aria-controls="painel-{aba}"')

        for include in ("alertas", "favoritos", "preferencias"):
            self.assertTemplateUsed(
                resposta, f"usuarios/includes/{include}.html"
            )

    def test_alertas_e_favoritos(self):
        resposta = self.client.get(self.url)

        for trecho in (
            "Você ainda não possui notificações",
            "Marcar todas como lidas",
            "Nenhuma ocorrência favoritada",
            "data-alertas-lista",
            "data-alertas-marcar-todas",
            "data-favoritos-status",
        ):
            self.assertContains(resposta, trecho)

    def test_preferencias(self):
        resposta = self.client.get(self.url)

        for trecho in (
            "Tipos de ocorrências",
            "Regiões de interesse",
            "Preferências de alertas",
            "Todas as regiões",
            "Salvar preferências",
            "data-preferencias-form",
            "data-preferencias-status",
        ):
            self.assertContains(resposta, trecho)

        for codigo, nome in Ocorrencia.Tipo.choices:
            self.assertContains(resposta, f'value="{codigo}"')
            self.assertContains(resposta, nome)

        self.assertContains(resposta, self.regiao.nome)
        self.assertContains(resposta, f'value="{self.regiao.pk}"')


class NotificacoesJsTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

        caminho = (
            Path(__file__).resolve().parents[2]
            / "static"
            / "js"
            / "notificacoes.js"
        )

        cls.js = caminho.read_text(encoding="utf-8")

    def test_alternancia_das_abas(self):
        for trecho in (
            "data-notificacao-aba",
            "aria-selected",
            "hidden",
            "tabIndex",
            "ArrowRight",
            "ArrowLeft",
        ):
            self.assertIn(trecho, self.js)

    def test_controles_de_preferencias(self):
        for trecho in (
            "data-preferencias-tipos",
            "data-preferencia-tipo",
            "data-preferencia-regiao",
            "data-preferencia-todas-regioes",
            "data-preferencia-alerta",
        ):
            self.assertIn(trecho, self.js)

    def test_nao_utiliza_persistencia_local(self):
        self.assertNotIn("localStorage", self.js)
        self.assertNotIn("sessionStorage", self.js)
