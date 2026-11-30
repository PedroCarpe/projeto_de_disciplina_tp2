from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia
from usuarios.models import FavoritoOcorrencia


class FavoritosViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(username="usuario")
        cls.outro_usuario = User.objects.create_user(username="outro")

        cls.ocorrencia = Ocorrencia.objects.create(
            usuario=cls.outro_usuario,
            tipo=Ocorrencia.Tipo.BURACO,
        )

    def setUp(self):
        self.client.force_login(self.usuario)
        self.url = reverse("favoritos")
        self.url_status = reverse("favorito_status", args=[self.ocorrencia.pk])

    def favoritar(self):
        return self.client.post(
            self.url,
            {"ocorrencia_id": self.ocorrencia.pk},
            content_type="application/json",
        )

    def test_exigir_autenticacao(self):
        self.client.logout()

        self.assertEqual(self.favoritar().status_code, 302)
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.assertEqual(self.client.get(self.url_status).status_code, 302)
        self.assertFalse(FavoritoOcorrencia.objects.exists())

    def test_favoritar_sem_duplicar(self):
        primeira = self.favoritar()
        segunda = self.favoritar()

        self.assertEqual(primeira.status_code, 201)
        self.assertEqual(segunda.status_code, 200)
        self.assertTrue(primeira.json()["criado"])
        self.assertFalse(segunda.json()["criado"])
        self.assertEqual(primeira.json()["ocorrencia_id"], self.ocorrencia.pk)

        self.assertEqual(
            FavoritoOcorrencia.objects.filter(
                usuario=self.usuario,
                ocorrencia=self.ocorrencia,
            ).count(),
            1,
        )

    def test_rejeitar_dados_invalidos(self):
        for dados, status in (
            ({}, 400),
            ({"ocorrencia_id": 999999}, 404),
        ):
            resposta = self.client.post(
                self.url, dados, content_type="application/json"
            )
            self.assertEqual(resposta.status_code, status)

        self.assertFalse(FavoritoOcorrencia.objects.exists())

    def test_desfavoritar(self):
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        url = reverse("favorito_remover", args=[favorito.pk])

        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(FavoritoOcorrencia.objects.exists())
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_nao_remover_favorito_de_outro_usuario(self):
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.outro_usuario,
            ocorrencia=self.ocorrencia,
        )

        url = reverse("favorito_remover", args=[favorito.pk])

        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(
            FavoritoOcorrencia.objects.filter(pk=favorito.pk).exists()
        )

    def test_listar_apenas_proprios_favoritos(self):
        FavoritoOcorrencia.objects.create(
            usuario=self.outro_usuario,
            ocorrencia=self.ocorrencia,
        )

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["favoritos"], [])

        self.favoritar()

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 200)

        favoritos = resposta.json()["favoritos"]

        self.assertEqual(len(favoritos), 1)
        self.assertEqual(favoritos[0]["ocorrencia"]["id"], self.ocorrencia.pk)

    def test_consultar_status(self):
        resposta = self.client.get(self.url_status)

        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(resposta.json()["favoritado"])
        self.assertIsNone(resposta.json()["favorito_id"])

        self.favoritar()
        favorito = FavoritoOcorrencia.objects.get(usuario=self.usuario)

        resposta = self.client.get(self.url_status)

        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.json()["favoritado"])
        self.assertEqual(resposta.json()["favorito_id"], favorito.pk)
        self.assertEqual(resposta.json()["ocorrencia_id"], self.ocorrencia.pk)

        url = reverse("favorito_status", args=[999999])
        self.assertEqual(self.client.get(url).status_code, 404)
