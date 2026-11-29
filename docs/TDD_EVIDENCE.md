# Evidência TDD — Nossa Rua (cadastro e login)

Este documento registra o ciclo **RED → GREEN → REFACTOR** aplicado aos comportamentos de
persistência do cadastro. A implementação visual da tela já existia antes desta rodada e
**não** é apresentada como se tivesse sido feita com TDD desde o início.

## Escopo da funcionalidade e comportamentos exercitados

Comportamentos exercitados pela funcionalidade de cadastro:

1. acessar `/cadastro/` e receber HTTP 200;
2. enviar formulário vazio e exibir erros por campo;
3. rejeitar senhas diferentes;
4. rejeitar e-mail inválido;
5. criar usuário com dados válidos, senha com hash e e-mail como `username`;
6. rejeitar e-mail já cadastrado (comparação sem diferenciar maiúsculas);
7. manter o link de login apontando para `/login/`.

**O ciclo RED → GREEN → REFACTOR documentado abaixo concentra-se apenas nos itens 5 e 6**
(criação de usuário e rejeição de e-mail duplicado). Os demais comportamentos já estavam
implementados e testados antes desta rodada; não são apresentados como TDD.

## RED — testes antes da implementação

Foram escritos primeiro os dois testes abaixo, **já com as asserções de persistência**.

`CadastroViewTests.test_cadastro_cria_usuario_com_dados_validos`:

```python
resposta = self.client.post(
    reverse("cadastro"),
    {
        "nome": "Maria Silva",
        "email": "maria@exemplo.com",
        "senha": "senhaSegura123",
        "confirmacao_senha": "senhaSegura123",
    },
)

self.assertEqual(resposta.status_code, 200)
self.assertContains(resposta, "Conta criada com sucesso.")

usuario = User.objects.get(email="maria@exemplo.com")
self.assertEqual(usuario.username, "maria@exemplo.com")
self.assertEqual(usuario.get_full_name(), "Maria Silva")
self.assertTrue(usuario.check_password("senhaSegura123"))
self.assertNotEqual(usuario.password, "senhaSegura123")
```

`CadastroViewTests.test_cadastro_rejeita_email_duplicado`:

```python
User.objects.create_user(
    username="joao@exemplo.com",
    email="joao@exemplo.com",
    password="senhaAntiga123",
)

resposta = self.client.post(
    reverse("cadastro"),
    {
        "nome": "Outro Joao",
        "email": "JOAO@exemplo.com",
        "senha": "senhaNova123",
        "confirmacao_senha": "senhaNova123",
    },
)

self.assertEqual(resposta.status_code, 200)
self.assertContains(resposta, "Este e-mail já está cadastrado.")
self.assertEqual(User.objects.count(), 1)
```

As consultas `User.objects.get(...)` e `check_password(...)` vão além de um simples
`User.objects.filter(email=...).exists()`: confirmam também `username`, nome e hash da senha.
Já `assertEqual(User.objects.count(), 1)` garante que o segundo cadastro não incrementou o banco.
Essas asserções estavam presentes no
estado RED, mas **não foram avaliadas** naquela execução: o `assertContains` da linha anterior
falhou primeiro. Por isso a saída registrada mostra apenas mensagens ausentes — não é uma
prova direta de ausência de persistência, e o documento não a apresenta como tal. A regra passou
a ser exercitada diretamente quando os testes ficaram verdes no GREEN.

Comando executado em `backend/`:

```powershell
.\.venv\Scripts\python.exe manage.py test
```

Saída relevante:

```text
Creating test database for alias 'default'...
F...F...........
======================================================================
FAIL: test_cadastro_cria_usuario_com_dados_validos
AssertionError: False is not true : Couldn't find 'Conta criada com sucesso.' in the following response
======================================================================
FAIL: test_cadastro_rejeita_email_duplicado
AssertionError: False is not true : Couldn't find 'Este e-mail já está cadastrado.' in the following response
----------------------------------------------------------------------
Ran 15 tests

FAILED (failures=2)
```

Nesse momento a view ainda apenas validava e renderizava o formulário: não criava usuário,
não verificava duplicação e não exibia mensagem de sucesso.

## GREEN — implementação mínima

Implementado em `backend/frontend/views.py`:

- verificação de e-mail duplicado com `User.objects.filter(email__iexact=email).exists()`;
- criação do usuário com `User.objects.create_user(username=email, ...)`;
- senha armazenada com hash pelo próprio `create_user`;
- contexto `sucesso` com mensagem `"Conta criada com sucesso. Acesse com seu e-mail e senha."`.

No template `cadastro.html`, foi adicionado o alerta `.aviso-sucesso` com `role="status"`,
usando os tokens já existentes (`--menta`, `--verde-escuro`).

Um teste mais antigo, `test_cadastro_keeps_valid_values_without_errors`, foi renomeado para
`test_cadastro_limpa_formulario_apos_sucesso`: com a criação real do usuário, limpar os campos
após o sucesso passou a ser o comportamento desejado.

Comando executado novamente:

```text
Creating test database for alias 'default'...
...............
----------------------------------------------------------------------
Ran 15 tests in 1.653s

OK
Destroying test database for alias 'default'...
Found 15 test(s).
System check identified no issues (0 silenced).
```

## REFACTOR — melhoria com testes passando

A validação e a criação foram extraídas para funções pequenas em `frontend/views.py`:

- `validar_cadastro(nome, email, senha, confirmacao) -> dict[str, str]`
- `criar_usuario(nome, email, senha) -> None`

A view `cadastro_view` ficou responsável apenas por ler o `POST`, chamar essas funções
e montar o contexto. Nenhuma regra de negócio foi movida para o JavaScript.

A execução registrada após o refactor produziu exatamente a mesma saída da etapa GREEN
(`Ran 15 tests in 1.653s`). Como não existe uma segunda saída distinta preservada, não a repito
aqui como evidência independente. O refactor foi validado por `ruff check .` naquela rodada e
pela execução final registrada em **Verificação final**, com a suíte já ampliada para 19 testes.

## Login — ciclo aplicado a um comportamento ausente

A tela de login já existia antes desta rodada. Para não apresentá-la como se tivesse nascido de
TDD, o ciclo abaixo foi aplicado apenas a um comportamento que **ainda faltava**: marcar a opção
ativa do alternador com `aria-current="page"`, como já fazia o cadastro.

### RED

Teste escrito primeiro em `frontend/test_views.py`:

- `LoginViewTests.test_login_marca_opcao_ativa_do_alternador`

Saída real:

```text
Creating test database for alias 'default'...
.........F......
FAIL: test_login_marca_opcao_ativa_do_alternador
AssertionError: False is not true : Couldn't find 'aria-selected="true" aria-current="page"' in the following response
----------------------------------------------------------------------
Ran 16 tests in 1.634s

FAILED (failures=1)
```

### GREEN

Adicionado `aria-current="page"` ao link ativo “Entrar” em `usuarios/templates/usuarios/login.html`,
sem alterar `usuarios/views.py` nem a lógica de autenticação.

### REFACTOR e testes de caracterização

Como a interface já estava pronta, os demais testes de login são de **caracterização/regressão** —
foram escritos depois da implementação e **não** são apresentados como TDD:

- `test_login_toggle_de_senha_e_acessivel` — `aria-controls`, `aria-label`, `aria-pressed` e ícones;
- `test_login_campos_usam_autocomplete_correto` — `email` e `current-password`;
- `test_login_nao_autentica_apenas_renderiza` — POST não cria sessão autenticada;
- `test_login_alternador_aponta_para_cadastro` — movido de `CadastroViewTests` para
  `LoginViewTests`, apenas para organizar a suíte.

Todos passaram já na primeira execução após o GREEN.

## Home — visitante e usuário autenticado

A rota `/` (`name="inicio"`) agora diferencia as experiências com `request.user.is_authenticated`.
Os **dois testes antigos** de `HomeViewTests` (que esperavam pins e cartão de ocorrência) foram
substituídos: a nova especificação não permite dados simulados apresentados como reais. Os
**18 testes já existentes** de login e cadastro não foram alterados.

**Novos testes (9):**

- `HomeVisitanteTests` — 5 testes: template/mensagem, links de Entrar/Cadastrar, Registrar
  levando ao login, estado vazio do mapa sem dados fictícios e ausência de ações restritas.
- `HomeAutenticadoTests` — 4 testes: saudação com o nome, ações e acessos, ausência de links de
  login/cadastro e logout por POST que retorna à Home.

**RED** — comando:

```powershell
.\.venv\Scripts\python.exe manage.py test frontend.test_views.HomeVisitanteTests frontend.test_views.HomeAutenticadoTests
```

Saída real:

```text
FFFFF.FFE
ERROR: test_saida_usa_post_e_encaminha_para_home
django.urls.exceptions.NoReverseMatch: Reverse for 'logout' not found.
AssertionError: False is not true : Template 'includes/home_mapa.html' was not a template used...
AssertionError: False is not true : Couldn't find 'Nenhuma ocorrência publicada ainda.'
AssertionError: 6 != 0 : 'href="#"' unexpectedly found...
Ran 9 tests in 1.546s

FAILED (failures=7, errors=1)
```

Ocorreram 7 falhas e 1 erro; um teste já passava
(`test_autenticado_nao_ve_links_de_login_e_cadastro`).

**GREEN** — `home_view` passa `saudacao` com `first_name` ou username; rota `sair/` com
`LogoutView` (aceita somente POST); `inicio.html` com os dois estados; include
`includes/home_mapa.html` com estado vazio e controle de localização desabilitado; novas classes
em `app.css`; logotipo compartilhado passou a apontar para `/`. Resultado: `Ran 9 tests ... OK`.

**REFACTOR** — apenas CSS: a navegação horizontal do desktop foi trazida para perto do
cabeçalho com `order`. Nenhuma lógica foi extraída. Não há métricas, notificações nem ocorrências
fictícias: recursos sem backend aparecem desabilitados ou como âncoras para seções de estado
vazio.

## Refinamento mobile-first da Home

Sem reconstruir a página, o ciclo seguinte ajustou o que já existia. Foram **8 testes novos**
(3 no visitante, 1 no autenticado e 4 em `HomeCssTests`) e 4 testes existentes da Home foram
ajustados. Os 18 testes de login/cadastro continuaram intactos.

**RED** — comando:

```powershell
.\.venv\Scripts\python.exe manage.py test frontend.test_views.HomeVisitanteTests frontend.test_views.HomeAutenticadoTests frontend.test_views.HomeCssTests
```

Saída real:

```text
F.FF.....FFF..F..
Ran 17 tests in 1.946s

FAILED (failures=7)
```

As falhas cobriram: estrutura compacta sem `Explore sem precisar entrar`, nota de localização
sem botão inexistente, links/ids dos recursos públicos, contagem de controles desabilitados,
modificadores `home--visitante`/`home--autenticado`, ausência de “Notificações” no autenticado
e a proporção `aspect-ratio: 4 / 3` do mapa.

**GREEN** — um único `home__hero` com ramificação interna; título e descrição mais curtos;
`.home--visitante` / `.home--autenticado`; mapa com `aspect-ratio: 4 / 3`, `min-height: 15rem` e
`max-height: 19rem`; remoção do eyebrow, da nota do CTA, dos botões de Notificações/Perfil no
cabeçalho e do botão de localização; `.home__link` com alvo de 44 px; `disabled` nativo nos
controles realmente indisponíveis (1 no visitante, 4 no autenticado, incluindo o CTA).
Resultado: `Ran 17 tests ... OK`.

**REFACTOR** — a primeira suíte completa encontrou `E501` em uma linha de teste; a linha foi
quebrada e a validação foi repetida. Nenhuma lógica de view, rota ou autenticação mudou neste
ciclo.

Lighthouse na Home pública: acessibilidade `1,0` e boas práticas `1,0`. SEO ficou em `0,75`
apenas por ausência de meta description no `base.html` compartilhado, fora do escopo deste
refinamento.

Medições reais no navegador (iframe com CSS local, 844 px de altura): mapa começando em `y=341`
a 360 px e `y=293` a 390 px (antes: `y=440` e `y=414`); altura do mapa de 240/257/287 px em
360/390/430 px; barra inferior colada ao fundo, 5 itens, menor alvo de toque de 44 px, sem
rolagem horizontal e sem `href="#"`. No desktop (1000 px) a navegação é `static`, horizontal e
fica entre o cabeçalho e o hero.

## Mapa interativo com Leaflet e OpenStreetMap

O SVG estático foi substituído por um contêiner Leaflet com tiles do OpenStreetMap. A região
inicial passou a vir de `MAPA_PADRAO` em `setup/settings.py` (inicialmente São Paulo/SP, ajustada
para Brasília/DF em `180f252`) e é exposta à view por `configuracao_mapa()`, sem nenhum dado de
ocorrência. O `MAPA_PADRAO_FALLBACK` duplicado em `frontend/views.py` foi removido: a configuração
da view agora tem uma única fonte de verdade. Foram **13 testes novos**
(5 de renderização/configuração no visitante, 1 no autenticado, 1 de CSS e 4 estáticos do JS).

**RED** — comando:

```powershell
.\.venv\Scripts\python.exe manage.py test frontend.test_views.HomeVisitanteTests frontend.test_views.HomeAutenticadoTests frontend.test_views.HomeCssTests frontend.test_views.HomeMapaJsTests
```

Saída real: `.F..FFFF........F..F...E` — `Ran 23 tests in 2.339s`,
`FAILED (failures=7, errors=1)`. O erro era o arquivo `static/js/home_mapa.js`, ainda inexistente.

**GREEN** — `base.html` ganhou os blocos `extra_head`/`extra_scripts`; Leaflet 1.9.4 é carregado
**uma única vez** via unpkg com SRI; `inicio.html` registra o canvas, o status e o JSON de
configuração; `home_mapa.js` inicializa o mapa, adiciona tiles do OSM, controles de zoom, botão
"Minha localização" sob demanda e a interface `atualizarOcorrencias()` para o contrato futuro
(`latitude`, `longitude`, `tipo`, `data`, `status`). Resultado: `Ran 27 tests ... OK`.

**REFACTOR (403 nas tiles)** — durante os testes manuais, o servidor do OSM chegou a devolver
`403 — Access blocked` por volume de requisições. Verifiquei com `curl` que os endpoints respondiam
`200` com qualquer `Referer`, confirmando bloqueio transitório por rate limiting. Acrescentei
`referrerPolicy: "no-referrer"` e um fallback automático para CARTO (`light_all`, também baseado
em dados OSM) após 3 `tileerror`s. Novo RED: `Ran 6 tests ... FAILED (failures=2)`;GREEN:
`Ran 29 tests ... OK`. Um teste corrigiu a asserção para o nome real da API do Leaflet,
`removeLayer`. (O `referrerPolicy: "no-referrer"` foi removido depois; ver a seção “Correção da
política de tiles”.)

Testes manuais no navegador (Chromium, servidor local `runserver`): Leaflet `1.9.4`, 10 tiles
carregadas, 1 CSS e 1 JS, centro inicial `(-23.5505, -46.6333)`, zoom `13`. Zoom `14 → 15 → 14`
e `panBy` alteraram o centro. Localização negada manteve o mapa utilizável; localização simulada
com sucesso centralizou em `(-15.7939, -47.8828)` e desenhou o marcador. Uma ocorrência de teste
gerou o popup `Iluminação — 19/11/2026 · Aberto — (-23.55000, -46.63000)` e ocultou a mensagem
de estado vazio. Ao simular 3 `tileerror`s, o mapa trocou para CARTO preservando marcadores e
atribuição (`© OpenStreetMap © CARTO`); as 10 tiles do provedor alternativo carregaram sem falha.
Lighthouse: acessibilidade `1,0`, boas práticas `1,0`, SEO `0,8` (sem meta description no
`base.html`, fora do escopo).

Medições em 360/390/430 px: mapa de 240/257/287 px de altura, sempre dentro da área, sem
rolagem horizontal, com controles de zoom e atribuição visíveis; 14 tiles carregadas em cada
largura; barra inferior fixa e 5 itens de navegação.

**REFACTOR (alvo de toque)** — a medição inicial mostrou 30 px nos controles de zoom: o
`leaflet.css` é carregado depois do `app.css` e sua regra `.leaflet-touch .leaflet-bar a` tem a
mesma especificidade que a nossa. Novo RED no `HomeCssTests` (`Ran 5 tests ... FAILED (failures=1)`)
e correção com `.home-mapa__area.leaflet-container .leaflet-bar a`, de maior especificidade.
_verificação no navegador: zoom e "Minha localização" com 44 px de altura/largura._

## Simplificação da Home e mapa em página própria

A home deixou de ser uma tela de monitoramento: agora só apresenta o sistema e encaminha para as
áreas disponíveis. O mapa permanece integralmente funcional em `/mapa/`. Foram **10 testes novos**
(6 de `MapaViewTests`, 4 de cartões/ausência de Leaflet na home), vários testes antigos da Home
foram reescritos e 2 testes de CSS de navegação foram substituídos.

**RED** — comando:

```powershell
.\.venv\Scripts\python.exe manage.py test frontend.test_views.HomeVisitanteTests frontend.test_views.HomeAutenticadoTests frontend.test_views.MapaViewTests frontend.test_views.HomeCssTests frontend.test_views.HomeMapaJsTests
```

Saída real: `FEF.....EF..FF..EEEEEEF...F......` — `Ran 33 tests in 2.846s`,
`FAILED (failures=7, errors=8)`. Os erros eram `NoReverseMatch` para o nome `mapa`, ainda
inexistente, e os `reverse()` nos testes que tentavam acessá-lo.

**GREEN** — `urls.py` ganhou `path("mapa/", views.mapa_view, name="mapa")`; `mapa_view` passou a
fornecer `mapa_config`; `usuarios/mapa.html` concentra os blocos Leaflet e reutiliza
`includes/home_mapa.html`; `inicio.html` perdeu o mapa, os acessos rápidos, as seções provisórias
e a navegação inferior, ganhando dois CTAs e três cartões. Resultado: `Ran 33 tests ... OK`.

**REFACTOR** — a suíte completa apontou `F401` (`import re` sem uso); removido, a suíte ficou com
51 testes e `ruff` limpo. Depois, ao medir o navegador, o logotipo compartilhado tinha 40 px de
alvo de toque: novo teste em `HomeCssTests` (com regex restrita ao bloco `.marca`, depois de uma
primeira versão frouxa que passou indevidamente — `Ran 6 tests ... FAILED (failures=1)`) e
`min-height: 2.75rem` aplicado à `.marca`. Resultado final: `Ran 34 tests ... OK` no recorte.

Verificação no navegador: a home tem 0 folhas/scripts Leaflet, 0 canvas de mapa, 3 cartões,
2 CTAs, 2 controles desabilitados e nenhuma barra inferior. Em 360/390/430 px os cartões ficam
empilhados (136 px cada) e o mapa em `/mapa/` mede 246/269/299 px de altura — sem rolagem
horizontal em nenhuma largura. A 1000 px os três cartões ficam na mesma linha. Em `/mapa/`:
Leaflet `1.9.4`, 1 CSS + 1 JS, 10 tiles carregadas, zoom 13, botão de localização e link de
volta ao início, sem erros de console.

## Home elegante com Tailwind (ajuste visual)

Neste ciclo não houve TDD extenso: o professor pediu apenas uma quantidade razoável de testes, não
um teste por detalhe visual. Foram mantidos os testes existentes e acrescentados **2 testes de
guarda** (`TailwindFrontendTests`): um confirma o Tailwind via CDN com a paleta verde/creme e outro
confirma os textos/elementos estruturais da nova home. As duas asserções de título que exigiam uma
frase contígua foram ajustadas para verificar os trechos, já que o realce usa `<span>`.

A home foi refeita a partir do layout enviado pelo usuário: cabeçalho com marca e Entrar/Cadastrar,
eyebrow em pílula, título com “por aqui.” em verde, descrição, dois CTAs, nota “Pequenas atitudes.
Grandes mudanças.”, ilustração vetorial de ruas em verde/creme (`includes/arte_urbana.html`),
seção com kicker/título e três cartões com ícone+seta, e rodapé. O azul da referência foi trocado
pelos tokens do projeto. O Tailwind foi adicionado em `base.html` com `preflight: false`; login,
cadastro, autenticação e `/mapa/` não foram alterados.

Verificação no navegador: Tailwind ativo (`window.tailwind`), hero em duas colunas e cartões em
três colunas a 1000 px; em 360/390/430 px tudo empilha, sem rolagem horizontal e com alvo mínimo
de 44 px. `/login/` mantém o formulário grid e o campo com 40 px. Nenhum erro de console.

A pedido, o mesmo padrão foi aplicado a `/mapa/` sem novo ciclo TDD: `mapa.html` e
`includes/home_mapa.html` ganharam utilitários verdes/creme, mantendo 1 CSS + 1 JS do Leaflet
(`1.9.4`), zoom/pan, 44 px nos controles e nenhuma duplicação. A 1000 px o canvas mede 835×320 px
dentro de um painel arredondado; em 360/390/430 px mede 240/240/266 px de altura, sem rolagem
horizontal, com os controles de zoom em 44 px e 8 tiles carregadas.

## Correção da política de tiles

Revisão do `home_mapa.js` apontou dois problemas no carregamento dos tiles:

1. `referrerPolicy: "no-referrer"` impedia o navegador de enviar o `Referer` nas requisições de
   tiles, contrariando a política de uso do servidor público do OpenStreetMap (que pede para a
   aplicação se identificar quando possível). A configuração foi removida dos dois provedores.
2. O endpoint do OSM usava o formato antigo com subdomínios (`{s}.tile.openstreetmap.org`); foi
   trocado pelo recomendado `https://tile.openstreetmap.org/{z}/{x}/{y}.png`.
3. O fallback para CARTO continua, mas apenas como recurso para **falha técnica** (`tileerror`).
   Um bloqueio por política pode responder `200` com uma imagem de aviso; nesse caso o Leaflet
   dispara `tileload`, não `tileerror`, e trocar de provedor não resolve a causa.
4. `base.html` passou a declarar `<meta name="referrer" content="strict-origin-when-cross-origin">`.
   No navegador embutido usado na verificação, o padrão do Electron enviava `Referer` vazio mesmo
   sem `no-referrer` nas imagens; com a meta explícita, o cabeçalho passou a conter a origem da
   aplicação (`http://127.0.0.1:8024/`). Isso vale para todos os provedores de tiles.

Sem novo ciclo TDD: o teste de guarda do JS foi reescrito para exigir o endpoint sem subdomínios e
a ausência de `referrerPolicy`/`no-referrer`, e o teste do `base.html` passou a cobrir a meta de
referrer. A suíte segue com 54 testes.

Verificação no navegador: 8 tiles carregadas (`200`, `image/png`) apenas em
`tile.openstreetmap.org`, nenhuma com atributo `referrerpolicy`, e `Referer` igual à origem da
página. Nenhum erro de console.

## Interface de exploração do mapa

A pedido, `/mapa/` deixou de ser um componente dentro de um cartão e virou tela de exploração.
Na sequência, a reformulação visual aproximou a página da referência anexada: painel branco de
28 px de raio ocupando 90% da largura útil, sidebar de filtros de 25% separada por linha vertical
suave, barra superior com busca “Buscar região, bairro ou endereço...” e “Minha localização”,
canvas de 520/550 px no desktop e 416 px no celular, cartão flutuante à direita no desktop e
inferior no celular, e legenda abaixo do mapa. O cabeçalho usa exatamente o eyebrow, o título e o
subtítulo pedidos.

Os filtros são “Tipo de ocorrência”, “Período” e “Status”, com “Limpar filtros” e “Aplicar filtros”.
Os pinos `L.divIcon` passaram a distinguir buraco, iluminação, lixo e calçada. O cartão só aparece
para uma ocorrência real selecionada e mostra categoria, título, local, data, status, descrição e
os botões desabilitados “Ver detalhes” e “Acompanhar” — não há rota ou ação fictícia. Nenhum dado,
número, imagem ou estatística foi inventado; `configuracao_mapa()` continua entregando
`"ocorrencias": []` e o estado vazio permanece bem apresentado sobre o mapa.

TDD mantido no mínimo razoável: nenhum teste novo foi criado para detalhe estético. Apenas dois
testes de guarda existentes foram ajustados ao novo texto/altura e um teste da API do JS passou a
verificar os novos seletores e categorias. O teste de tiles continua verificando a ordem OSM →
CARTO, a ausência de `referrerPolicy`/`no-referrer` e a presença de `tileerror`/`tileload`; a
tentativa de usar CARTO Positron como principal foi revertida a pedido. Também foi removida a
mensagem inicial “A localização é opcional; o mapa funciona sem ela.” — o elemento
`data-mapa-status` permanece vazio e sem texto visível, apenas como região `aria-live` para
feedback eventual da geolocalização. Os blocos “403 Access blocked” das capturas eram imagens de
erro do servidor do OSM; com o `Referer` corrigido, a verificação carregou 12 tiles com `200`, sem
mensagem de bloqueio.

Verificação no navegador em viewport desktop de 1440 px: painel 1140×709 px, sidebar 285 px,
coluna do mapa 855 px, canvas 807×550 px com raio de 20 px, busca e botões com 44 px de altura,
sem rolagem horizontal e sem erro de console. Injetando quatro ocorrências apenas na sessão do
navegador pela API pública, a contagem tornou-se “4 ocorrências”, surgiram quatro pinos com classes
por categoria e o cartão mostrou todos os campos, incluindo descrição, com `Ver detalhes` e
`Acompanhar` desabilitados. Filtro por categoria e busca por bairro reduziram para 1 e
“Limpar filtros” restaurou 4; “Aplicar filtros” também fecha o painel no celular. Em 360/390/430 px
o canvas mediu 416 px, os filtros abriram por botão com `aria-expanded`, o cartão apareceu na parte
inferior sem cobrir todo o mapa e não houve rolagem horizontal.

## Verificação final

Comandos executados a partir de `backend/` (Python 3.11.9, Django 5.2.19, pytest 9.2.0):

```powershell
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\python.exe -m pytest
```

O relatório de cobertura é produzido automaticamente pelo pytest porque `backend/pyproject.toml`
define em `[tool.pytest.ini_options]`:

```toml
addopts = "--cov=. --cov-report=term-missing --cov-fail-under=80"
```

Saída consolidada:

```text
python manage.py test    → Ran 55 tests — OK
python manage.py check   → System check identified no issues (0 silenced).
ruff check .             → All checks passed!
pytest                   → 55 passed in 5.58s
TOTAL                    → 479 statements, 2 miss, 99% (99.58%)
```

**Interpretação da cobertura:** os 99,58% (479 instruções, 2 não executadas; no ciclo do cadastro
eram 99,04% — 209 instruções, 2 não executadas) representam a proporção de **instruções de código
executadas** pelos testes no escopo analisado. Esse indicador complementa, mas não substitui, a
verificação dos comportamentos e das regras de negócio. A meta mínima é 80%, definida em
`docs/FRONTEND.md`.

## Observação sobre o histórico no GitHub

Cada ciclo foi registrado em um commit junto com o código final: `5f405b1` (cadastro) e
`2a5672f` (login). Isso é intencional: os ciclos reais aconteceram nesta sessão, mas não foi
possível gerar três commits cronológicos distintos sem reconstruir artificialmente o histórico.
Os ajustes de rigor documental deste texto são registrados em commit posterior. Os trechos acima
são as saídas reais dos comandos executados durante o desenvolvimento.

As seções seguintes são evidências **históricas da branch `feature/admin`**, preservadas porque
documentam os ciclos reais do painel e da central de notificações. Os totais de suíte mencionados
nelas refletem o estado daquela branch na ocasião — sem as estatísticas da `feature/frontend`.
Os resultados da integração final estão registrados ao final deste documento.

## Painel administrativo (`/administracao/`)

Para a interface administrativa foi mantido o **mínimo TDD solicitado**, não um teste por
detalhe estético. Foram escritos **17 testes** em `backend/administracao/tests/test_views.py`
antes da criação da rota, da view, dos templates e do JavaScript. Após o GREEN, dois testes que
verificavam detalhes de implementação (contexto da view e API pública do JavaScript) foram
removidos, restando **15 testes** nessa etapa — o menor conjunto que ainda cobre acesso,
estrutura das quatro abas, conteúdo visual e a natureza não persistente do script.

### RED

Comando executado em `backend/`:

```powershell
.\.venv\Scripts\python.exe manage.py test administracao.tests.test_views
```

Saída relevante:

```text
NoReverseMatch: 'administracao' is not a registered namespace
FileNotFoundError: ...\backend\static\js\admin.js
Ran 14 tests in 4.834s

FAILED (errors=14)
Found 17 test(s).
```

Os 17 testes existiam, mas os 3 testes estáticos do JS não chegaram a rodar porque o
`setUpClass` falhou ao tentar ler `admin.js`, ainda inexistente. Os demais falharam porque
`administracao:painel` não estava registrado no roteamento. Nenhum arquivo de produção do app
havia sido implementado nesse momento.

### GREEN

Implementação mínima para atender aos testes:

- `administracao` registrado em `INSTALLED_APPS` e `path("administracao/", include(...))` em
  `setup/urls.py`, sem tocar nas rotas existentes nem no `/admin/` nativo;
- `painel_view` com `@login_required(login_url="login")` e checagem provisória de `is_staff`,
  devolvendo `HttpResponseForbidden` (403) ao usuário comum;
- `painel.html` com quatro abas ARIA e os includes `relatorios.html`, `configuracoes.html`,
  `ocorrencias.html` e `usuarios.html`, todos com estados vazios e ações desabilitadas;
- `static/js/admin.js` apenas para alternar abas por clique, sem requisição, persistência ou
  submissão.

Saída do mesmo comando:

```text
Ran 17 tests in 4.726s

OK
Found 17 test(s).
System check identified no issues (0 silenced).
```

### REFACTOR / simplificação máxima

Com os testes verdes, a solução foi reduzida ao menor conjunto que ainda atende à base TDD:

1. `assertContains` da página 403 passou a informar `status_code=403` — a página estava correta,
   a asserção é que presumia HTTP 200.
2. As verificações de “sem formulário” e “sem ação” foram limitadas ao painel correspondente,
   em vez de varrer a página inteira (onde existe o formulário real de logout).
3. O scaffold vazio `administracao/tests.py` foi removido: coexistindo com o pacote
   `administracao/tests/`, ele quebrava a descoberta completa com
   `ImportError: 'tests' module incorrectly imported ...`. Nenhuma lógica de produção mudou.
4. A pedido, a solução foi enxugada: o template customizado `acesso_negado.html` foi substituído
   por um `HttpResponseForbidden` direto; `views.py` perdeu as constantes `ABAS` e
   `STATUS_OCORRENCIAS` e todo o contexto extra (os status agora são texto fixo no template);
   `admin.js` ficou só com a alternância por clique, sem navegação por teclado, guarda dupla ou
   API pública. Os dois testes que cobriam esses detalhes de implementação foram removidos,
   chegando a 15 testes. Nenhum comportamento exigido pela base TDD foi perdido.

Verificação após a simplificação:

```text
python manage.py test administracao.tests.test_views → Ran 15 tests — OK
python manage.py test                    → Ran 72 tests — OK
python manage.py check                   → System check identified no issues (0 silenced).
ruff check .                             → All checks passed!
pytest                                   → 84 passed, 38 subtests passed in 16.08s
TOTAL (pytest-cov)                       → 692 statements, 1 miss, 99% (99.86%)
```

O comando `pytest` também executa os testes unitários de `usuarios/tests/`, por isso o total é
maior que o do `manage.py test`. A cobertura continua acima da meta de 80% definida em
`docs/FRONTEND.md`.

Verificação manual complementar (fora do TDD): login com usuário `is_staff` temporário,
carregamento de `/administracao/` e de `admin.js` com HTTP 200, ausência de erros no console e
troca de abas por clique. O usuário temporário foi removido ao final.

## Navegação entre a tela principal e o painel

Pedido posterior: o usuário precisa de uma saída visível da tela principal e, quando for
administrador, de um botão que leve ao painel criado. Mais uma vez o ciclo foi RED → GREEN:

### RED

Foram escritos 4 testes antes de tocar nos templates:

- 3 em `backend/frontend/test_views.py` (`HomeVinculoAdministracaoTests`): administrador vê
  `href="/administracao/"` e o rótulo “Administração”; usuário comum e visitante não veem;
- 1 em `backend/administracao/tests/test_views.py`: o painel oferece “Voltar ao início”.

```powershell
.\.venv\Scripts\python.exe manage.py test administracao.tests.test_views frontend.test_views.HomeVinculoAdministracaoTests
```

```text
FAIL: test_painel_oferece_voltar_ao_inicio_e_saida
AssertionError: False is not true : Couldn't find 'Voltar ao início' ...
FAIL: test_administrador_ve_botao_para_o_painel
AssertionError: False is not true : Couldn't find 'href="/administracao/"' ...
Ran 19 tests in 5.448s
FAILED (failures=2)
```

### GREEN

- `usuarios/inicio.html`: botão **Administração** dentro de `{% if user.is_staff %}`, usando
  `administracao:painel`; o botão **Sair** (POST real em `/sair/`) ganhou ícone para ficar mais
  visível, sem deixar de ser o mesmo formulário de logout;
- `painel.html`: link **Voltar ao início** para `{% url 'inicio' %}` no cabeçalho, ao lado de
  **Sair**. Nenhuma view, URL ou autenticação foi alterada.

```text
Ran 19 tests in 5.448s
OK
```

### Verificação final

```text
python manage.py test administracao.tests.test_views → Ran 16 tests — OK
python manage.py test                    → Ran 76 tests — OK
python manage.py check                   → System check identified no issues (0 silenced).
ruff check .                             → All checks passed!
pytest                                   → 88 passed, 38 subtests passed in 17.29s
TOTAL (pytest-cov)                       → 713 statements, 1 miss, 99% (99.86%)
```

Verificação manual: com usuário `is_staff` temporário, a home mostrou **Administração** e
**Sair**; o clique em **Administração** abriu `/administracao/`; **Voltar ao início** retornou à
home; **Sair** fez POST em `/sair/` e voltou para a home já como visitante, sem erros no console.
O usuário temporário foi removido ao final.

## Central de notificações (`/notificacoes/`)

Nesta branch (`feature/notificacoes`) o ciclo foi RED → GREEN, com testes escritos antes da view,
dos templates, da rota, do JavaScript e da alteração no cartão da home. O conjunto final tem
**12 testes** em `backend/usuarios/tests/test_notificacoes.py` (originalmente em
`backend/notificacoes/tests/test_views.py`, movidos na reorganização) e **2 testes** em
`frontend.test_views.HomeAlertasTests` (a navegação); dois testes antigos da home foram ajustados
porque **Alertas** deixou de ser desabilitado (visitante: 2 → 1; autenticado: 3 → 2).

### RED (arquitetura original)

O comando abaixo registra o RED real, executado quando a tela ainda usava o app independente
`notificacoes`, removido depois na reorganização.

```powershell
.\.venv\Scripts\python.exe manage.py test notificacoes.tests.test_views frontend.test_views.HomeAlertasTests
```

```text
KeyError: 'notificacoes'
django.urls.exceptions.NoReverseMatch: 'notificacoes' is not a registered namespace
FileNotFoundError: ...\backend\static\js\notificacoes.js
Ran 14 tests in 4.824s

FAILED (errors=13)
```

Os 14 testes foram escritos antes da implementação. O RED apresentou 13 erros, incluindo
`NoReverseMatch` (`notificacoes` ainda não era namespace registrado), templates ausentes e
`FileNotFoundError` no `setUpClass` dos testes do JavaScript. O redirecionamento de visitante
também dependia da rota nova e só passou a ter o status 302 correto no GREEN.

As falhas cobriam: visitante redirecionado com `next`, usuário comum sem `is_staff`,
renderização com `base.html`, três abas com ARIA, três includes, aba inicial visível, script
carregado, badge **Alertas** ativo, estados vazios, link do mapa, botão desabilitado sem
formulário, interação por clique/teclado e ausência de `fetch` ou storage.

### GREEN (arquitetura original)

- app `notificacoes` registrado em `INSTALLED_APPS` e incluído em `setup/urls.py` como
  `path('notificacoes/', include('notificacoes.urls'))`;
- `painel_view` com `@login_required(login_url="login")` e `render` simples;
- `painel.html` e três includes com os estados vazios pedidos;
- `static/js/notificacoes.js` com clique, setas, Home/End e ARIA — apenas visual;
- cartão **Alertas** da home transformado em link para `notificacoes:painel`.

```text
Ran 14 tests in 3.848s
OK
```

### REFACTOR

Correção de um detalhe de HTML encontrado na validação: a abertura em `<a>` do cartão **Alertas**
ainda era fechada com `</button>`. O fechamento foi ajustado para `</a>`; uma linha longa do teste
do JS foi quebrada para atender ao Ruff. Nenhuma lógica, modelo ou regra foi alterada.

### Verificação final

```text
python manage.py test                    → Ran 83 tests — OK
python manage.py check                   → System check identified no issues (0 silenced).
ruff check .                             → All checks passed!
pytest                                   → 83 passed, 29 subtests passed in 15.88s
TOTAL (pytest-cov)                       → 679 statements, 0 miss, 100%
```

A adição de `usuarios/tests/__init__.py` foi necessária para que o `manage.py test` descobrisse
os testes da nova localização; isso também passou a incluir os testes unitários de autenticação e
cadastro que já existiam em `usuarios/tests/`.

### Reorganização para `usuarios`

Pedido posterior: manter a funcionalidade dentro do app existente `usuarios`, sem app
independente. Não houve novo ciclo RED: foi uma movimentação de arquivos com os mesmos testes,
adaptados às novas referências.

- view transferida para `usuarios/views.py` como `notificacoes_view`;
- rota registrada no `frontend/urls.py` já existente:
  `path("notificacoes/", usuarios_views.notificacoes_view, name="notificacoes")`;
- templates em `usuarios/templates/usuarios/notificacoes.html` e
  `usuarios/templates/usuarios/includes/{alertas,favoritos,preferencias}.html`;
- testes em `usuarios/tests/test_notificacoes.py`;
- `{% url 'notificacoes' %}` substituiu `{% url 'notificacoes:painel' %}` na home;
- app `notificacoes` removido, sem registro em `INSTALLED_APPS` ou `setup/urls.py`;
- `static/js/notificacoes.js` preservado.

```powershell
.\.venv\Scripts\python.exe manage.py test usuarios.tests.test_notificacoes frontend.test_views.HomeAlertasTests
python manage.py test
```

**Pendências de integração:** recebimento real de notificações, favoritar ocorrências no mapa,
lista de tipos e o salvamento das preferências. Não existe model, migration, API, `fetch`, dado
fictício ou persistência simulada nesta entrega.

## Login mais limpo

Pedido posterior: retirar o link “Ver mapa de ocorrências” da tela de login. O teste
`LoginViewTests.test_login_page_has_essential_content` foi alterado primeiro para exigir a ausência
do texto e do `href="/mapa/"`.

### RED

```powershell
.\.venv\Scripts\python.exe manage.py test frontend.test_views.LoginViewTests.test_login_page_has_essential_content
```

```text
FAIL: test_login_page_has_essential_content
AssertionError: 1 != 0 : 'Ver mapa de ocorrências' unexpectedly found ...
Ran 1 test in 0.015s

FAILED (failures=1)
```

### GREEN

O `<a class="ligacao acesso__visitante">` foi removido de `usuarios/login.html`; as regras CSS
`.acesso__visitante` (base e media query) e a referência no `DESIGN_SYSTEM.md` também foram
removidas. O formulário, o alternador Entrar/Criar conta e as mensagens de apoio permanecem.

```text
Ran 1 test in 0.012s
OK
```

Verificação final: `python manage.py test` → **Ran 83 tests — OK**; `python manage.py check` →
sem problemas; `ruff check .` → `All checks passed!`.

## Conciliação `feature/admin` + `origin/feature/frontend`

Os números acima são históricos de cada branch. Ao integrar o painel administrativo com a
central de notificações, os conflitos ocorreram apenas em `frontend/test_views.py` e nos três
documentos. A resolução manteve **as duas classes de teste da home** (Administração e Alertas)
e **as duas seções de documentação**, renumerando as regras do design system para 16–18 e a
seção do `FRONTEND.md` para 12. Nenhuma lógica de produção foi alterada na conciliação.

```text
python manage.py test → Ran 102 tests — OK
python manage.py check → System check identified no issues (0 silenced).
ruff check .          → All checks passed!
```

## Integração final na `feature/admin`: frontend com estatísticas

A integração foi aplicada na branch `feature/admin`, que já contém o painel administrativo e a
central de notificações. Dela foram trazidas da `feature/frontend` as estatísticas: view, rota,
template, script e testes. Os conflitos ocorreram em `frontend/test_views.py`,
`docs/DESIGN_SYSTEM.md`, `docs/FRONTEND.md` e `docs/TDD_EVIDENCE.md` e foram resolvidos
manualmente: nenhum `--ours`/`--theirs` foi aplicado a arquivo inteiro.

Na resolução da suíte do frontend foram preservados os testes de login, cadastro, home, mapa e
**estatísticas**, além das contagens originalmente associadas à home. Com Alertas e Estatísticas
voltando a ser links reais, essas contagens passaram de 2 para 0 no visitante e de 3 para 1 no
autenticado, e surgiu `test_cartao_estatisticas_aponta_para_rota_real`. Foram incorporadas
`HomeVinculoAdministracaoTests` e `HomeAlertasTests`, além dos testes do painel e das
notificações. O link “Ver mapa de ocorrências” foi removido do login e a regra CSS
`.acesso__visitante` foi limpa. Nenhum modelo, migration, banco ou fluxo de autenticação foi
alterado.

Correção posterior: `notificacoes.js` e `admin.js` passaram a alternar também as classes visuais
das abas (`bg-verde-escuro`/`text-white` na ativa, `bg-white`/`text-verde-escuro` nas inativas)
junto com `aria-selected`; antes, só o estado ARIA mudava e a aba Notificações continuava verde.
Cada script ganhou um teste que verifica essa troca de classes.

Comandos executados em `backend/` após a resolução (Python 3.11.9, Django 5.2.19,
pytest 9.2.0):

```powershell
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\ruff.exe check .
```

```text
manage.py test                → Ran 115 tests — OK
manage.py check               → System check identified no issues (0 silenced).
pytest                        → 115 passed, 75 subtests passed in 22.13s
pytest-cov                    → 891 statements, 0 miss, 100% (meta: 80%)
makemigrations --check        → No changes detected
ruff check .                  → 1 problema pré-existente (E501 no comentário da linha 140 de
                                frontend/views.py), fora da área administrativa
```

Os dois runners encontram os mesmos 115 testes porque `usuarios/tests/__init__.py` foi
preservado nesta branch, permitindo que o runner do Django descubra também os testes unitários de
`usuarios/`. Os números das seções anteriores não foram reescritos: correspondem ao estado das
branches na ocasião em que cada comando foi executado.

## Revisão de textos visíveis ao usuário

Todas as páginas e componentes foram revisados: login, cadastro, home (visitante e autenticada),
mapa, estatísticas, notificações, administração e suas quatro abas, além de `base.html`, logo,
ilustrações e cartões compartilhados. Não existe página de perfil nem de registro de ocorrências
neste projeto: o registro aparece apenas como CTA desabilitado na home e os detalhes do mapa têm
ações desabilitadas.

Foram removidos da interface os avisos “Integração pendente”, “Integrações pendentes”,
“Interface visual com integrações pendentes” e “Aguardando integração”, além das frases sobre
backend, prévia da interface, salvamento em etapa futura e futura integração. Os títulos
explicativos dos controles desabilitados também foram removidos; os controles continuam
`disabled`. Os status das ocorrências, os textos de erro, sucesso, validação e localização foram
preservados. As pendências técnicas passaram a constar apenas em `FRONTEND.md` e
`DESIGN_SYSTEM.md`.

Os testes que verificavam os textos antigos foram atualizados e ganharam asserções de ausência
dos termos internos; a cobertura permaneceu em 100%.

```text
manage.py test                → Ran 119 tests — OK
manage.py check               → System check identified no issues (0 silenced).
pytest                        → 119 passed, 89 subtests passed in 23.61s
pytest-cov                    → 923 statements, 0 miss, 100% (meta: 80%)
makemigrations --check        → No changes detected
ruff check .                  → 1 problema pré-existente (E501 no comentário da linha 140 de
                                 frontend/views.py)
git diff --check              → sem erros
```
