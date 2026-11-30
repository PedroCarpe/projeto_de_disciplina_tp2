from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.db import IntegrityError, transaction
from django.test import TestCase

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao
from usuarios.models import PreferenciaNotificacao, TipoPreferencia

User = get_user_model()


class PreferenciaNotificacaoModelTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(username="usuario")
        cls.outro_usuario = User.objects.create_user(username="outro")

        cls.tipo_buraco = TipoPreferencia.objects.get(codigo="buraco")
        cls.tipo_lixo = TipoPreferencia.objects.get(codigo="lixo")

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

        cls.regiao_a = Regiao.objects.create(
            codigo="TESTE_A",
            nome="Região A",
            limite=MultiPolygon(poligono, srid=4326),
        )

        cls.regiao_b = Regiao.objects.create(
            codigo="TESTE_B",
            nome="Região B",
            limite=MultiPolygon(poligono, srid=4326),
        )

    def setUp(self):
        self.preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario
        )

    def test_criacao_e_valores_padrao(self):
        self.assertEqual(self.usuario.preferencia_notificacao, self.preferencia)

        self.assertTrue(self.preferencia.notificar_status)
        self.assertTrue(self.preferencia.notificar_tipos)
        self.assertTrue(self.preferencia.notificar_regioes)
        self.assertFalse(self.preferencia.todas_regioes)

        self.assertEqual(self.preferencia.tipos.count(), 0)
        self.assertEqual(self.preferencia.regioes.count(), 0)

    def test_associar_e_atualizar_preferencias(self):
        self.preferencia.tipos.add(self.tipo_buraco, self.tipo_lixo)
        self.preferencia.regioes.add(self.regiao_a, self.regiao_b)

        self.assertEqual(self.preferencia.tipos.count(), 2)
        self.assertEqual(self.preferencia.regioes.count(), 2)

        self.preferencia.tipos.set([self.tipo_lixo])
        self.preferencia.regioes.set([self.regiao_b])

        self.preferencia.notificar_status = False
        self.preferencia.notificar_tipos = False
        self.preferencia.notificar_regioes = False
        self.preferencia.todas_regioes = True
        self.preferencia.save()
        self.preferencia.refresh_from_db()

        self.assertFalse(self.preferencia.notificar_status)
        self.assertFalse(self.preferencia.notificar_tipos)
        self.assertFalse(self.preferencia.notificar_regioes)
        self.assertTrue(self.preferencia.todas_regioes)

        self.assertEqual(list(self.preferencia.tipos.all()), [self.tipo_lixo])
        self.assertEqual(list(self.preferencia.regioes.all()), [self.regiao_b])

    def test_preferencia_unica_por_usuario(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PreferenciaNotificacao.objects.create(usuario=self.usuario)

    def test_independencia_entre_usuarios(self):
        outra = PreferenciaNotificacao.objects.create(
            usuario=self.outro_usuario,
            notificar_status=False,
        )

        outra.tipos.add(self.tipo_lixo)
        outra.regioes.add(self.regiao_b)

        self.preferencia.refresh_from_db()

        self.assertTrue(self.preferencia.notificar_status)
        self.assertFalse(self.preferencia.tipos.exists())
        self.assertFalse(self.preferencia.regioes.exists())

    def test_excluir_usuario(self):
        self.preferencia.tipos.add(self.tipo_buraco)
        self.preferencia.regioes.add(self.regiao_a)

        self.usuario.delete()

        self.assertFalse(PreferenciaNotificacao.objects.exists())
        self.assertTrue(TipoPreferencia.objects.filter(pk=self.tipo_buraco.pk).exists())
        self.assertTrue(Regiao.objects.filter(pk=self.regiao_a.pk).exists())


class TipoPreferenciaModelTest(TestCase):
    def test_codigo_tipo_unico(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                TipoPreferencia.objects.create(
                    codigo="buraco",
                    nome="Tipo duplicado",
                )

    def test_catalogo_corresponde_aos_tipos(self):
        self.assertEqual(
            dict(TipoPreferencia.objects.values_list("codigo", "nome")),
            dict(Ocorrencia.Tipo.choices),
        )
