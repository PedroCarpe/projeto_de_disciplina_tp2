
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from ocorrencias.models import Ocorrencia
from usuarios.models import FavoritoOcorrencia


class FavoritoOcorrenciaModelTests(TestCase):
    """Testa a persistência e integridade dos favoritos."""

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

    def test_fav_m01_cria_favorito_associado_ao_usuario_e_ocorrencia(
        self,
    ) -> None:
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        self.assertEqual(favorito.usuario, self.usuario)
        self.assertEqual(favorito.ocorrencia, self.ocorrencia)
        self.assertIsNotNone(favorito.pk)

    def test_fav_m02_registra_data_de_criacao_automaticamente(
        self,
    ) -> None:
        antes = timezone.now()

        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        depois = timezone.now()

        self.assertIsNotNone(favorito.criado_em)
        self.assertGreaterEqual(favorito.criado_em, antes)
        self.assertLessEqual(favorito.criado_em, depois)

    def test_fav_m03_impede_favoritos_duplicados(self) -> None:
        FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                FavoritoOcorrencia.objects.create(
                    usuario=self.usuario,
                    ocorrencia=self.ocorrencia,
                )

    def test_fav_m04_permite_usuarios_diferentes_favoritarem_mesma_ocorrencia(
        self,
    ) -> None:
        primeiro = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        segundo = FavoritoOcorrencia.objects.create(
            usuario=self.outro_usuario,
            ocorrencia=self.ocorrencia,
        )

        self.assertNotEqual(primeiro.pk, segundo.pk)
        self.assertEqual(
            FavoritoOcorrencia.objects.filter(
                ocorrencia=self.ocorrencia,
            ).count(),
            2,
        )

    def test_fav_m05_permite_usuario_favoritar_ocorrencias_diferentes(
        self,
    ) -> None:
        primeiro = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        segundo = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.outra_ocorrencia,
        )

        self.assertNotEqual(primeiro.ocorrencia, segundo.ocorrencia)
        self.assertEqual(
            FavoritoOcorrencia.objects.filter(
                usuario=self.usuario,
            ).count(),
            2,
        )

    def test_fav_m06_exclui_favorito_quando_ocorrencia_e_excluida(
        self,
    ) -> None:
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        self.ocorrencia.delete()

        self.assertFalse(
            FavoritoOcorrencia.objects.filter(pk=favorito.pk).exists()
        )

    def test_fav_m07_exclui_favoritos_quando_usuario_e_excluido(
        self,
    ) -> None:
        favorito = FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        self.usuario.delete()

        self.assertFalse(
            FavoritoOcorrencia.objects.filter(pk=favorito.pk).exists()
        )

    def test_fav_m08_permite_consultar_favoritos_pelo_usuario(
        self,
    ) -> None:
        FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        favoritos = self.usuario.favoritos_ocorrencias.all()

        self.assertEqual(favoritos.count(), 1)
        self.assertEqual(
            favoritos.first().ocorrencia,
            self.ocorrencia,
        )

    def test_fav_m09_permite_consultar_usuarios_que_favoritaram_ocorrencia(
        self,
    ) -> None:
        FavoritoOcorrencia.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
        )

        favoritos = self.ocorrencia.favoritado_por.all()

        self.assertEqual(favoritos.count(), 1)
        self.assertEqual(
            favoritos.first().usuario,
            self.usuario,
        )
