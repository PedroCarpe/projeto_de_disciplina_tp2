import json

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import TestCase

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao
from usuarios.models import (
    PreferenciaNotificacao,
    TipoPreferencia,
)


User = get_user_model()


class PreferenciaNotificacaoViewTest(TestCase):

    URL = "/notificacoes/preferencias/"

    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(
            username="usuario_teste",
            password="senha123",
        )

        cls.outro_usuario = User.objects.create_user(
            username="outro_usuario",
            password="senha123",
        )

        cls.tipo_buraco = TipoPreferencia.objects.get(
            codigo=Ocorrencia.Tipo.BURACO.value,
        )

        cls.tipo_lixo = TipoPreferencia.objects.get(
            codigo=Ocorrencia.Tipo.LIXO.value,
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

    def setUp(self):
        self.client.force_login(self.usuario)

    def dados_preferencia(self, **alteracoes):
        dados = {
            "tipos": ["buraco", "lixo"],
            "regioes": [
                self.regiao_a.pk,
                self.regiao_b.pk,
            ],
            "todas_regioes": False,
            "notificar_status": True,
            "notificar_tipos": True,
            "notificar_regioes": True,
        }

        dados.update(alteracoes)

        return dados

    def enviar_preferencias(self, dados):
        return self.client.post(
            self.URL,
            data=json.dumps(dados),
            content_type="application/json",
        )

    def criar_preferencia(self):
        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.usuario,
        )

        preferencia.tipos.add(self.tipo_buraco)
        preferencia.regioes.add(self.regiao_a)

        return preferencia

    def test_consultar_preferencias_primeiro_acesso(self):
        """PRE-V01: Criar preferências no primeiro acesso."""

        self.assertFalse(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).exists()
        )

        resposta = self.client.get(self.URL)

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(
            resposta.json(),
            {
                "tipos": [],
                "regioes": [],
                "todas_regioes": False,
                "notificar_status": True,
                "notificar_tipos": True,
                "notificar_regioes": True,
            },
        )

        self.assertTrue(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).exists()
        )

    def test_consultar_preferencias_existentes(self):
        """PRE-V02: Consultar configurações existentes."""

        preferencia = self.criar_preferencia()

        preferencia.notificar_status = False
        preferencia.save()

        resposta = self.client.get(self.URL)

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()

        self.assertEqual(dados["tipos"], ["buraco"])
        self.assertEqual(
            dados["regioes"],
            [self.regiao_a.pk],
        )

        self.assertFalse(dados["notificar_status"])

    def test_consulta_nao_duplica_preferencias(self):
        """PRE-V03: Consultas repetidas não duplicam registros."""

        for _ in range(3):
            resposta = self.client.get(self.URL)
            self.assertEqual(resposta.status_code, 200)

        self.assertEqual(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).count(),
            1,
        )

    def test_atualizar_preferencias(self):
        """PRE-V04: Atualizar e persistir configurações."""

        dados = self.dados_preferencia(
            notificar_status=False,
        )

        resposta = self.enviar_preferencias(dados)

        self.assertEqual(resposta.status_code, 200)

        preferencia = PreferenciaNotificacao.objects.get(
            usuario=self.usuario,
        )

        self.assertFalse(preferencia.notificar_status)

        self.assertCountEqual(
            preferencia.tipos.values_list(
                "codigo", flat=True,
            ),
            ["buraco", "lixo"],
        )

        self.assertCountEqual(
            preferencia.regioes.values_list(
                "pk", flat=True,
            ),
            [self.regiao_a.pk, self.regiao_b.pk],
        )

    def test_substituir_tipos(self):
        """PRE-V05: Substituir tipos anteriormente selecionados."""

        preferencia = self.criar_preferencia()

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                tipos=["lixo"],
            ),
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertCountEqual(
            preferencia.tipos.values_list(
                "codigo", flat=True,
            ),
            ["lixo"],
        )

    def test_substituir_regioes(self):
        """PRE-V06: Substituir regiões anteriormente selecionadas."""

        preferencia = self.criar_preferencia()

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                regioes=[self.regiao_b.pk],
            ),
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertCountEqual(
            preferencia.regioes.values_list(
                "pk", flat=True,
            ),
            [self.regiao_b.pk],
        )

    def test_remover_todas_selecoes(self):
        """PRE-V07: Permitir listas de seleção vazias."""

        preferencia = self.criar_preferencia()

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                tipos=[],
                regioes=[],
            ),
        )

        self.assertEqual(resposta.status_code, 200)

        self.assertEqual(preferencia.tipos.count(), 0)
        self.assertEqual(preferencia.regioes.count(), 0)

    def test_habilitar_todas_regioes(self):
        """PRE-V08: Habilitar todas as regiões."""

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                todas_regioes=True,
                regioes=[],
            ),
        )

        self.assertEqual(resposta.status_code, 200)

        preferencia = PreferenciaNotificacao.objects.get(
            usuario=self.usuario,
        )

        self.assertTrue(preferencia.todas_regioes)

    def test_desabilitar_todos_alertas(self):
        """PRE-V09: Desabilitar todos os alertas."""

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                notificar_status=False,
                notificar_tipos=False,
                notificar_regioes=False,
            ),
        )

        self.assertEqual(resposta.status_code, 200)

        preferencia = PreferenciaNotificacao.objects.get(
            usuario=self.usuario,
        )

        self.assertFalse(preferencia.notificar_status)
        self.assertFalse(preferencia.notificar_tipos)
        self.assertFalse(preferencia.notificar_regioes)

    def test_tipo_inexistente(self):
        """PRE-V10: Rejeitar tipo inexistente."""

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                tipos=["tipo_inexistente"],
            ),
        )

        self.assertEqual(resposta.status_code, 400)

    def test_regiao_inexistente(self):
        """PRE-V11: Rejeitar região inexistente."""

        maior_id = Regiao.objects.order_by(
            "-pk",
        ).first().pk

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                regioes=[maior_id + 1],
            ),
        )

        self.assertEqual(resposta.status_code, 400)

    def test_json_invalido(self):
        """PRE-V12: Rejeitar JSON malformado."""

        resposta = self.client.post(
            self.URL,
            data='{"tipos":',
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 400)

    def test_booleanos_invalidos(self):
        """PRE-V13: Rejeitar valores que não são booleanos."""

        campos = [
            "todas_regioes",
            "notificar_status",
            "notificar_tipos",
            "notificar_regioes",
        ]

        for campo in campos:
            for valor in ["true", 1, None]:
                with self.subTest(campo=campo, valor=valor):
                    resposta = self.enviar_preferencias(
                        self.dados_preferencia(
                            **{campo: valor},
                        ),
                    )

                    self.assertEqual(
                        resposta.status_code,
                        400,
                    )

    def test_consultar_sem_autenticacao(self):
        """PRE-V14: Exigir autenticação para consulta."""

        self.client.logout()

        resposta = self.client.get(self.URL)

        self.assertEqual(resposta.status_code, 302)

    def test_atualizar_sem_autenticacao(self):
        """PRE-V15: Exigir autenticação para atualização."""

        self.client.logout()

        resposta = self.enviar_preferencias(
            self.dados_preferencia(),
        )

        self.assertEqual(resposta.status_code, 302)

        self.assertFalse(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario,
            ).exists()
        )

    def test_independencia_entre_usuarios(self):
        """PRE-V16: Não modificar preferências de outro usuário."""

        outra_preferencia = (
            PreferenciaNotificacao.objects.create(
                usuario=self.outro_usuario,
                notificar_status=True,
            )
        )

        outra_preferencia.tipos.add(self.tipo_buraco)
        outra_preferencia.regioes.add(self.regiao_a)

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                tipos=["lixo"],
                regioes=[self.regiao_b.pk],
                notificar_status=False,
            ),
        )

        self.assertEqual(resposta.status_code, 200)

        outra_preferencia.refresh_from_db()

        self.assertTrue(
            outra_preferencia.notificar_status,
        )

        self.assertCountEqual(
            outra_preferencia.tipos.values_list(
                "codigo", flat=True,
            ),
            ["buraco"],
        )

        self.assertCountEqual(
            outra_preferencia.regioes.values_list(
                "pk", flat=True,
            ),
            [self.regiao_a.pk],
        )

        resposta = self.client.get(self.URL)

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            resposta.json()["tipos"],
            ["lixo"],
        )

    def test_requisicao_invalida_preserva_preferencias(self):
        """PRE-V17: Não realizar alterações parciais."""

        preferencia = self.criar_preferencia()

        resposta = self.enviar_preferencias(
            self.dados_preferencia(
                tipos=["tipo_inexistente"],
                regioes=[self.regiao_b.pk],
                notificar_status=False,
            ),
        )

        self.assertEqual(resposta.status_code, 400)

        preferencia.refresh_from_db()

        self.assertTrue(preferencia.notificar_status)

        self.assertCountEqual(
            preferencia.tipos.values_list(
                "codigo", flat=True,
            ),
            ["buraco"],
        )

        self.assertCountEqual(
            preferencia.regioes.values_list(
                "pk", flat=True,
            ),
            [self.regiao_a.pk],
        )

    def test_metodo_nao_permitido(self):
        """PRE-V18: Rejeitar métodos HTTP não suportados."""

        resposta = self.client.delete(self.URL)

        self.assertEqual(resposta.status_code, 405)