from django.contrib.auth import get_user_model
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import TestCase

from regioes.models import Regiao
from usuarios.models import PreferenciaNotificacao, TipoPreferencia

User = get_user_model()


class PreferenciaNotificacaoViewTest(TestCase):
    URL = "/notificacoes/preferencias/"

    @classmethod
    def setUpTestData(cls):
        cls.usuario = User.objects.create_user(username="usuario")
        cls.outro_usuario = User.objects.create_user(username="outro")

        cls.tipo_buraco = TipoPreferencia.objects.get(codigo="buraco")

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
        self.client.force_login(self.usuario)

    def dados_preferencia(self, **alteracoes):
        dados = {
            "tipos": ["buraco", "lixo"],
            "regioes": [self.regiao_a.pk, self.regiao_b.pk],
            "todas_regioes": False,
            "notificar_status": True,
            "notificar_tipos": True,
            "notificar_regioes": True,
        }
        dados.update(alteracoes)
        return dados

    def enviar(self, **alteracoes):
        return self.client.post(
            self.URL,
            self.dados_preferencia(**alteracoes),
            content_type="application/json",
        )

    def test_primeiro_acesso(self):
        resposta = self.client.get(self.URL)

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            resposta.json(),
            self.dados_preferencia(tipos=[], regioes=[]),
        )

        self.client.get(self.URL)
        self.assertEqual(
            PreferenciaNotificacao.objects.filter(
                usuario=self.usuario
            ).count(),
            1,
        )

    def test_salvar_e_consultar_preferencias(self):
        dados = self.dados_preferencia(notificar_status=False)

        self.assertEqual(self.enviar(notificar_status=False).status_code, 200)
        self.assertEqual(self.client.get(self.URL).json(), dados)

    def test_substituir_e_limpar_selecoes(self):
        self.enviar()

        resposta = self.enviar(
            tipos=["lixo"],
            regioes=[self.regiao_b.pk],
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["tipos"], ["lixo"])
        self.assertEqual(resposta.json()["regioes"], [self.regiao_b.pk])

        self.assertEqual(self.enviar(tipos=[], regioes=[]).status_code, 200)

        dados = self.client.get(self.URL).json()
        self.assertEqual(dados["tipos"], [])
        self.assertEqual(dados["regioes"], [])

    def test_configurar_alertas(self):
        dados = {
            "todas_regioes": True,
            "notificar_status": False,
            "notificar_tipos": False,
            "notificar_regioes": False,
        }

        self.assertEqual(self.enviar(**dados).status_code, 200)
        self.assertEqual(
            self.client.get(self.URL).json(),
            self.dados_preferencia(**dados),
        )

    def test_rejeitar_dados_invalidos(self):
        self.enviar()

        dados_anteriores = self.client.get(self.URL).json()

        for dados in (
            {"tipos": ["inexistente"]},
            {"regioes": [-1]},
            {"notificar_status": "true"},
            {"notificar_tipos": 1},
            {"notificar_regioes": None},
            {"todas_regioes": "false"},
        ):
            with self.subTest(dados=dados):
                self.assertEqual(self.enviar(**dados).status_code, 400)

        resposta = self.client.post(
            self.URL,
            '{"tipos":',
            content_type="application/json",
        )

        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.client.get(self.URL).json(), dados_anteriores)

    def test_exigir_autenticacao(self):
        self.client.logout()

        self.assertEqual(self.client.get(self.URL).status_code, 302)
        self.assertEqual(self.enviar().status_code, 302)
        self.assertFalse(PreferenciaNotificacao.objects.exists())

    def test_independencia_entre_usuarios(self):
        preferencia = PreferenciaNotificacao.objects.create(
            usuario=self.outro_usuario
        )
        preferencia.tipos.add(self.tipo_buraco)
        preferencia.regioes.add(self.regiao_a)

        self.assertEqual(
            self.enviar(tipos=["lixo"], notificar_status=False).status_code,
            200,
        )

        preferencia.refresh_from_db()

        self.assertTrue(preferencia.notificar_status)
        self.assertEqual(list(preferencia.tipos.all()), [self.tipo_buraco])
        self.assertEqual(list(preferencia.regioes.all()), [self.regiao_a])

    def test_metodo_nao_permitido(self):
        self.assertEqual(self.client.delete(self.URL).status_code, 405)
