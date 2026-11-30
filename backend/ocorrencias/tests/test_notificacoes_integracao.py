from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao
from usuarios.models import (
    FavoritoOcorrencia,
    Notificacao,
    PreferenciaNotificacao,
    TipoPreferencia,
)

User = get_user_model()


class RegistrarOcorrenciaNotificacoesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.autor = User.objects.create_user(username="autor")
        cls.destinatario = User.objects.create_user(username="destinatario")

        poligono = Polygon.from_bbox((-48.0, -16.0, -47.9, -15.9))
        poligono.srid = 4326

        cls.regiao = Regiao.objects.create(
            codigo="INT_NOT_A",
            nome="Região de teste",
            limite=MultiPolygon(poligono, srid=4326),
        )

        cls.tipo = TipoPreferencia.objects.get(codigo=Ocorrencia.Tipo.BURACO)

        cls.preferencia = PreferenciaNotificacao.objects.create(
            usuario=cls.destinatario
        )

    def setUp(self):
        self.client.force_login(self.autor)
        self.url = reverse("registrar_ocorrencia")

        self.dados = {
            "tipo": Ocorrencia.Tipo.BURACO,
            "descricao": "Buraco na via.",
            "latitude": "-15.950000",
            "longitude": "-47.950000",
        }

    def test_notificar_por_tipo(self):
        self.preferencia.tipos.add(self.tipo)

        resposta = self.client.post(self.url, self.dados)

        self.assertEqual(resposta.status_code, 302)

        notificacao = Notificacao.objects.get()
        self.assertEqual(notificacao.usuario, self.destinatario)
        self.assertEqual(notificacao.ocorrencia, Ocorrencia.objects.get())
        self.assertEqual(notificacao.tipo, Notificacao.Tipo.NOVA_OCORRENCIA)

    def test_notificar_por_regiao(self):
        self.preferencia.regioes.add(self.regiao)

        resposta = self.client.post(self.url, self.dados)

        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(Ocorrencia.objects.get().regiao, self.regiao)
        self.assertEqual(Notificacao.objects.get().usuario, self.destinatario)

    def test_nao_duplicar_notificacoes(self):
        self.preferencia.tipos.add(self.tipo)
        self.preferencia.regioes.add(self.regiao)

        self.client.post(self.url, self.dados)

        self.assertEqual(Notificacao.objects.count(), 1)

    def test_registro_invalido(self):
        self.preferencia.regioes.add(self.regiao)
        self.dados["tipo"] = "invalido"

        resposta = self.client.post(self.url, self.dados)

        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Ocorrencia.objects.exists())
        self.assertFalse(Notificacao.objects.exists())

    def test_usuario_nao_autenticado(self):
        self.preferencia.tipos.add(self.tipo)
        self.client.logout()

        resposta = self.client.post(self.url, self.dados)

        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(Ocorrencia.objects.exists())
        self.assertFalse(Notificacao.objects.exists())

    def test_registro_sem_destinatarios(self):
        resposta = self.client.post(self.url, self.dados)

        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(Ocorrencia.objects.count(), 1)
        self.assertFalse(Notificacao.objects.exists())

    def test_falha_notificacao_desfaz_registro(self):
        def simular_falha(ocorrencia):
            Notificacao.objects.create(
                usuario=self.destinatario,
                ocorrencia=ocorrencia,
                tipo=Notificacao.Tipo.NOVA_OCORRENCIA,
                mensagem="Notificação parcial.",
            )
            raise RuntimeError("Falha simulada")

        with patch(
            "ocorrencias.views.notificar_nova_ocorrencia",
            side_effect=simular_falha,
            create=True,
        ):
            with self.assertRaisesRegex(RuntimeError, "Falha simulada"):
                self.client.post(self.url, self.dados)

        self.assertFalse(Ocorrencia.objects.exists())
        self.assertFalse(Notificacao.objects.exists())


class AlterarStatusNotificacoesTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username="admin")
        cls.autor = User.objects.create_user(username="autor")
        cls.seguidor = User.objects.create_user(username="seguidor")

        cls.ocorrencia = Ocorrencia.objects.create(
            usuario=cls.autor,
            tipo=Ocorrencia.Tipo.BURACO,
        )

        FavoritoOcorrencia.objects.create(
            usuario=cls.seguidor,
            ocorrencia=cls.ocorrencia,
        )

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse(
            "admin:ocorrencias_ocorrencia_change",
            args=[self.ocorrencia.pk],
        )

    def alterar_status(self, status=Ocorrencia.Status.EM_ANDAMENTO):
        return self.client.post(self.url, {"status": status, "_save": "Salvar"})

    def test_alteracao_notifica_autor_e_seguidor(self):
        resposta = self.alterar_status()

        self.assertEqual(resposta.status_code, 302)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, Ocorrencia.Status.EM_ANDAMENTO)

        notificacoes = Notificacao.objects.filter(
            ocorrencia=self.ocorrencia,
            tipo=Notificacao.Tipo.STATUS,
        )

        self.assertCountEqual(
            notificacoes.values_list("usuario_id", flat=True),
            [self.autor.pk, self.seguidor.pk],
        )

    def test_status_inalterado(self):
        resposta = self.alterar_status(Ocorrencia.Status.ABERTO)

        self.assertEqual(resposta.status_code, 302)
        self.assertFalse(Notificacao.objects.exists())

    def test_status_invalido(self):
        resposta = self.alterar_status("invalido")

        self.assertEqual(resposta.status_code, 200)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, Ocorrencia.Status.ABERTO)
        self.assertFalse(Notificacao.objects.exists())

    def test_usuario_sem_permissao(self):
        self.client.force_login(self.autor)

        resposta = self.alterar_status()

        self.assertEqual(resposta.status_code, 302)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, Ocorrencia.Status.ABERTO)
        self.assertFalse(Notificacao.objects.exists())

    def test_falha_notificacao_desfaz_alteracao(self):
        def simular_falha(ocorrencia, status_anterior):
            Notificacao.objects.create(
                usuario=self.autor,
                ocorrencia=ocorrencia,
                tipo=Notificacao.Tipo.STATUS,
                mensagem="Notificação parcial.",
            )
            raise RuntimeError("Falha simulada")

        with patch(
            "ocorrencias.admin.notificar_alteracao_status",
            side_effect=simular_falha,
            create=True,
        ):
            with self.assertRaisesRegex(RuntimeError, "Falha simulada"):
                self.alterar_status()

        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, Ocorrencia.Status.ABERTO)
        self.assertFalse(Notificacao.objects.exists())
