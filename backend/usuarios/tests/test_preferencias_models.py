from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Polygon, MultiPolygon
from django.db import IntegrityError, transaction
from django.test import TestCase

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao
from usuarios.models import (
    PreferenciaNotificacao,
    TipoPreferencia,
)


User = get_user_model()


class PreferenciaNotificacaoModelTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(
            username="usuario_teste",
            password="senha_teste123",
        )

        cls.outro_usuario = User.objects.create_user(
            username="outro_usuario",
            password="senha_teste123",
        )

        cls.tipo_buraco, _ = TipoPreferencia.objects.get_or_create(
            codigo=Ocorrencia.Tipo.BURACO.value,
            defaults={
                "nome": Ocorrencia.Tipo.BURACO.label,
            },
        )

        cls.tipo_lixo, _ = TipoPreferencia.objects.get_or_create(
            codigo=Ocorrencia.Tipo.LIXO.value,
            defaults={
                "nome": Ocorrencia.Tipo.LIXO.label,
            },
        )

        poligono = Polygon((
            (-48.0, -16.0),
            (-47.9, -16.0),
            (-47.9, -15.9),
            (-48.0, -15.9),
            (-48.0, -16.0),
        ), srid=4326)

        cls.regiao_a = Regiao.objects.create(
            codigo="TESTE_A",
            nome="Região Teste A",
            limite=MultiPolygon(poligono, srid=4326),
        )

        cls.regiao_b = Regiao.objects.create(
            codigo="TESTE_B",
            nome="Região Teste B",
            limite=MultiPolygon(poligono, srid=4326),
        )

    def test_criar_preferencia(self):
        """PRE-M01: Criar preferências para um usuário."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        self.assertIsNotNone(preferencia.pk)
        self.assertEqual(preferencia.usuario, self.usuario)

        self.assertTrue(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).exists()
        )

    def test_valores_padrao(self):
        """PRE-M02: Verificar configurações iniciais."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        self.assertTrue(preferencia.notificar_status)
        self.assertTrue(preferencia.notificar_tipos)
        self.assertTrue(preferencia.notificar_regioes)

        self.assertFalse(preferencia.todas_regioes)

        self.assertEqual(preferencia.tipos.count(), 0)
        self.assertEqual(preferencia.regioes.count(), 0)

    def test_associar_multiplos_tipos(self):
        """PRE-M03: Selecionar múltiplos tipos."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        preferencia.tipos.add(
            self.tipo_buraco,
            self.tipo_lixo,
        )

        self.assertEqual(preferencia.tipos.count(), 2)

        self.assertCountEqual(
            preferencia.tipos.all(),
            [self.tipo_buraco, self.tipo_lixo],
        )

    def test_associar_multiplas_regioes(self):
        """PRE-M04: Selecionar múltiplas regiões."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        preferencia.regioes.add(
            self.regiao_a,
            self.regiao_b,
        )

        self.assertEqual(preferencia.regioes.count(), 2)

        self.assertCountEqual(
            preferencia.regioes.all(),
            [self.regiao_a, self.regiao_b],
        )

    def test_habilitar_todas_regioes(self):
        """PRE-M05: Habilitar todas as regiões."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
            todas_regioes=True,
        )

        preferencia.refresh_from_db()

        self.assertTrue(preferencia.todas_regioes)

    def test_atualizar_preferencias(self):
        """PRE-M06: Alterar e persistir preferências."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        preferencia.tipos.add(self.tipo_buraco)
        preferencia.regioes.add(self.regiao_a)

        preferencia.notificar_status = False
        preferencia.notificar_tipos = False
        preferencia.notificar_regioes = False
        preferencia.todas_regioes = True

        preferencia.save()

        preferencia.tipos.set([self.tipo_lixo])
        preferencia.regioes.set([self.regiao_b])

        preferencia_atualizada = (
            PreferenciaNotificacao.objects.get(
                pk=preferencia.pk,
            )
        )

        self.assertFalse(
            preferencia_atualizada.notificar_status
        )

        self.assertFalse(
            preferencia_atualizada.notificar_tipos
        )

        self.assertFalse(
            preferencia_atualizada.notificar_regioes
        )

        self.assertTrue(
            preferencia_atualizada.todas_regioes
        )

        self.assertCountEqual(
            preferencia_atualizada.tipos.all(),
            [self.tipo_lixo],
        )

        self.assertCountEqual(
            preferencia_atualizada.regioes.all(),
            [self.regiao_b],
        )

    def test_preferencia_unica_por_usuario(self):
        """PRE-M07: Impedir preferências duplicadas."""

        PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PreferenciaNotificacao.objects.create(
                    usuario=self.usuario,
                )

        self.assertEqual(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).count(),
            1,
        )

    def test_independencia_entre_usuarios(self):
        """PRE-M08: Preferências de usuários independentes."""

        preferencia_a = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
            notificar_status=False,
        )

        preferencia_b = PreferenciaNotificacao.objects.create(
            usuario=self.outro_usuario,
            notificar_status=True,
        )

        preferencia_a.tipos.add(self.tipo_buraco)
        preferencia_b.tipos.add(self.tipo_lixo)

        preferencia_a.regioes.add(self.regiao_a)
        preferencia_b.regioes.add(self.regiao_b)

        self.assertNotEqual(
            preferencia_a.pk,
            preferencia_b.pk,
        )

        self.assertFalse(preferencia_a.notificar_status)
        self.assertTrue(preferencia_b.notificar_status)

        self.assertCountEqual(
            preferencia_a.tipos.all(),
            [self.tipo_buraco],
        )

        self.assertCountEqual(
            preferencia_b.tipos.all(),
            [self.tipo_lixo],
        )

        self.assertCountEqual(
            preferencia_a.regioes.all(),
            [self.regiao_a],
        )

        self.assertCountEqual(
            preferencia_b.regioes.all(),
            [self.regiao_b],
        )

    def test_relacionamento_reverso(self):
        """PRE-M09: Consultar preferências pelo usuário."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        self.assertEqual(
            self.usuario.preferencia_notificacao,
            preferencia,
        )

    def test_excluir_usuario_remove_preferencia(self):
        """PRE-M10: Excluir preferências em cascata."""

        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        preferencia.tipos.add(self.tipo_buraco)
        preferencia.regioes.add(self.regiao_a)

        preferencia_id = preferencia.pk

        self.usuario.delete()

        self.assertFalse(
            PreferenciaNotificacao.objects.filter(
                pk=preferencia_id,
            ).exists()
        )

        # Excluir o usuário não deve excluir os tipos.
        self.assertTrue(
            TipoPreferencia.objects.filter(
                pk=self.tipo_buraco.pk,
            ).exists()
        )

        # Excluir o usuário não deve excluir as regiões.
        self.assertTrue(
            Regiao.objects.filter(
                pk=self.regiao_a.pk,
            ).exists()
        )


class TipoPreferenciaModelTest(TestCase):

    def test_codigo_tipo_unico(self):
        """PRE-M11: Impedir tipos duplicados."""

        TipoPreferencia.objects.get_or_create(
            codigo=Ocorrencia.Tipo.BURACO.value,
            defaults={
                "nome": Ocorrencia.Tipo.BURACO.label,
            },
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                TipoPreferencia.objects.create(
                    codigo=Ocorrencia.Tipo.BURACO.value,
                    nome="Tipo duplicado",
                )

    def test_catalogo_corresponde_aos_tipos(self):
        """PRE-M12: Catálogo consistente com TextChoices."""

        tipos_esperados = dict(Ocorrencia.Tipo.choices)

        tipos_cadastrados = dict(
            TipoPreferencia.objects.values_list(
                "codigo",
                "nome",
            )
        )

        self.assertEqual(
            tipos_cadastrados,
            tipos_esperados,
        )