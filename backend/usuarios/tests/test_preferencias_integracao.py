import re

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import Client, TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao
from usuarios.models import PreferenciaNotificacao

User = get_user_model()


class PreferenciasIntegracaoTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(username="usuario")

        poligono = Polygon(
            (
                (-48.0, -16.0),
                (-47.9, -16.0),
                (-47.9, -15.9),
                (-48.0, -15.9),
                (-48.0, -16.0),
            ),
            srid=4326,
        )

        cls.regiao = Regiao.objects.create(
            codigo="TESTE_A",
            nome="Região Teste A",
            limite=MultiPolygon(poligono, srid=4326),
        )

    def setUp(self):
        self.client.force_login(self.usuario)
        self.url_pagina = reverse("notificacoes")
        self.url_api = reverse("preferencias_notificacao")

        self.dados = {
            "tipos": ["buraco", "lixo"],
            "regioes": [self.regiao.pk],
            "todas_regioes": False,
            "notificar_status": False,
            "notificar_tipos": True,
            "notificar_regioes": True,
        }

    def test_pagina_notificacoes(self):
        resposta = self.client.get(self.url_pagina)

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "usuarios/notificacoes.html")

        for codigo, nome in Ocorrencia.Tipo.choices:
            self.assertContains(resposta, f'value="{codigo}"')
            self.assertContains(resposta, nome)

        self.assertContains(resposta, self.regiao.nome)
        self.assertContains(resposta, f'value="{self.regiao.pk}"')

        for campo in (
            "data-preferencia-tipo",
            "data-preferencia-regiao",
            "data-preferencia-todas-regioes",
            "data-preferencias-salvar",
            "data-preferencias-status",
            'data-preferencia-alerta="status"',
            'data-preferencia-alerta="tipos"',
            'data-preferencia-alerta="regioes"',
        ):
            self.assertContains(resposta, campo)

    def test_exigir_autenticacao(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url_pagina).status_code, 302)

    def test_persistencia_entre_sessoes(self):
        resposta = self.client.post(
            self.url_api, self.dados, content_type="application/json"
        )
        self.assertEqual(resposta.status_code, 200)

        self.client.logout()
        self.client.force_login(self.usuario)

        resposta = self.client.get(self.url_api)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), self.dados)

    def test_rejeitar_post_sem_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        cliente.get(self.url_pagina)

        resposta = cliente.post(
            self.url_api, self.dados, content_type="application/json"
        )

        self.assertEqual(resposta.status_code, 403)
        self.assertFalse(PreferenciaNotificacao.objects.exists())

    def test_formulario_e_csrf_valido(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)

        resposta = cliente.get(self.url_pagina)
        html = resposta.content.decode()

        formulario = re.search(
            r"<form\b[^>]*data-preferencias-form\b[^>]*>.*?</form>",
            html,
            re.DOTALL,
        )
        assert formulario is not None

        self.assertIn(
            f'data-preferencias-url="{self.url_api}"',
            formulario.group(0),
        )

        token = re.search(
            r'name="csrfmiddlewaretoken"\s+value="([^"]+)"',
            formulario.group(0),
        )
        assert token is not None

        resposta = cliente.post(
            self.url_api,
            self.dados,
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token.group(1),
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json(), self.dados)
