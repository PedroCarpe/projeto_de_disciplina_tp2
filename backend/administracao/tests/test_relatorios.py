from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia

DIA_10 = datetime(2026, 11, 10, 12, tzinfo=timezone.utc)
DIA_20 = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
PERIODO = {"relatorio_inicio": "2026-11-15", "relatorio_fim": "2026-11-25"}


class RelatorioTests(TestCase):
    def setUp(self) -> None:
        self.admin = User.objects.create_user(
            username="admin@exemplo.com", password="senha123", is_staff=True
        )
        antigo = User.objects.create_user(
            username="antigo@exemplo.com", password="senha123"
        )
        novo = User.objects.create_user(
            username="novo@exemplo.com", password="senha123"
        )
        User.objects.filter(pk__in=[self.admin.pk, antigo.pk]).update(
            date_joined=DIA_10
        )
        User.objects.filter(pk=novo.pk).update(date_joined=DIA_20, last_login=DIA_20)
        for criada, status in (
            (DIA_10, "resolvido"),
            (DIA_20, "resolvido"),
            (DIA_20, "aberto"),
        ):
            ocorrencia = Ocorrencia.objects.create(
                tipo="buraco", status=status, usuario=antigo
            )
            Ocorrencia.objects.filter(pk=ocorrencia.pk).update(criada_em=criada)
        self.client.force_login(self.admin)

    def test_sem_periodo_considera_todos_os_registros(self) -> None:
        resposta = self.client.get(reverse("administracao:painel"))
        relatorio = resposta.context["relatorio"]

        self.assertEqual(relatorio["ocorrencias"], 3)
        self.assertEqual(relatorio["resolvidas"], 2)
        self.assertEqual(relatorio["taxa_resolucao"], 67)
        self.assertEqual(relatorio["novos_cadastros"], 3)

    def test_periodo_filtra_os_indicadores(self) -> None:
        resposta = self.client.get(reverse("administracao:painel"), PERIODO)
        relatorio = resposta.context["relatorio"]

        self.assertEqual(relatorio["ocorrencias"], 2)
        self.assertEqual(relatorio["resolvidas"], 1)
        self.assertEqual(relatorio["taxa_resolucao"], 50)
        self.assertEqual(relatorio["novos_cadastros"], 1)
        self.assertEqual(relatorio["acessaram"], 1)

    def test_periodo_invertido_mostra_erro_e_ignora_filtro(self) -> None:
        resposta = self.client.get(
            reverse("administracao:painel"),
            {"relatorio_inicio": "2026-11-25", "relatorio_fim": "2026-11-15"},
        )

        self.assertContains(resposta, "A data inicial deve ser anterior à final.")
        self.assertEqual(resposta.context["relatorio"]["ocorrencias"], 3)

    def test_tela_tem_formulario_e_novos_indicadores(self) -> None:
        resposta = self.client.get(reverse("administracao:painel"))

        for trecho in (
            'name="relatorio_inicio"',
            'name="relatorio_fim"',
            "Novos cadastros",
            "Usuários que acessaram",
            "Taxa de resolução",
            "Baixar CSV",
        ):
            with self.subTest(trecho=trecho):
                self.assertContains(resposta, trecho)

    def test_exporta_relatorio_do_periodo_em_csv(self) -> None:
        resposta = self.client.get(
            reverse("administracao:painel"), {**PERIODO, "formato": "csv"}
        )

        self.assertTrue(resposta["Content-Type"].startswith("text/csv"))
        self.assertIn("attachment", resposta["Content-Disposition"])
        conteudo = resposta.content.decode("utf-8-sig")
        self.assertIn("Ocorrências no período,2", conteudo)
        self.assertIn("Taxa de resolução (%),50", conteudo)

    def test_usuario_comum_nao_exporta(self) -> None:
        comum = User.objects.get(username="novo@exemplo.com")
        self.client.force_login(comum)

        resposta = self.client.get(reverse("administracao:painel"), {"formato": "csv"})

        self.assertEqual(resposta.status_code, 403)
