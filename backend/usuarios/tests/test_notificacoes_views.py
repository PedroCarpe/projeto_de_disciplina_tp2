from django.contrib.auth import get_user_model
from django.test import TestCase

from ocorrencias.models import Ocorrencia
from usuarios.models import Notificacao

User = get_user_model()


class NotificacoesViewTest(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(username="usuario")
        self.outro = User.objects.create_user(username="outro")

        self.ocorrencia = Ocorrencia.objects.create(
            usuario=self.usuario,
            tipo=Ocorrencia.Tipo.BURACO,
        )

        self.nao_lida = Notificacao.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
            tipo=Notificacao.Tipo.STATUS,
            mensagem="Status alterado.",
        )

        self.lida = Notificacao.objects.create(
            usuario=self.usuario,
            ocorrencia=self.ocorrencia,
            tipo=Notificacao.Tipo.STATUS,
            mensagem="Outra alteração.",
        )

        self.lida.marcar_como_lida()

        Notificacao.objects.create(
            usuario=self.outro,
            ocorrencia=self.ocorrencia,
            tipo=Notificacao.Tipo.STATUS,
            mensagem="Notificação de outro usuário.",
        )

        self.client.force_login(self.usuario)
        self.url = "/notificacoes/alertas/"

    def test_listar_notificacoes(self):
        resposta = self.client.get(self.url)

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()["notificacoes"]
        ids = [n["id"] for n in dados]

        self.assertEqual(ids, [self.lida.pk, self.nao_lida.pk])

    def test_filtrar_nao_lidas(self):
        resposta = self.client.get(self.url, {"lida": "false"})

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()["notificacoes"]
        self.assertEqual(len(dados), 1)
        self.assertEqual(dados[0]["id"], self.nao_lida.pk)

    def test_filtrar_lidas(self):
        resposta = self.client.get(self.url, {"lida": "true"})

        self.assertEqual(resposta.status_code, 200)

        dados = resposta.json()["notificacoes"]
        self.assertEqual(len(dados), 1)
        self.assertEqual(dados[0]["id"], self.lida.pk)

    def test_filtro_invalido(self):
        resposta = self.client.get(self.url, {"lida": "invalido"})
        self.assertEqual(resposta.status_code, 400)

    def test_usuario_nao_autenticado(self):
        self.client.logout()

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 302)

    def test_marcar_notificacao_ja_lida(self):
        data_anterior = self.lida.lida_em

        resposta = self.client.post(f"{self.url}{self.lida.pk}/ler/")

        self.lida.refresh_from_db()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(self.lida.lida_em, data_anterior)

    def test_marcar_notificacao_de_outro_usuario(self):
        notificacao = Notificacao.objects.get(usuario=self.outro)

        resposta = self.client.post(f"{self.url}{notificacao.pk}/ler/")

        notificacao.refresh_from_db()

        self.assertEqual(resposta.status_code, 404)
        self.assertFalse(notificacao.lida)

    def test_marcar_todas_como_lidas(self):
        resposta = self.client.post(f"{self.url}ler-todas/")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["marcadas"], 1)

        self.assertFalse(
            Notificacao.objects.filter(
                usuario=self.usuario,
                lida=False,
            ).exists()
        )

        self.assertTrue(
            Notificacao.objects.filter(
                usuario=self.outro,
                lida=False,
            ).exists()
        )

    def test_leitura_sem_autenticacao(self):
        self.client.logout()

        for url in (
            f"{self.url}{self.nao_lida.pk}/ler/",
            f"{self.url}ler-todas/",
        ):
            resposta = self.client.post(url)
            self.assertEqual(resposta.status_code, 302)

    def test_contagem_apos_leitura(self):
        self.nao_lida.marcar_como_lida()

        resposta = self.client.get(f"{self.url}contagem/")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["nao_lidas"], 0)

    def test_contagem_sem_autenticacao(self):
        self.client.logout()

        resposta = self.client.get(f"{self.url}contagem/")

        self.assertEqual(resposta.status_code, 302)

    def test_contagem_nao_permite_post(self):
        resposta = self.client.post(f"{self.url}contagem/")

        self.assertEqual(resposta.status_code, 405)
