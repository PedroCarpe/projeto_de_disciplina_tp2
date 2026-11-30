import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from ocorrencias.models import HistoricoStatusOcorrencia, Ocorrencia

URL_PERFIL = reverse("perfil")


class AcessoPerfilTests(TestCase):
    def test_visitante_e_encaminhado_para_login_com_next(self) -> None:
        resposta = self.client.get(URL_PERFIL)

        self.assertEqual(resposta.status_code, 302)
        destino = urlparse(resposta.url)
        self.assertEqual(destino.path, reverse("login"))
        self.assertEqual(parse_qs(destino.query).get("next"), [URL_PERFIL])

    def test_usuario_comum_pode_acessar_e_ve_dados_do_perfil(self) -> None:
        usuario = User.objects.create_user(
            username="ana@exemplo.com",
            email="ana@exemplo.com",
            password="senha123",
            first_name="Ana",
            last_name="Lima",
        )
        self.client.force_login(usuario)

        resposta = self.client.get(URL_PERFIL)

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "base.html")
        self.assertTemplateUsed(resposta, "usuarios/perfil.html")
        self.assertContains(resposta, "Ana Lima")
        self.assertContains(resposta, "ana@exemplo.com")
        self.assertContains(resposta, "Na plataforma desde")

    def test_home_autenticada_tem_link_para_o_perfil(self) -> None:
        usuario = User.objects.create_user(
            username="ana@exemplo.com",
            password="senha123",
        )
        self.client.force_login(usuario)

        resposta = self.client.get(reverse("inicio"))

        self.assertContains(resposta, f'href="{URL_PERFIL}"')
        self.assertContains(resposta, "Perfil")


class EstruturaPerfilTests(TestCase):
    def setUp(self) -> None:
        usuario = User.objects.create_user(
            username="ana@exemplo.com",
            password="senha123",
            first_name="Ana",
        )
        self.client.force_login(usuario)
        self.resposta = self.client.get(URL_PERFIL)
        self.html = self.resposta.content.decode()

    def test_pagina_reaproveita_identidade_e_carrega_script(self) -> None:
        self.assertTemplateUsed(self.resposta, "includes/logo.html")
        self.assertContains(self.resposta, "Nossa Rua.")
        self.assertContains(self.resposta, "static/js/perfil.js")
        self.assertContains(self.resposta, "defer")
        self.assertContains(self.resposta, "Meu perfil")
        self.assertContains(self.resposta, 'aria-current="page"')
        self.assertNotContains(self.resposta, 'href="#"')
        self.assertNotContains(self.resposta, "leaflet")

    def test_pagina_inclui_todos_os_blocos_do_perfil(self) -> None:
        includes = (
            "perfil_cabecalho",
            "perfil_resumo",
            "perfil_filtros",
            "perfil_lista",
            "perfil_configuracoes",
            "perfil_detalhes",
        )
        for include in includes:
            with self.subTest(include=include):
                self.assertTemplateUsed(
                    self.resposta, f"usuarios/includes/{include}.html"
                )

    def test_filtro_de_tipo_lista_todos_os_tipos_do_cadastro(self) -> None:
        from ocorrencias.models import Ocorrencia

        opcoes = re.search(
            r'<select id="perfil-tipo".*?</select>', self.html, re.DOTALL
        )
        self.assertIsNotNone(opcoes)
        conteudo = opcoes.group(0)

        self.assertIn('<option value="todos">Todos os tipos</option>', conteudo)
        for valor, rotulo in Ocorrencia.Tipo.choices:
            with self.subTest(tipo=valor):
                self.assertIn(f'<option value="{rotulo}">{rotulo}</option>', conteudo)
        self.assertIn('<option value="Árvore (poda ou queda)">', conteudo)
        self.assertEqual(conteudo.count("<option "), len(Ocorrencia.Tipo.choices) + 1)

    def test_resumo_tem_quatro_indicadores(self) -> None:
        for chave, rotulo in (
            ("total", "Total de ocorrências"),
            ("abertas", "Abertas"),
            ("andamento", "Em andamento"),
            ("resolvidas", "Resolvidas"),
        ):
            with self.subTest(chave=chave):
                self.assertIn(f'data-perfil-resumo="{chave}"', self.html)
                self.assertContains(self.resposta, rotulo)

    def test_filtros_e_ordenacao_estao_presentes(self) -> None:
        for seletor in (
            "data-perfil-busca",
            'data-perfil-filtro="status"',
            'data-perfil-filtro="tipo"',
            'data-perfil-filtro="periodo"',
            "data-perfil-ordem",
            "data-perfil-limpar",
        ):
            with self.subTest(seletor=seletor):
                self.assertIn(seletor, self.html)

    def test_estados_vazios_estao_disponiveis_e_ocultos(self) -> None:
        for estado in ("geral", "filtros"):
            with self.subTest(estado=estado):
                self.assertRegex(
                    self.html, rf'data-perfil-vazio="{estado}"[^>]*\bhidden\b'
                )

        self.assertContains(self.resposta, "Você ainda não registrou ocorrências")
        self.assertContains(self.resposta, "Nenhum resultado encontrado")
        self.assertIn(
            f'href="{reverse("registrar_ocorrencia")}"',
            self.html,
        )

    def test_configuracoes_tem_um_unico_atalho(self) -> None:
        self.assertContains(self.resposta, "Configurações da conta")
        self.assertContains(self.resposta, "Abrir notificações")
        self.assertNotContains(self.resposta, "Editar perfil")
        self.assertNotContains(self.resposta, "Ocorrências favoritas")
        self.assertNotContains(self.resposta, "Preferências de notificações")
        self.assertNotContains(self.resposta, "Sair da conta")
        self.assertEqual(self.html.count(f'href="{reverse("notificacoes")}"'), 1)
        self.assertEqual(self.html.count(f'action="{reverse("logout")}"'), 1)

    def test_modal_de_detalhes_tem_semantica_de_dialogo(self) -> None:
        self.assertContains(self.resposta, 'role="dialog"')
        self.assertContains(self.resposta, 'aria-modal="true"')

    def test_pagina_nao_expõe_detalhes_de_desenvolvimento(self) -> None:
        for trecho in (
            "Integração pendente",
            "Integrações pendentes",
            "integração com o backend",
            "Aguardando integração",
            "prévia da interface",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotContains(self.resposta, trecho)


class PerfilOcorrenciasTests(TestCase):
    def setUp(self) -> None:
        self.usuario = User.objects.create_user(
            username="ana@exemplo.com",
            password="senha123",
        )
        self.admin = User.objects.create_superuser(
            username="admin@exemplo.com",
            email="admin@exemplo.com",
            password="senha123",
        )
        self.ocorrencia = Ocorrencia.objects.create(
            tipo=Ocorrencia.Tipo.BURACO,
            usuario=self.usuario,
            descricao="Buraco perto da escola",
        )
        Ocorrencia.objects.create(
            tipo=Ocorrencia.Tipo.LIXO,
            usuario=self.admin,
            descricao="Ocorrência privada de outra conta",
        )

    def test_perfil_lista_apenas_ocorrencias_do_usuario_com_status_atual(self) -> None:
        self.ocorrencia.status = Ocorrencia.Status.RESOLVIDO
        self.ocorrencia.save()
        self.client.force_login(self.usuario)

        resposta = self.client.get(URL_PERFIL)

        ocorrencias = resposta.context["ocorrencias_perfil"]
        self.assertEqual(len(ocorrencias), 1)
        self.assertEqual(ocorrencias[0]["id"], self.ocorrencia.pk)
        self.assertEqual(ocorrencias[0]["status"], "Resolvido")
        self.assertContains(resposta, "Resolvido")
        self.assertNotContains(resposta, "Ocorrência privada de outra conta")

    def test_usuario_ve_status_atualizado_depois_do_save_no_admin(self) -> None:
        self.client.force_login(self.admin)
        resposta_admin = self.client.post(
            reverse(
                "admin:ocorrencias_ocorrencia_change",
                args=[self.ocorrencia.pk],
            ),
            {
                "status": Ocorrencia.Status.EM_ANDAMENTO,
                "_save": "Salvar",
            },
        )
        self.assertEqual(resposta_admin.status_code, 302)
        self.assertEqual(
            HistoricoStatusOcorrencia.objects.get(
                ocorrencia=self.ocorrencia
            ).status_novo,
            Ocorrencia.Status.EM_ANDAMENTO,
        )

        self.client.force_login(self.usuario)
        resposta_perfil = self.client.get(URL_PERFIL)

        self.assertEqual(
            resposta_perfil.context["ocorrencias_perfil"][0]["status"],
            "Em andamento",
        )
        historico = resposta_perfil.context["ocorrencias_perfil"][0]["historico"]
        self.assertEqual(len(historico), 1)
        self.assertEqual(historico[0]["status"], "Em andamento")
        self.assertEqual(
            historico[0]["nota"],
            "Status alterado de Aberto para Em andamento.",
        )
        self.assertTrue(historico[0]["data"])

    def test_usuario_ve_status_atualizado_pelo_painel_administrativo(self) -> None:
        self.client.force_login(self.admin)
        resposta_admin = self.client.post(
            reverse(
                "administracao:atualizar_status_ocorrencia",
                args=[self.ocorrencia.pk],
            ),
            {"status": Ocorrencia.Status.RESOLVIDO},
        )
        self.assertEqual(resposta_admin.status_code, 200)

        self.client.force_login(self.usuario)
        resposta_perfil = self.client.get(URL_PERFIL)

        self.assertEqual(
            resposta_perfil.context["ocorrencias_perfil"][0]["status"],
            "Resolvido",
        )
        self.assertContains(resposta_perfil, "Resolvido")
        historico = resposta_perfil.context["ocorrencias_perfil"][0]["historico"]
        self.assertEqual(historico[0]["status"], "Resolvido")
        self.assertEqual(
            historico[0]["nota"],
            "Status alterado de Aberto para Resolvido.",
        )


class PerfilJsTests(SimpleTestCase):
    caminho_js = Path(__file__).resolve().parents[2] / "static" / "js" / "perfil.js"

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.js = cls.caminho_js.read_text(encoding="utf-8")

    def test_script_consume_dados_renderizados_pelo_django(self) -> None:
        for trecho in (
            "perfil-ocorrencias-dados",
            "DADOS_PERFIL",
            "JSON.parse",
            "descricaoResumida",
            "descricaoCompleta",
            "localizacao",
            "historico",
            "atualizarOcorrencias",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)
        self.assertNotIn("DADOS_FICTICIOS", self.js)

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

    def test_dialogo_e_teclado_sao_acessiveis(self) -> None:
        for trecho in (
            'addEventListener("keydown"',
            '"Escape"',
            '"Tab"',
            ".focus()",
            "ultimoFoco",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_filtros_ordenacao_e_estados_vazios_sao_tratados(self) -> None:
        for trecho in (
            "data-perfil-busca",
            "data-perfil-filtro",
            "data-perfil-ordem",
            "data-perfil-vazio",
            "data-perfil-limpar",
            "data-perfil-detalhes",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)
