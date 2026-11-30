import json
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
        cls.usuario = User.objects.create_user(
            username="usuario_integracao",
            password="senha123",
        )

        poligono = Polygon((
            (-48.0, -16.0),
            (-47.9, -16.0),
            (-47.9, -15.9),
            (-48.0, -15.9),
            (-48.0, -16.0),
        ), srid=4326)

        cls.regiao = Regiao.objects.create(
            codigo="TESTE_A",
            nome="Região Teste A",
            limite=MultiPolygon(poligono, srid=4326),
        )

    def setUp(self):
        self.client.force_login(self.usuario)

        self.url_pagina = reverse("notificacoes")

        self.url_api = reverse(
            "preferencias_notificacao",
        )

    def dados_preferencia(self):
        return {
            "tipos": ["buraco", "lixo"],
            "regioes": [self.regiao.pk],
            "todas_regioes": False,
            "notificar_status": False,
            "notificar_tipos": True,
            "notificar_regioes": True,
        }

    def obter_formulario(self, resposta):
        html = resposta.content.decode()

        formulario = re.search(
            r"<form\b[^>]*data-preferencias-form\b"
            r"[^>]*>.*?</form>",
            html,
            flags=re.DOTALL,
        )

        self.assertIsNotNone(
            formulario,
            "Formulário de preferências não encontrado.",
        )

        return formulario.group(0)

    def test_acessar_pagina_autenticado(self):
        """PRE-I01: Acessar a página de notificações."""

        resposta = self.client.get(self.url_pagina)

        self.assertEqual(resposta.status_code, 200)

        self.assertTemplateUsed(
            resposta,
            "usuarios/notificacoes.html",
        )

    def test_acessar_pagina_sem_autenticacao(self):
        """PRE-I02: Exigir autenticação."""

        self.client.logout()

        resposta = self.client.get(self.url_pagina)

        self.assertEqual(resposta.status_code, 302)

    def test_pagina_disponibiliza_tipos(self):
        """PRE-I03: Exibir todos os tipos de ocorrência."""

        resposta = self.client.get(self.url_pagina)

        self.assertContains(
            resposta,
            "data-preferencia-tipo",
        )

        for codigo, nome in Ocorrencia.Tipo.choices:
            with self.subTest(codigo=codigo):
                self.assertContains(
                    resposta,
                    f'value="{codigo}"',
                )

                self.assertContains(resposta, nome)

    def test_pagina_disponibiliza_regioes(self):
        """PRE-I04: Exibir regiões cadastradas."""

        resposta = self.client.get(self.url_pagina)

        self.assertContains(
            resposta,
            "data-preferencia-regiao",
        )

        self.assertContains(
            resposta,
            self.regiao.nome,
        )

        self.assertContains(
            resposta,
            f'value="{self.regiao.pk}"',
        )

    def test_pagina_disponibiliza_alertas(self):
        """PRE-I05: Exibir os três tipos de alerta."""

        resposta = self.client.get(self.url_pagina)

        for alerta in ["status", "tipos", "regioes"]:
            with self.subTest(alerta=alerta):
                self.assertContains(
                    resposta,
                    f'data-preferencia-alerta="{alerta}"',
                )

    def test_pagina_disponibiliza_todas_regioes(self):
        """PRE-I06: Exibir opção de todas as regiões."""

        resposta = self.client.get(self.url_pagina)

        self.assertContains(
            resposta,
            "data-preferencia-todas-regioes",
        )

    def test_pagina_disponibiliza_botao_salvar(self):
        """PRE-I07: Exibir botão de salvar preferências."""

        resposta = self.client.get(self.url_pagina)

        self.assertContains(
            resposta,
            "data-preferencias-salvar",
        )

        self.assertContains(
            resposta,
            "data-preferencias-status",
        )

    def test_formulario_disponibiliza_url_api(self):
        """PRE-I08: Disponibilizar endereço da API."""

        resposta = self.client.get(self.url_pagina)

        formulario = self.obter_formulario(resposta)

        self.assertIn(
            f'data-preferencias-url="{self.url_api}"',
            formulario,
        )

    def test_formulario_disponibiliza_csrf(self):
        """PRE-I09: Disponibilizar CSRF no formulário."""

        resposta = self.client.get(self.url_pagina)

        formulario = self.obter_formulario(resposta)

        self.assertIn(
            'name="csrfmiddlewaretoken"',
            formulario,
        )

    def test_preferencias_persistem_apos_novo_acesso(self):
        """PRE-I10: Recuperar preferências salvas."""

        dados = self.dados_preferencia()

        resposta = self.client.post(
            self.url_api,
            data=json.dumps(dados),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 200)

        # Simular o encerramento da sessão.
        self.client.logout()

        # Iniciar uma nova sessão.
        self.client.force_login(self.usuario)

        resposta = self.client.get(self.url_pagina)

        self.assertEqual(resposta.status_code, 200)

        resposta = self.client.get(self.url_api)

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(resposta.json(), dados)

    def test_post_sem_csrf_rejeitado(self):
        """PRE-I11: Rejeitar atualização sem token CSRF."""

        cliente = Client(enforce_csrf_checks=True)

        cliente.force_login(self.usuario)

        cliente.get(self.url_pagina)

        resposta = cliente.post(
            self.url_api,
            data=json.dumps(self.dados_preferencia()),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 403)

        self.assertFalse(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).exists()
        )

    def test_post_com_csrf_valido(self):
        """PRE-I12: Aceitar atualização com CSRF válido."""

        cliente = Client(enforce_csrf_checks=True)

        cliente.force_login(self.usuario)

        resposta = cliente.get(self.url_pagina)

        formulario = self.obter_formulario(resposta)

        token = re.search(
            r'name="csrfmiddlewaretoken"\s+value="([^"]+)"',
            formulario,
        )

        self.assertIsNotNone(
            token,
            "Token CSRF não encontrado no formulário.",
        )

        resposta = cliente.post(
            self.url_api,
            data=json.dumps(self.dados_preferencia()),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token.group(1),
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(
            resposta.json(),
            self.dados_preferencia(),
        )