import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import Permission, User
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse

from ocorrencias.models import HistoricoStatusOcorrencia, Ocorrencia
from usuarios.models import BanimentoUsuario


class PainelAcessoTests(TestCase):
    def test_anonimo_e_encaminhado_para_login_com_next(self) -> None:
        resposta = self.client.get(reverse("administracao:painel"))

        self.assertEqual(resposta.status_code, 302)
        destino = urlparse(resposta.url)
        self.assertEqual(destino.path, reverse("login"))
        self.assertEqual(
            parse_qs(destino.query).get("next"), [reverse("administracao:painel")]
        )

    def test_usuario_comum_recebe_403(self) -> None:
        usuario = User.objects.create_user(
            username="comum@exemplo.com",
            email="comum@exemplo.com",
            password="senha123",
        )
        self.client.force_login(usuario)

        resposta = self.client.get(reverse("administracao:painel"))

        self.assertEqual(resposta.status_code, 403)
        self.assertContains(resposta, "Acesso restrito", status_code=403)

    def test_usuario_staff_ve_painel(self) -> None:
        usuario = User.objects.create_user(
            username="gestor@exemplo.com",
            email="gestor@exemplo.com",
            password="senha123",
            is_staff=True,
        )
        self.client.force_login(usuario)

        resposta = self.client.get(reverse("administracao:painel"))

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "base.html")
        self.assertTemplateUsed(resposta, "administracao/painel.html")
        self.assertContains(resposta, "Administração")

    def test_admin_nativo_continua_disponivel(self) -> None:
        resposta = self.client.get(reverse("admin:index"))

        self.assertEqual(resposta.status_code, 302)
        self.assertIn(reverse("admin:login"), resposta.url)


class PainelEstruturaTests(TestCase):
    def setUp(self) -> None:
        usuario = User.objects.create_user(
            username="gestor@exemplo.com",
            email="gestor@exemplo.com",
            password="senha123",
            is_staff=True,
        )
        self.client.force_login(usuario)
        self.resposta = self.client.get(reverse("administracao:painel"))
        self.html = self.resposta.content.decode()

    def test_painel_tem_quatro_abas_acessiveis(self) -> None:
        self.assertIn('role="tablist"', self.html)

        for aba in ("relatorios", "configuracoes", "ocorrencias", "usuarios"):
            with self.subTest(aba=aba):
                self.assertIn(f'data-admin-aba="{aba}"', self.html)
                self.assertIn(f'aria-controls="painel-{aba}"', self.html)
                self.assertIn(f'id="aba-{aba}"', self.html)

        self.assertRegex(
            self.html,
            r'data-admin-aba="relatorios"[^>]*aria-selected="true"',
        )
        for aba in ("configuracoes", "ocorrencias", "usuarios"):
            with self.subTest(aba=aba):
                self.assertRegex(
                    self.html,
                    rf'data-admin-aba="{aba}"[^>]*aria-selected="false"',
                )

    def test_painel_renderiza_includes_das_quatro_abas(self) -> None:
        for aba in ("relatorios", "configuracoes", "ocorrencias", "usuarios"):
            with self.subTest(aba=aba):
                self.assertTemplateUsed(
                    self.resposta, f"administracao/includes/{aba}.html"
                )
                self.assertIn(f'id="painel-{aba}"', self.html)
                self.assertIn(f'data-admin-painel="{aba}"', self.html)

    def test_apenas_aba_inicial_visivel(self) -> None:
        self.assertNotRegex(
            self.html, r'id="painel-relatorios"[^>]*\bhidden\b'
        )
        for aba in ("configuracoes", "ocorrencias", "usuarios"):
            with self.subTest(aba=aba):
                self.assertRegex(self.html, rf'id="painel-{aba}"[^>]*\bhidden\b')

    def test_painel_reaproveita_logo_e_carrega_script_das_abas(self) -> None:
        self.assertTemplateUsed(self.resposta, "includes/logo.html")
        self.assertContains(self.resposta, "Nossa Rua.")
        self.assertContains(self.resposta, "static/js/admin.js")
        self.assertContains(self.resposta, "js/admin.js?v=3")
        self.assertContains(self.resposta, "defer")
        self.assertNotContains(self.resposta, "leaflet")

    def test_painel_usa_texto_neutro_de_produto(self) -> None:
        self.assertContains(
            self.resposta,
            "Relatórios, configurações, ocorrências e usuários em um único lugar.",
        )
        self.assertNotContains(self.resposta, "integrações pendentes")
        self.assertNotContains(self.resposta, 'href="#"')

    def test_painel_nao_expõe_detalhes_de_desenvolvimento(self) -> None:
        for trecho in (
            "Integração pendente",
            "integrações pendentes",
            "integração com o backend",
            "Aguardando integração",
            "prévia da interface",
            "será integrado",
            "serão integradas",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotContains(self.resposta, trecho)

    def test_painel_oferece_voltar_ao_inicio_e_saida(self) -> None:
        self.assertContains(self.resposta, f'href="{reverse("inicio")}"')
        self.assertContains(self.resposta, "Voltar ao início")
        self.assertContains(self.resposta, "Sair")


class AtualizacaoStatusOcorrenciaTests(TestCase):
    def setUp(self) -> None:
        self.admin = User.objects.create_superuser(
            username="admin-status@exemplo.com",
            email="admin-status@exemplo.com",
            password="senha123",
        )
        self.usuario = User.objects.create_user(
            username="morador@exemplo.com",
            email="morador@exemplo.com",
            password="senha123",
        )
        self.ocorrencia = Ocorrencia.objects.create(
            usuario=self.usuario,
            tipo=Ocorrencia.Tipo.BURACO,
            status=Ocorrencia.Status.ABERTO,
            descricao="Buraco perto da escola",
        )
        self.url = reverse(
            "administracao:atualizar_status_ocorrencia",
            args=[self.ocorrencia.pk],
        )

    def test_admin_atualiza_somente_status_da_ocorrencia(self) -> None:
        self.client.force_login(self.admin)

        resposta = self.client.post(
            self.url,
            {"status": "em_andamento", "descricao": "Texto que deve ser ignorado"},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            resposta.json(),
            {
                "id": self.ocorrencia.pk,
                "status": "em_andamento",
                "status_display": "Em andamento",
            },
        )
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, "em_andamento")
        self.assertEqual(self.ocorrencia.descricao, "Buraco perto da escola")
        self.assertEqual(self.ocorrencia.tipo, "buraco")
        mudanca = HistoricoStatusOcorrencia.objects.get(
            ocorrencia=self.ocorrencia
        )
        self.assertEqual(mudanca.status_anterior, Ocorrencia.Status.ABERTO)
        self.assertEqual(mudanca.status_novo, Ocorrencia.Status.EM_ANDAMENTO)
        self.assertEqual(mudanca.alterado_por, self.admin)
        self.assertIsNotNone(mudanca.alterado_em)

    def test_status_igual_ao_atual_nao_cria_mudanca_duplicada(self) -> None:
        self.client.force_login(self.admin)

        for _ in range(2):
            resposta = self.client.post(self.url, {"status": "aberto"})
            self.assertEqual(resposta.status_code, 200)

        self.assertFalse(
            HistoricoStatusOcorrencia.objects.filter(
                ocorrencia=self.ocorrencia
            ).exists()
        )

    def test_atualizacao_funciona_com_validacao_csrf_ativada(self) -> None:
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        pagina = cliente.get(reverse("administracao:painel"))
        token = re.search(
            r'name="csrfmiddlewaretoken" value="([^"]+)"',
            pagina.content.decode(),
        )
        self.assertIsNotNone(token)

        resposta = cliente.post(
            self.url,
            {
                "status": "resolvido",
                "csrfmiddlewaretoken": token.group(1),
            },
            HTTP_X_CSRFTOKEN=token.group(1),
        )

        self.assertEqual(resposta.status_code, 200)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, "resolvido")
        self.assertEqual(
            HistoricoStatusOcorrencia.objects.get(
                ocorrencia=self.ocorrencia
            ).status_novo,
            Ocorrencia.Status.RESOLVIDO,
        )

    def test_status_invalido_nao_altera_ocorrencia(self) -> None:
        self.client.force_login(self.admin)

        resposta = self.client.post(self.url, {"status": "cancelado"})

        self.assertEqual(resposta.status_code, 400)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, "aberto")

    def test_usuario_staff_sem_permissao_nao_pode_alterar_status(self) -> None:
        staff_sem_permissao = User.objects.create_user(
            username="staff@exemplo.com",
            email="staff@exemplo.com",
            password="senha123",
            is_staff=True,
        )
        self.client.force_login(staff_sem_permissao)

        resposta = self.client.post(
            self.url,
            {"status": "resolvido"},
        )

        self.assertEqual(resposta.status_code, 403)
        self.ocorrencia.refresh_from_db()
        self.assertEqual(self.ocorrencia.status, "aberto")

    def test_ocorrencia_inexistente_retorna_404(self) -> None:
        self.client.force_login(self.admin)

        resposta = self.client.post(
            reverse(
                "administracao:atualizar_status_ocorrencia",
                args=[999999],
            ),
            {"status": "resolvido"},
        )

        self.assertEqual(resposta.status_code, 404)


class BanimentoUsuarioTests(TestCase):
    def setUp(self) -> None:
        self.admin = User.objects.create_superuser(
            username="admin-banimento@exemplo.com",
            email="admin-banimento@exemplo.com",
            password="senha123",
        )
        self.usuario = User.objects.create_user(
            username="morador-banimento@exemplo.com",
            email="morador-banimento@exemplo.com",
            password="senha123",
        )
        self.url_banir = reverse(
            "administracao:banir_usuario",
            args=[self.usuario.pk],
        )
        self.url_desbanir = reverse(
            "administracao:desbanir_usuario",
            args=[self.usuario.pk],
        )

    def test_banir_desativa_conta_e_persiste_motivo_e_administrador(self) -> None:
        self.client.force_login(self.admin)

        resposta = self.client.post(
            self.url_banir,
            {"motivo": "Uso abusivo da plataforma"},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(resposta.json()["is_active"])
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.is_active)
        banimento = BanimentoUsuario.objects.get(usuario=self.usuario)
        self.assertEqual(banimento.motivo, "Uso abusivo da plataforma")
        self.assertEqual(banimento.aplicado_por, self.admin)
        self.assertContains(
            self.client.get(reverse("administracao:painel")),
            "Uso abusivo da plataforma",
        )
        self.assertFalse(
            Client().login(
                username=self.usuario.username,
                password="senha123",
            )
        )

    def test_desbanir_reativa_conta_e_remove_motivo_atual(self) -> None:
        self.client.force_login(self.admin)
        self.client.post(
            self.url_banir,
            {"motivo": "Uso abusivo da plataforma"},
        )

        resposta = self.client.post(self.url_desbanir)

        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.json()["is_active"])
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.is_active)
        self.assertFalse(
            BanimentoUsuario.objects.filter(usuario=self.usuario).exists()
        )
        self.assertTrue(
            Client().login(
                username=self.usuario.username,
                password="senha123",
            )
        )

    def test_motivo_curto_nao_bane_a_conta(self) -> None:
        self.client.force_login(self.admin)

        resposta = self.client.post(self.url_banir, {"motivo": "ruim"})

        self.assertEqual(resposta.status_code, 400)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.is_active)
        self.assertFalse(BanimentoUsuario.objects.exists())

    def test_usuario_sem_permissao_nao_pode_banir(self) -> None:
        staff_sem_permissao = User.objects.create_user(
            username="staff-banimento@exemplo.com",
            password="senha123",
            is_staff=True,
        )
        self.client.force_login(staff_sem_permissao)

        resposta = self.client.post(
            self.url_banir,
            {"motivo": "Motivo válido"},
        )

        self.assertEqual(resposta.status_code, 403)
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.is_active)

    def test_administrador_nao_pode_banir_a_propria_conta(self) -> None:
        self.client.force_login(self.admin)
        url = reverse(
            "administracao:banir_usuario",
            args=[self.admin.pk],
        )

        resposta = self.client.post(url, {"motivo": "Motivo válido"})

        self.assertEqual(resposta.status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_banimento_funciona_com_csrf_ativado(self) -> None:
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.admin)
        pagina = cliente.get(reverse("administracao:painel"))
        token = re.search(
            r'name="csrfmiddlewaretoken" value="([^"]+)"',
            pagina.content.decode(),
        )
        self.assertIsNotNone(token)

        resposta = cliente.post(
            self.url_banir,
            {
                "motivo": "Uso abusivo da plataforma",
                "csrfmiddlewaretoken": token.group(1),
            },
            HTTP_X_CSRFTOKEN=token.group(1),
        )

        self.assertEqual(resposta.status_code, 200)
        self.usuario.refresh_from_db()
        self.assertFalse(self.usuario.is_active)

    def test_nao_pode_banir_o_ultimo_superusuario_ativo(self) -> None:
        staff = User.objects.create_user(
            username="staff-gerente@exemplo.com",
            password="senha123",
            is_staff=True,
        )
        permissao = Permission.objects.get(
            content_type__app_label="auth",
            codename="change_user",
        )
        staff.user_permissions.add(permissao)
        self.client.force_login(staff)
        url = reverse(
            "administracao:banir_usuario",
            args=[self.admin.pk],
        )

        resposta = self.client.post(url, {"motivo": "Motivo válido"})

        self.assertEqual(resposta.status_code, 400)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)


class ConteudoDasAbasTests(TestCase):
    def setUp(self) -> None:
        usuario = User.objects.create_user(
            username="gestor@exemplo.com",
            email="gestor@exemplo.com",
            password="senha123",
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(usuario)
        self.resposta = self.client.get(reverse("administracao:painel"))
        self.html = self.resposta.content.decode()

    def test_relatorios_traz_indicadores_reais(self) -> None:
        for trecho in (
            "Relatórios de uso do sistema",
            "Indicadores gerais de participação e atividade da plataforma.",
            "Ocorrências registradas",
            "Total no banco de dados",
            "Usuários ativos",
            "Contas habilitadas na plataforma",
            (
                "Os indicadores refletem os dados cadastrados até o momento do "
                "carregamento desta página."
            ),
        ):
            with self.subTest(trecho=trecho):
                self.assertContains(self.resposta, trecho)
        self.assertNotContains(self.resposta, "Sem dados")
        self.assertNotContains(self.resposta, "Exportar relatório")
        self.assertNotContains(self.resposta, "Aguardando integração")

    def test_configuracoes_traz_apenas_regioes_cadastradas(self) -> None:
        for trecho in (
            "Áreas atendidas",
            "Regiões cadastradas para validação dos registros e do mapa.",
            "Código",
            "Região",
            "Atualizada em",
            "Nenhuma área cadastrada.",
            "As áreas permitidas aparecerão aqui.",
            "Cadastre e atualize as áreas atendidas pelo sistema.",
        ):
            with self.subTest(trecho=trecho):
                self.assertContains(self.resposta, trecho)

        inicio = self.html.index('id="painel-configuracoes"')
        fim = self.html.index('id="painel-ocorrencias"', inicio)
        painel_configuracoes = self.html[inicio:fim]
        for trecho in (
            "Nome da cidade",
            "Região padrão do mapa",
            "Tipos de ocorrência",
            "Notificações por e-mail",
            "Salvar alterações",
            "Cadastrar nova área",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, painel_configuracoes)
        self.assertNotRegex(
            self.html, r'id="painel-configuracoes"[^>]*>\s*<form'
        )
        self.assertNotContains(self.resposta, "integração com o backend")

    def test_configuracoes_tem_cadastro_edicao_e_validacao(self) -> None:
        inicio = self.html.index('id="painel-configuracoes"')
        fim = self.html.index('id="painel-ocorrencias"', inicio)
        painel_configuracoes = self.html[inicio:fim]
        self.assertNotIn('disabled aria-disabled="true"', painel_configuracoes)
        self.assertIn('data-admin-regiao-acao="nova"', painel_configuracoes)
        self.assertIn('data-admin-regiao-modal="nova"', painel_configuracoes)
        self.assertIn('data-admin-regiao-modal="editar"', painel_configuracoes)
        self.assertIn("data-admin-regiao-codigo", painel_configuracoes)
        self.assertIn("data-admin-regiao-nome", painel_configuracoes)
        self.assertIn("data-admin-regiao-limite", painel_configuracoes)
        self.assertIn("data-admin-regioes-status", painel_configuracoes)
        self.assertNotIn('href="#"', painel_configuracoes)

        self.assertNotIn("action=", painel_configuracoes)
        self.assertNotIn("Região alterada com sucesso", painel_configuracoes)

    def test_ocorrencias_traz_filtros_e_dados_do_modelo(self) -> None:
        from ocorrencias.models import Ocorrencia

        for trecho in (
            "Gerenciar ocorrências",
            "Liste, filtre e acompanhe o andamento das ocorrências registradas.",
            "Buscar ocorrência",
            "Todos os tipos",
            "Todos os status",
            "Atualizar status",
            "Nenhuma ocorrência para exibir.",
            "As ocorrências registradas aparecerão aqui.",
            "Tipos de ocorrência",
            (
                "Tipos disponíveis para registro, definidos no cadastro de "
                "ocorrências."
            ),
            "Disponível",
        ):
            with self.subTest(trecho=trecho):
                self.assertContains(self.resposta, trecho)

        for valor, rotulo in Ocorrencia.Tipo.choices:
            with self.subTest(tipo=valor):
                self.assertContains(
                    self.resposta, f'<option value="{valor}">{rotulo}</option>'
                )
        for valor, rotulo in Ocorrencia.Status.choices:
            with self.subTest(status=valor):
                self.assertContains(
                    self.resposta, f'<option value="{valor}">{rotulo}</option>'
                )
        self.assertNotContains(self.resposta, "Tipo criado com sucesso")
        self.assertNotContains(self.resposta, "integração com o backend")
        self.assertNotIn('href="/admin/', self.html)
        self.assertNotIn("admin:ocorrencias", self.html)

    def test_ocorrencias_usam_status_e_estado_vazio(self) -> None:
        for status in ("Aberto", "Em andamento", "Resolvido"):
            with self.subTest(status=status):
                self.assertContains(self.resposta, status)
        self.assertContains(self.resposta, "Nenhuma ocorrência para exibir.")
        self.assertContains(
            self.resposta, "As ocorrências registradas aparecerão aqui."
        )
        self.assertContains(self.resposta, "Atualizar status")
        self.assertNotContains(self.resposta, "integração com o backend")

    def test_ocorrencia_registrada_aparece_na_listagem(self) -> None:
        from ocorrencias.models import Ocorrencia

        usuario = User.objects.get(username="gestor@exemplo.com")
        ocorrencia = Ocorrencia.objects.create(
            usuario=usuario,
            tipo=Ocorrencia.Tipo.BURACO,
            status=Ocorrencia.Status.EM_ANDAMENTO,
            descricao="Buraco na Rua das Flores",
        )
        resposta = self.client.get(reverse("administracao:painel"))
        html = resposta.content.decode()

        self.assertContains(resposta, "Buraco na Rua das Flores")
        self.assertContains(resposta, "Buraco na via")
        self.assertContains(resposta, "Em andamento")
        self.assertIn('data-status="em_andamento"', html)
        self.assertIn('data-admin-ocorrencia-acao="editar"', html)
        self.assertIn(f'data-ocorrencia-id="{ocorrencia.pk}"', html)
        self.assertIn('data-ocorrencia-tipo="buraco"', html)
        self.assertIn('data-ocorrencia-status="em_andamento"', html)
        url_status = reverse(
            "administracao:atualizar_status_ocorrencia",
            args=[ocorrencia.pk],
        )
        self.assertIn(
            f'data-status-url="{url_status}"',
            html,
        )
        self.assertNotIn('href="/admin/', html)
        self.assertNotContains(resposta, "Nenhuma ocorrência para exibir.")

    def test_ocorrencias_tem_modal_de_edicao(self) -> None:
        from ocorrencias.models import Ocorrencia

        html = self.html
        self.assertIn('data-admin-ocorrencia-modal="editar"', html)
        self.assertIn('role="dialog"', html)
        self.assertIn('aria-modal="true"', html)
        self.assertIn("Atualizar status da ocorrência", html)
        self.assertNotContains(self.resposta, "Altere somente o status.")
        self.assertIn("data-admin-ocorrencia-tipo", html)
        self.assertIn("Descrição:", html)
        self.assertNotIn('href="/admin/', html)

        inicio = html.index('data-admin-ocorrencia-modal="editar"')
        fim = html.index("ocorrencias-tipos-titulo", inicio)
        modal = html[inicio:fim]
        self.assertNotIn("action=", modal)
        self.assertIn('data-admin-ocorrencia-campo="status"', modal)
        for campo in ("tipo", "regiao", "descricao"):
            self.assertNotIn(f'data-admin-ocorrencia-campo="{campo}"', modal)
        for valor, rotulo in Ocorrencia.Status.choices:
            with self.subTest(status=valor):
                self.assertIn(f'value="{valor}">{rotulo}</option>', modal)
        self.assertIn("csrfmiddlewaretoken", modal)
        self.assertNotIn('disabled aria-disabled="true"', modal)
        self.assertIn("Salvar status", modal)
        self.assertNotIn("Salvo com sucesso", modal)
        self.assertNotIn("alteração aplicada", modal)
        self.assertIn("data-admin-ocorrencias-status", html)

    def test_usuarios_lista_dados_reais_e_acoes(self) -> None:
        usuario = User.objects.get(username="gestor@exemplo.com")
        self.assertContains(self.resposta, "gestor@exemplo.com")
        self.assertContains(self.resposta, "Ativo")
        self.assertContains(self.resposta, "Banir usuário")
        self.assertContains(self.resposta, "Confirmar banimento")
        self.assertContains(self.resposta, "Desbanir usuário")
        self.assertContains(self.resposta, "Confirmar reativação")
        self.assertContains(self.resposta, "Motivo do banimento")
        self.assertContains(
            self.resposta, "Banir, reativar e acompanhar as contas cadastradas"
        )
        self.assertContains(self.resposta, 'role="dialog"')
        self.assertContains(self.resposta, 'aria-modal="true"')
        self.assertNotContains(self.resposta, "Bloquear usuário")
        self.assertNotContains(self.resposta, "Banimento concluído")
        self.assertNotContains(self.resposta, "Usuário banido com sucesso")
        self.assertNotContains(self.resposta, "será integrado pelo backend")

        painel_usuarios = re.search(
            r'id="painel-usuarios".*?</section>', self.html, re.DOTALL
        )
        self.assertIsNotNone(painel_usuarios)
        conteudo = painel_usuarios.group(0)
        self.assertIn("data-admin-usuarios-busca", conteudo)
        self.assertIn('data-admin-usuarios-filtro="status"', conteudo)
        self.assertIn('data-status="ativo"', conteudo)
        self.assertIn('data-admin-usuario-acao="banir"', conteudo)
        self.assertIn(f'data-usuario-id="{usuario.pk}"', conteudo)
        url_banir = reverse("administracao:banir_usuario", args=[usuario.pk])
        self.assertIn(
            f'data-usuario-banir-url="{url_banir}"',
            conteudo,
        )
        self.assertIn("csrfmiddlewaretoken", conteudo)
        self.assertNotIn("action=", conteudo)
        self.assertNotIn('disabled aria-disabled="true"', conteudo)

    def test_usuario_inativo_aparece_como_banido(self) -> None:
        User.objects.create_user(
            username="banido@exemplo.com",
            email="banido@exemplo.com",
            password="senha123",
            first_name="Ana",
            last_name="Silva",
            is_active=False,
        )
        resposta = self.client.get(reverse("administracao:painel"))
        painel_usuarios = re.search(
            r'id="painel-usuarios".*?</section>',
            resposta.content.decode(),
            re.DOTALL,
        )
        self.assertIsNotNone(painel_usuarios)
        conteudo = painel_usuarios.group(0)

        self.assertIn("Ana Silva", conteudo)
        self.assertIn('data-status="banido"', conteudo)
        self.assertIn("Banido", conteudo)
        self.assertIn('data-admin-usuario-acao="desbanir"', conteudo)

    def test_botao_atualizar_status_nao_esta_desabilitado(self) -> None:
        painel = re.search(
            r'data-admin-ocorrencia-acao="atualizar-status".*?</button>',
            self.html,
            re.DOTALL,
        )
        self.assertIsNotNone(painel)
        self.assertNotIn("disabled", painel.group(0))
        self.assertIn("Atualizar status", painel.group(0))

    def test_tipos_tem_cadastro_edicao_e_desativacao(self) -> None:
        inicio = self.html.index('id="ocorrencias-tipos-titulo"')
        tipos = self.html[inicio:]
        for trecho in (
            'data-admin-tipo-acao="novo"',
            'data-admin-tipo-acao="editar"',
            'data-admin-tipo-acao="desativar"',
            'data-admin-tipo-modal="novo"',
            'data-admin-tipo-modal="editar"',
            'data-admin-tipo-modal="desativar"',
            "data-admin-tipo-codigo",
            "data-admin-tipo-nome",
            "data-admin-tipos-status",
            "Cadastrar tipo",
            "Atualizar tipo",
            "Desativar tipo",
            "Cadastre, atualize ou desative os tipos disponíveis",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, tipos)
        self.assertNotIn('disabled aria-disabled="true"', tipos)
        self.assertNotIn("Tipo desativado com sucesso", tipos)

    def test_regiao_cadastrada_tem_acao_de_edicao(self) -> None:
        from django.contrib.gis.geos import MultiPolygon, Polygon

        from regioes.models import Regiao

        limite = MultiPolygon(
            Polygon(((-48, -16), (-47, -16), (-47, -15), (-48, -15), (-48, -16))),
            srid=4326,
        )
        regiao = Regiao.objects.create(
            codigo="RA-PAINEL", nome="Região do Painel", limite=limite
        )
        resposta = self.client.get(reverse("administracao:painel"))
        conteudo = resposta.content.decode()

        self.assertContains(resposta, "Região do Painel")
        self.assertIn(f'data-regiao-id="{regiao.pk}"', conteudo)
        self.assertIn('data-regiao-codigo="RA-PAINEL"', conteudo)
        self.assertIn('data-admin-regiao-acao="editar"', conteudo)

    def test_relatorios_tem_distribuicao_e_periodo(self) -> None:
        for trecho in (
            "Usuários cadastrados",
            "data-admin-relatorio-cadastrados",
            "data-admin-relatorio-inicio",
            "data-admin-relatorio-fim",
            "data-admin-relatorio-tipos",
            "data-admin-relatorio-status",
            "Ocorrências por tipo",
            "Ocorrências por status",
            (
                "As distribuições usam as 50 ocorrências mais recentes "
                "carregadas no painel."
            ),
        ):
            with self.subTest(trecho=trecho):
                self.assertContains(self.resposta, trecho)


class AdminJsTests(SimpleTestCase):
    caminho_js = Path(__file__).resolve().parents[2] / "static" / "js" / "admin.js"

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.js = cls.caminho_js.read_text(encoding="utf-8")

    def test_troca_de_abas_usa_estado_aria(self) -> None:
        for trecho in (
            "data-admin-aba",
            'role="tab"',
            "aria-selected",
            "hidden",
            "tabIndex",
            "addEventListener(\"click\"",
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

    def test_atualizacao_de_status_persiste_no_backend(self) -> None:
        for trecho in (
            "fetch(",
            "dataset.statusUrl",
            '"X-CSRFToken"',
            "csrfmiddlewaretoken: tokenCsrf",
            "Status atualizado com sucesso.",
            "data-admin-ocorrencia-status-label",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)
        for trecho in ("XMLHttpRequest", "localStorage", "sessionStorage"):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)

    def test_filtros_da_tabela_sao_locais(self) -> None:
        for trecho in (
            "data-admin-ocorrencias-busca",
            "data-admin-ocorrencias-filtro",
            "data-admin-ocorrencia",
            'addEventListener("input"',
            'addEventListener("change"',
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_filtros_de_usuarios_sao_locais(self) -> None:
        for trecho in (
            "data-admin-usuarios-busca",
            'data-admin-usuarios-filtro="status"',
            "data-admin-usuario",
            'addEventListener("input"',
            'addEventListener("change"',
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_modais_de_usuarios_persistem_acoes_com_csrf(self) -> None:
        for trecho in (
            "data-admin-usuario-acao",
            "data-admin-usuario-modal",
            "botao.dataset.usuarioId",
            "botao.dataset.usuarioNome",
            "data-admin-usuario-motivo",
            "data-admin-usuario-form",
            "validarMotivo",
            "evento.preventDefault()",
            '"Escape"',
            '"Tab"',
            "csrfmiddlewaretoken",
            "dataset.usuarioBanirUrl",
            "dataset.usuarioDesbanirUrl",
            "fetch(url",
            "atualizarStatusVisualUsuario",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

        for trecho in (
            "Banimento realizado",
            "acaoAdministrativaEmSessao",
            "XMLHttpRequest",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)

    def test_modal_de_edicao_de_ocorrencia_tem_campos(self) -> None:
        for trecho in (
            "data-admin-ocorrencia-modal",
            "abrirModalOcorrencia",
            "data-admin-ocorrencia-tipo",
            "dados.rotuloTipo",
            "data-admin-ocorrencia-campo",
            "data-admin-ocorrencia-id",
            "data-admin-ocorrencia-fechar",
            "data-admin-ocorrencia-form",
            "dataset.statusUrl",
            "formOcorrencia.dataset.statusUrl",
            '"Escape"',
            '"Tab"',
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

        for trecho in (
            "Alteração salva",
            "Ocorrência alterada",
            "XMLHttpRequest",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)

    def test_abas_e_modais_tem_navegacao_por_teclado(self) -> None:
        for trecho in (
            '"ArrowRight"',
            '"ArrowLeft"',
            '"Home"',
            '"End"',
            '"Escape"',
            '"Tab"',
            "focoNoModal",
            "perfil-modal-aberto",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_atualizar_status_abre_edicao_quando_ha_uma_ocorrencia(self) -> None:
        for trecho in (
            '[data-admin-ocorrencia-acao="atualizar-status"]',
            "visiveis.length === 1",
            "abrirModalOcorrencia(botaoEditar)",
            "Filtre até restar uma ocorrência",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

    def test_tipos_e_regioes_registram_solicitacoes(self) -> None:
        for trecho in (
            "data-admin-tipo-acao",
            "data-admin-tipo-modal",
            "data-admin-tipo-form",
            "criarTipo",
            "editarTipo",
            "desativarTipo",
            "validarTipo",
            "registrar(",
            "data-admin-regiao-acao",
            "data-admin-regiao-modal",
            "data-admin-regiao-form",
            "criarRegiao",
            "editarRegiao",
            "validarRegiao",
            "acoesPendentes",
            "data-admin-regiao-limite",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)

        for trecho in (
            "Tipo criado com sucesso",
            "Região atualizada com sucesso",
            "XMLHttpRequest",
        ):
            with self.subTest(trecho=trecho):
                self.assertNotIn(trecho, self.js)

    def test_relatorio_usa_apenas_dados_carregados(self) -> None:
        for trecho in (
            "data-admin-relatorio-cadastrados",
            "data-admin-relatorio-tipos",
            "data-admin-relatorio-status",
            "data-admin-relatorio-inicio",
            "data-admin-relatorio-fim",
            "desenharDistribuicao",
            "dentroDoPeriodo",
            "linhasUsuarios.length",
            "Nenhuma ocorrência no período selecionado",
        ):
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, self.js)
