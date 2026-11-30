from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import TestCase

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao
from usuarios.models import (
    FavoritoOcorrencia,
    Notificacao,
    PreferenciaNotificacao,
    TipoPreferencia,
)
from usuarios.services.notificacoes import (
    notificar_alteracao_status,
    notificar_nova_ocorrencia,
)

User = get_user_model()


class NotificacaoStatusServiceTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.autor = User.objects.create_user(username="autor")
        cls.seguidor = User.objects.create_user(username="seguidor")
        cls.outro = User.objects.create_user(username="outro")

        cls.ocorrencia = Ocorrencia.objects.create(
            usuario=cls.autor,
            tipo=Ocorrencia.Tipo.BURACO,
            status=Ocorrencia.Status.ABERTO,
        )

    def favoritar(self, usuario):
        FavoritoOcorrencia.objects.create(usuario=usuario, ocorrencia=self.ocorrencia)

    def alterar_status(self, status=Ocorrencia.Status.EM_ANDAMENTO):
        anterior = self.ocorrencia.status
        self.ocorrencia.status = status
        self.ocorrencia.save(update_fields=["status"])
        return notificar_alteracao_status(self.ocorrencia, anterior)

    def destinatarios(self):
        return list(Notificacao.objects.values_list("usuario_id", flat=True))

    def test_notificar_autor_e_seguidor(self):
        self.favoritar(self.seguidor)

        self.assertEqual(self.alterar_status(), 2)
        self.assertCountEqual(self.destinatarios(), [self.autor.pk, self.seguidor.pk])
        self.assertFalse(PreferenciaNotificacao.objects.exists())

    def test_respeitar_preferencias(self):
        self.favoritar(self.seguidor)

        for usuario in (self.autor, self.seguidor):
            PreferenciaNotificacao.objects.create(
                usuario=usuario, notificar_status=False
            )

        self.assertEqual(self.alterar_status(), 0)
        self.assertFalse(Notificacao.objects.exists())

    def test_nao_notificar_usuario_inativo(self):
        self.favoritar(self.seguidor)
        self.seguidor.is_active = False
        self.seguidor.save(update_fields=["is_active"])

        self.alterar_status()

        self.assertEqual(self.destinatarios(), [self.autor.pk])

    def test_nao_duplicar_autor_que_favoritou(self):
        self.favoritar(self.autor)

        self.assertEqual(self.alterar_status(), 1)
        self.assertEqual(self.destinatarios(), [self.autor.pk])

    def test_status_inalterado(self):
        self.assertEqual(self.alterar_status(Ocorrencia.Status.ABERTO), 0)
        self.assertFalse(Notificacao.objects.exists())

    def test_dados_da_notificacao(self):
        self.alterar_status(Ocorrencia.Status.RESOLVIDO)

        notificacao = Notificacao.objects.get()

        self.assertEqual(notificacao.usuario, self.autor)
        self.assertEqual(notificacao.ocorrencia, self.ocorrencia)
        self.assertEqual(notificacao.tipo, Notificacao.Tipo.STATUS)
        self.assertFalse(notificacao.lida)
        self.assertIsNone(notificacao.lida_em)
        self.assertIn(self.ocorrencia.get_status_display(), notificacao.mensagem)

    def test_alteracoes_distintas(self):
        self.alterar_status(Ocorrencia.Status.EM_ANDAMENTO)
        self.alterar_status(Ocorrencia.Status.RESOLVIDO)

        self.assertEqual(Notificacao.objects.count(), 2)


class NotificacaoNovaOcorrenciaServiceTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.autor = User.objects.create_user(username="autor")
        cls.usuario_a = User.objects.create_user(username="usuario_a")
        cls.usuario_b = User.objects.create_user(username="usuario_b")
        cls.usuario_c = User.objects.create_user(username="usuario_c")

        cls.tipo = TipoPreferencia.objects.get(codigo=Ocorrencia.Tipo.BURACO)
        cls.outro_tipo = TipoPreferencia.objects.get(codigo=Ocorrencia.Tipo.LIXO)

        poligono = Polygon.from_bbox((-48.0, -16.0, -47.9, -15.9))
        poligono.srid = 4326

        cls.regiao = Regiao.objects.create(
            codigo="NOT_A",
            nome="Região A",
            limite=MultiPolygon(poligono, srid=4326),
        )

        cls.outra_regiao = Regiao.objects.create(
            codigo="NOT_B",
            nome="Região B",
            limite=MultiPolygon(poligono, srid=4326),
        )

        cls.ocorrencia = Ocorrencia.objects.create(
            usuario=cls.autor,
            tipo=Ocorrencia.Tipo.BURACO,
            regiao=cls.regiao,
        )

    def configurar(self, usuario, tipos=(), regioes=(), **dados):
        preferencia = PreferenciaNotificacao.objects.create(usuario=usuario, **dados)
        preferencia.tipos.set(tipos)
        preferencia.regioes.set(regioes)

    def gerar(self):
        return notificar_nova_ocorrencia(self.ocorrencia)

    def destinatarios(self):
        return list(Notificacao.objects.values_list("usuario_id", flat=True))

    def test_notificar_por_tipo(self):
        self.configurar(self.usuario_a, tipos=[self.tipo])
        self.configurar(self.usuario_b, tipos=[self.outro_tipo])

        self.assertEqual(self.gerar(), 1)
        self.assertEqual(self.destinatarios(), [self.usuario_a.pk])

        notificacao = Notificacao.objects.get()
        self.assertEqual(notificacao.ocorrencia, self.ocorrencia)
        self.assertEqual(notificacao.tipo, Notificacao.Tipo.NOVA_OCORRENCIA)
        self.assertFalse(notificacao.lida)
        self.assertIsNone(notificacao.lida_em)
        self.assertIn(self.ocorrencia.get_tipo_display(), notificacao.mensagem)

    def test_notificar_por_regiao(self):
        self.configurar(self.usuario_a, regioes=[self.regiao])
        self.configurar(self.usuario_b, regioes=[self.outra_regiao])

        self.assertEqual(self.gerar(), 1)
        self.assertEqual(self.destinatarios(), [self.usuario_a.pk])

    def test_notificar_todas_regioes(self):
        self.configurar(self.usuario_a, todas_regioes=True)

        self.assertEqual(self.gerar(), 1)
        self.assertEqual(self.destinatarios(), [self.usuario_a.pk])

    def test_combinar_tipo_e_regiao_sem_duplicar(self):
        self.configurar(self.usuario_a, tipos=[self.tipo])
        self.configurar(self.usuario_b, regioes=[self.regiao])
        self.configurar(
            self.usuario_c,
            tipos=[self.tipo, self.outro_tipo],
            regioes=[self.regiao, self.outra_regiao],
            todas_regioes=True,
        )

        self.assertEqual(self.gerar(), 3)
        self.assertCountEqual(
            self.destinatarios(),
            [self.usuario_a.pk, self.usuario_b.pk, self.usuario_c.pk],
        )

    def test_respeitar_alertas_desabilitados(self):
        self.configurar(
            self.usuario_a,
            tipos=[self.tipo],
            regioes=[self.regiao],
            todas_regioes=True,
            notificar_tipos=False,
            notificar_regioes=False,
        )

        self.assertEqual(self.gerar(), 0)
        self.assertFalse(Notificacao.objects.exists())

    def test_nao_notificar_autor_e_inativos(self):
        self.configurar(self.autor, tipos=[self.tipo])
        self.configurar(self.usuario_a, regioes=[self.regiao])

        self.usuario_a.is_active = False
        self.usuario_a.save(update_fields=["is_active"])

        self.assertEqual(self.gerar(), 0)
        self.assertFalse(Notificacao.objects.exists())

    def test_ocorrencia_sem_regiao(self):
        self.ocorrencia.regiao = None
        self.ocorrencia.save(update_fields=["regiao"])

        self.configurar(self.usuario_a, todas_regioes=True)
        self.configurar(self.usuario_b, tipos=[self.tipo])

        self.assertEqual(self.gerar(), 1)
        self.assertEqual(self.destinatarios(), [self.usuario_b.pk])

    def test_sem_destinatarios(self):
        self.assertEqual(self.gerar(), 0)
        self.assertFalse(Notificacao.objects.exists())
        self.assertFalse(PreferenciaNotificacao.objects.exists())

    def test_geracao_repetida_nao_duplica_notificacoes(self):
        self.configurar(self.usuario_a, tipos=[self.tipo])

        self.assertEqual(self.gerar(), 1)
        self.assertEqual(self.gerar(), 0)
        self.assertEqual(Notificacao.objects.count(), 1)

    def test_geracao_repetida_com_novo_destinatario(self):
        self.configurar(self.usuario_a, tipos=[self.tipo])
        self.gerar()

        self.configurar(self.usuario_b, tipos=[self.tipo])

        self.assertEqual(self.gerar(), 1)
        self.assertCountEqual(
            self.destinatarios(),
            [self.usuario_a.pk, self.usuario_b.pk],
        )
