
import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia
from usuarios.models import FavoritoOcorrencia


class FavoritosViewsTests(TestCase):
    """Testa as operações HTTP de favoritos."""

    def setUp(self) -> None:
        self.usuario = User.objects.create_user(
            username="usuario@exemplo.com",
            email="usuario@exemplo.com",
            password="senha123",
        )

        self.outro_usuario = User.objects.create_user(
            username="outro@exemplo.com",
            email="outro@exemplo.com",
            password="senha123",
        )

        self.ocorrencia = Ocorrencia.objects.create(
            usuario=self.outro_usuario,
            tipo=Ocorrencia.Tipo.BURACO,
            descricao="Buraco na avenida principal",
        )

        self.outra_ocorrencia = Ocorrencia.objects.create(
            usuario=self.outro_usuario,
            tipo=Ocorrencia.Tipo.ILUMINACAO,
            descricao="Poste sem iluminação",
        )

        self.url_favoritos = reverse("favoritos")
        self.url_remover = lambda pk: reverse(
            "favorito_remover",
            args=[pk],
        )
        self.url_status = lambda pk: reverse(
            "favorito_status",
            args=[pk],
        )

    def autenticar(self) -> None:
        self.client.force_login(self.usuario)

    # ---------------------------------------------------------
    # AUTENTICAÇÃO
    # ---------------------------------------------------------

    def test_fav_v01_visitante_nao_consegue_favoritar(self) -> None:
        resposta = self.client.post(
            self.url_favoritos,
            data=json.dumps({"ocorrencia_id": self.ocorrencia.pk}),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(FavoritoOcorrencia.objects.exists())

    def test_fav_v02_visitante_nao_consegue_listar_favoritos(self) -> None:
        resposta = self.client.get(self.url_favoritos)

        self.assertEqual(resposta.status_code, 302)

    def test_fav_v03_visitante_nao_consegue_consultar_status(self) -> None:
        resposta = self.client.get(
            self.url_status(self.ocorrencia.pk)
        )

        self.assertEqual(resposta.status_code, 302)

    # ---------------------------------------------------------
    # CRIAÇÃO
    # ---------------------------------------------------------

    def test_fav_v04_usuario_consegue_favoritar_ocorrencia(self) -> None:
        self.autenticar()

        resposta = self.client.post(
            self.url_favoritos,
            data=json.dumps({"ocorrencia_id": self.ocorrencia.pk}),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 201)
        self.assertTrue(
            FavoritoOcorrencia.objects.filter(
                usuario=self.usuario,
                ocorrencia=self.ocorrencia,
            ).exists()
        )

        dados = resposta.json()
        self.assertEqual(dados["ocorrencia_id"], self.ocorrencia.pk)
        self.assertTrue(dados["criado"])

    def test_fav_v05_nao_cria_favorito_sem_id_da_ocorrencia(self) -> None:
        self.autenticar()

        resposta = self.client.post(
            self.url_favoritos,
            data=json.dumps({}),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertFalse(FavoritoOcorrencia.objects.exists())

    def test_fav_v06_nao_cria_favorito_para_ocorrencia_inexistente(
        self,
    ) -> None:
        self.autenticar()

        resposta = self.client.post(
            self.url_favoritos,
            data=json.dumps({"ocorrencia_id": 999999}),
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 404)
        self.assertFalse(FavoritoOcorrencia.objects.exists())

    def test_fav_v07_favoritar_duas_vezes_nao_duplica_registro(
        self,
    ) -> None:
        self.autenticar()

        dados = json.dumps({"ocorrencia_id": self.ocorrencia.pk})

        primeira = self.client.post(
            self.url_favoritos,
            data=dados,
            content_type="application/json",
        )

        segunda = self.client.post(
            self.url_favoritos,
            data=dados,
            content_type="application/json",
        )

        self.assertEqual(primeira.status_code, 201)
        self.assertEqual(segunda.status_code, 200)
        self.assertFalse(segunda.json()["criado"])

        self.assertEqual(
            FavoritoOcorrencia.objects.filter(
                usuario=self.usuario,
                ocorrencia=self.ocorrencia,
            ).count(),
            1,
        )

    # ---------------------------------------------------------
    # EXCLUSÃO
    # ---------------------------------------------------------

    def test_fav_v08_usuario_consegue_desfavoritar(self) -> None:
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        self.autenticar()

        resposta = self.client.delete(
            self.url_remover(favorito.pk)
        )

        self.assertEqual(resposta.status_code, 204)
        self.assertFalse(
            FavoritoOcorrencia.objects.filter(pk=favorito.pk).exists()
        )

    def test_fav_v09_usuario_nao_remove_favorito_de_outra_pessoa(
        self,
    ) -> None:
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.outro_usuario,
            ocorrencia=self.ocorrencia,
        )

        self.autenticar()

        resposta = self.client.delete(
            self.url_remover(favorito.pk)
        )

        self.assertEqual(resposta.status_code, 404)
        self.assertTrue(
            FavoritoOcorrencia.objects.filter(pk=favorito.pk).exists()
        )

    def test_fav_v10_desfavoritar_registro_inexistente_retorna_404(
        self,
    ) -> None:
        self.autenticar()

        resposta = self.client.delete(
            self.url_remover(999999)
        )

        self.assertEqual(resposta.status_code, 404)

    # ---------------------------------------------------------
    # LISTAGEM
    # ---------------------------------------------------------

    def test_fav_v11_lista_apenas_favoritos_do_usuario_autenticado(
        self,
    ) -> None:
        FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        FavoritoOcorrencia.objects.create(
            usuario=self.outro_usuario,
            ocorrencia=self.outra_ocorrencia,
        )

        self.autenticar()

        resposta = self.client.get(self.url_favoritos)

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()

        self.assertEqual(len(dados["favoritos"]), 1)
        self.assertEqual(
            dados["favoritos"][0]["ocorrencia"]["id"],
            self.ocorrencia.pk,
        )

    def test_fav_v12_lista_vazia_quando_usuario_nao_tem_favoritos(
        self,
    ) -> None:
        self.autenticar()

        resposta = self.client.get(self.url_favoritos)

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["favoritos"], [])

    # ---------------------------------------------------------
    # CONSULTA DE STATUS
    # ---------------------------------------------------------

    def test_fav_v13_identifica_ocorrencia_favoritada(self) -> None:
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        self.autenticar()

        resposta = self.client.get(
            self.url_status(self.ocorrencia.pk)
        )

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()

        self.assertTrue(dados["favoritado"])
        self.assertEqual(dados["favorito_id"], favorito.pk)
        self.assertEqual(
            dados["ocorrencia_id"],
            self.ocorrencia.pk,
        )

    def test_fav_v14_identifica_ocorrencia_nao_favoritada(self) -> None:
        self.autenticar()

        resposta = self.client.get(
            self.url_status(self.ocorrencia.pk)
        )

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()

        self.assertFalse(dados["favoritado"])
        self.assertIsNone(dados["favorito_id"])

    def test_fav_v15_status_de_ocorrencia_inexistente_retorna_404(
        self,
    ) -> None:
        self.autenticar()

        resposta = self.client.get(
            self.url_status(999999)
        )

        self.assertEqual(resposta.status_code, 404)
