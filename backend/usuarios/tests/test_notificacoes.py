import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from ocorrencias.models import Ocorrencia
from regioes.models import Regiao

URL_NOTIFICACOES = reverse("notificacoes")


class AcessoTests(TestCase):
    def test_visitante_e_encaminhado_para_login_com_next(self) -> None:
        resposta = self.client.get(URL_NOTIFICACOES)

        self.assertEqual(resposta.status_code, 302)
        destino = urlparse(resposta.url)
        self.assertEqual(destino.path, reverse("login"))
        self.assertEqual(parse_qs(destino.query).get("next"), [URL_NOTIFICACOES])

    def test_usuario_comum_pode_acessar_sem_is_staff(self) -> None:
        usuario = User.objects.create_user(
            username="comum@exemplo.com",
            email="comum@exemplo.com",
            password="senha123",
        )
        self.assertFalse(usuario.is_staff)
        self.client.force_login(usuario)

        resposta = self.client.get(URL_NOTIFICACOES)

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "base.html")
        self.assertTemplateUsed(resposta, "usuarios/notificacoes.html")


class EstruturaTests(TestCase):
    def setUp(self) -> None:
        usuario = User.objects.create_user(
            username="comum@exemplo.com",
            email="comum@exemplo.com",
            password="senha123",
        )
        self.client.force_login(usuario)
        self.resposta = self.client.get(URL_NOTIFICACOES)
        self.html = self.resposta.content.decode()

    def test_painel_tem_tres_abas_acessiveis(self) -> None:
        self.assertIn('role="tablist"', self.html)

        for aba in ("notificacoes", "favoritos", "preferencias"):
            with self.subTest(aba=aba):
                self.assertIn(f'data-notificacao-aba="{aba}"', self.html)
                self.assertIn(f'aria-controls="painel-{aba}"', self.html)
                self.assertIn(f'id="aba-{aba}"', self.html)

        self.assertRegex(
            self.html,
            r'data-notificacao-aba="notificacoes"[^>]*aria-selected="true"',
        )
        for aba in ("favoritos", "preferencias"):
            with self.subTest(aba=aba):
                self.assertRegex(
                    self.html,
                    rf'data-notificacao-aba="{aba}"[^>]*aria-selected="false"',
                )

    def test_painel_renderiza_includes_das_tres_abas(self) -> None:
        includes = {
            "notificacoes": "alertas",
            "favoritos": "favoritos",
            "preferencias": "preferencias",
        }
        for aba, include in includes.items():
            with self.subTest(aba=aba):
                self.assertTemplateUsed(
                    self.resposta, f"usuarios/includes/{include}.html"
                )
                self.assertIn(f'id="painel-{aba}"', self.html)
                self.assertIn(f'data-notificacao-painel="{aba}"', self.html)

    def test_apenas_aba_inicial_visivel(self) -> None:
        self.assertNotRegex(self.html, r'id="painel-notificacoes"[^>]*\bhidden\b')
        for aba in ("favoritos", "preferencias"):
            with self.subTest(aba=aba):
                self.assertRegex(self.html, rf'id="painel-{aba}"[^>]*\bhidden\b')

    def test_painel_reaproveita_identidade_e_carrega_script(self) -> None:
        self.assertTemplateUsed(self.resposta, "includes/logo.html")
        self.assertContains(self.resposta, "Nossa Rua.")
        self.assertContains(self.resposta, "static/js/notificacoes.js")
        self.assertContains(self.resposta, "defer")
        self.assertNotContains(self.resposta, "leaflet")
        self.assertNotContains(self.resposta, 'href="#"')

    def test_alertas_aparece_como_secao_ativa(self) -> None:
        self.assertContains(self.resposta, "Alertas")
        self.assertContains(self.resposta, 'aria-current="page"')

    def test_painel_nao_expõe_detalhes_de_desenvolvimento(self) -> None:
        for trecho in (
            "Integração pendente",
            "Integrações pendentes",
            "integração com o backend",
            "integração estiver disponível",
            "serão salvas pelo backend",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotContains(self.resposta, trecho)


class ConteudoDasAbasTests(TestCase):
    def setUp(self) -> None:
        usuario = User.objects.create_user(
            username="comum@exemplo.com",
            email="comum@exemplo.com",
            password="senha123",
        )
        limite = MultiPolygon(
            Polygon(((-48, -16), (-47, -16), (-47, -15), (-48, -15), (-48, -16))),
            srid=4326,
        )
        self.regiao = Regiao.objects.create(
            codigo="RA-TESTE", nome="Região Teste", limite=limite
        )
        self.client.force_login(usuario)
        self.resposta = self.client.get(URL_NOTIFICACOES)
        self.html = self.resposta.content.decode()

    def painel(self, nome: str) -> str:
        trecho = re.search(
            rf'id="painel-{nome}".*?</section>', self.html, re.DOTALL
        )
        self.assertIsNotNone(trecho)
        return trecho.group(0)

    def test_alertas_tem_estado_vazio_e_acoes(self) -> None:
        for texto in (
            "Você ainda não possui notificações",
            "Acompanhe ocorrências no mapa",
            "Marcar todas como lidas",
            "Atualizações de ocorrências acompanhadas",
            "data-alertas-lista",
            "data-alertas-status",
        ):
            with self.subTest(texto=texto):
                self.assertContains(self.resposta, texto)
        self.assertNotContains(self.resposta, "integração com o backend")
        alertas = self.painel("notificacoes")
        self.assertNotIn('disabled aria-disabled="true"', alertas)
        self.assertNotIn("histórico de leitura ainda não é salvo", alertas)
        self.assertIn("data-alertas-marcar-todas", alertas)

    def test_favoritos_tem_estado_vazio_e_link_para_o_mapa(self) -> None:
        self.assertContains(self.resposta, "Nenhuma ocorrência favoritada")
        self.assertContains(
            self.resposta,
            "Selecione ocorrências diretamente no mapa para acompanhar.",
        )
        favoritos = self.painel("favoritos")
        self.assertIn(f'href="{reverse("mapa")}"', favoritos)
        self.assertNotIn('disabled aria-disabled="true"', favoritos)
        self.assertIn("data-favoritos-status", favoritos)
        self.assertNotContains(self.resposta, "integração estiver disponível")

    def test_preferencias_tem_tres_secoes_e_botoes_acessiveis(self) -> None:
        preferencias = self.painel("preferencias")
        for texto in (
            "Tipos de ocorrências",
            "Regiões de interesse",
            "Preferências de alertas",
            "Selecionar todos",
            "Desmarcar todos",
            "Todas as regiões",
            "Atualizações de status de ocorrências acompanhadas",
            "Novas ocorrências dos tipos selecionados",
            "Novas ocorrências nas regiões de interesse",
            "Salvar preferências",
            "data-preferencias-form",
            "data-preferencias-status",
            'name="tipos"',
            'name="regioes"',
            'name="alertas"',
            'name="todas_regioes"',
        ):
            with self.subTest(texto=texto):
                self.assertIn(texto, preferencias)
        self.assertNotIn("disabled", preferencias)
        self.assertNotIn("preferências ainda não são salvas", preferencias)
        self.assertRegex(preferencias, r'data-preferencias-salvar class=')

    def test_preferencias_usam_tipos_e_regioes_reais(self) -> None:
        preferencias = self.painel("preferencias")
        self.assertEqual(
            list(self.resposta.context["tipos"]), list(Ocorrencia.Tipo.choices)
        )
        for valor, rotulo in Ocorrencia.Tipo.choices:
            with self.subTest(tipo=valor):
                self.assertIn(f'value="{valor}"', preferencias)
                self.assertIn(rotulo, preferencias)
        self.assertIn('value="arvore"', preferencias)
        self.assertIn("Árvore", preferencias)
        self.assertIn(f'value="{self.regiao.pk}"', preferencias)
        self.assertIn("Região Teste", preferencias)

    def test_preferencias_nao_simula_salvamento(self) -> None:
        preferencias = self.painel("preferencias")
        self.assertNotIn("action=", preferencias)
        self.assertNotIn("localStorage", preferencias)
        self.assertNotIn("salvo com sucesso", preferencias)
        self.assertNotIn("serão salvas pelo backend", preferencias)

    def test_includes_renderizam_cartoes_para_dados_reais(self) -> None:
        base = (
            Path(__file__).resolve().parents[1]
            / "templates"
            / "usuarios"
            / "includes"
        )
        alertas = (base / "alertas.html").read_text(encoding="utf-8")
        favoritos = (base / "favoritos.html").read_text(encoding="utf-8")

        for trecho in (
            "data-notificacao-titulo",
            "data-notificacao-tipo",
            "data-notificacao-descricao",
            "data-notificacao-regiao",
            "data-notificacao-data",
            "data-notificacao-indicador",
            "data-notificacao-acao=\"marcar-lida\"",
            "data-notificacao-ver",
            "data-ocorrencia-id=",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, alertas)

        for trecho in (
            "data-favorito-titulo",
            "data-favorito-tipo",
            "data-favorito-local",
            "data-favorito-status",
            "data-favorito-data",
            "data-favorito-ver",
            "data-favorito-acao=\"deixar\"",
            "data-ocorrencia-id=",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, favoritos)


class NotificacoesJsTests(SimpleTestCase):
    caminho_js = (
        Path(__file__).resolve().parents[2] / "static" / "js" / "notificacoes.js"
    )

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.js = cls.caminho_js.read_text(encoding="utf-8")

    def test_alternancia_abas_com_aria_e_teclado(self) -> None:
        for trecho in (
            "data-notificacao-aba",
            'role="tab"',
            "aria-selected",
            "hidden",
            "tabIndex",
            'addEventListener("click"',
            'addEventListener("keydown"',
            "ArrowRight",
            "ArrowLeft",
            "Home",
            "End",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_estado_visual_das_abas_e_alternado(self) -> None:
        for trecho in (
            'classList.toggle("bg-verde-escuro", ativa)',
            'classList.toggle("text-white", ativa)',
            'classList.toggle("bg-white", !ativa)',
            'classList.toggle("text-verde-escuro", !ativa)',
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_interacao_e_apenas_visual(self) -> None:
        for trecho in (
            "fetch(",
            "XMLHttpRequest",
            "localStorage",
            "sessionStorage",
            "form.submit(",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)

    def test_script_nao_guarda_estados_de_persistencia(self) -> None:
        for trecho in (
            "atualizarCartao",
            "dataset.lida",
            "atualizarEstadoFavoritos",
            "cartao.remove()",
            "preferenciasEmSessao",
            "selecaoAtual",
            "apenas nesta sessão",
            "nenhuma preferência foi salva",
            "fetch(",
            "XMLHttpRequest",
            "localStorage",
            "sessionStorage",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)

    def test_selecao_de_tipos_e_apenas_visual(self) -> None:
        for trecho in (
            "data-preferencias-tipos",
            "data-preferencia-tipo",
            "campo.checked = marcar",
            "data-preferencia-todas-regioes",
            "data-preferencia-regiao",
            "data-preferencia-alerta",
            'addEventListener("click"',
            'addEventListener("change"',
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_acoes_pendentes_registram_solicitacoes(self) -> None:
        for trecho in (
            "acoesPendentes",
            "registrar(",
            "marcarTodasLidas",
            "marcarLida",
            "deixarAcompanhar",
            "salvarPreferencias",
            "data-alertas-marcar-todas",
            'data-favorito-acao="deixar"',
            "data-preferencias-form",
            "ocorrencia=",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

        for trecho in (
            "Salvo com sucesso",
            "Preferências salvas",
            "Notificação lida",
            "Acompanhamento encerrado",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)
