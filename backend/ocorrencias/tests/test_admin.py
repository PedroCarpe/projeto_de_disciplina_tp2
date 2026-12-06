from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia


class OcorrenciaAdminTests(TestCase):
    def setUp(self) -> None:
        self.admin = User.objects.create_superuser(
            username="admin@exemplo.com",
            email="admin@exemplo.com",
            password="senhaSegura123",
        )
        self.ocorrencia = Ocorrencia.objects.create(
            tipo=Ocorrencia.Tipo.BURACO,
            usuario=self.admin,
            descricao="Buraco na rua",
        )
        self.client.force_login(self.admin)

    def test_status_pode_ser_alterado_pela_tela_de_edicao(self) -> None:
        url = reverse(
            "admin:ocorrencias_ocorrencia_change",
            args=[self.ocorrencia.pk],
        )

        resposta = self.client.get(url)

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, 'name="status"')
        self.assertContains(resposta, "Em andamento")
        for campo in ("tipo", "usuario", "regiao", "descricao", "localizacao"):
            with self.subTest(campo=campo):
                self.assertNotContains(resposta, f'name="{campo}"')
        self.assertContains(resposta, "Enviar alerta")
        self.assertContains(resposta, 'aria-disabled="true"')

        resposta = self.client.post(
            url,
            {
                "status": Ocorrencia.Status.EM_ANDAMENTO,
                "tipo": Ocorrencia.Tipo.LIXO,
                "usuario": "",
                "descricao": "Alteração não permitida",
                "_save": "Salvar",
            },
        )

        self.assertEqual(resposta.status_code, 302)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, Ocorrencia.Status.EM_ANDAMENTO)
        self.assertEqual(self.ocorrencia.tipo, Ocorrencia.Tipo.BURACO)
        self.assertEqual(self.ocorrencia.usuario, self.admin)
        self.assertEqual(self.ocorrencia.descricao, "Buraco na rua")

    def test_novas_ocorrencias_comecam_com_status_aberto(self) -> None:
        self.assertEqual(self.ocorrencia.status, Ocorrencia.Status.ABERTO)

    def test_admin_nao_pode_criar_ou_excluir_ocorrencias(self) -> None:
        self.assertEqual(
            self.client.get(reverse("admin:ocorrencias_ocorrencia_add")).status_code,
            403,
        )
        resposta = self.client.get(
            reverse(
                "admin:ocorrencias_ocorrencia_delete",
                args=[self.ocorrencia.pk],
            )
        )
        self.assertEqual(resposta.status_code, 403)
