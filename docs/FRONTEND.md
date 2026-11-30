# Frontend — Métodos e Ferramentas

> Proposta do time de frontend. Pode mudar conforme o grupo decidir.

## 1. Arquitetura

**Server-Side Rendering com Django Templates + "ilhas" de JavaScript.**

- Cada tela é uma view do Django que renderiza um template HTML.
- JavaScript só entra onde há real necessidade: **mapa**, **gráficos de estatísticas** e **captura de GPS**.
- Não há API separada entre back e front. Os dados chegam ao JavaScript pelo filtro nativo `json_script` do Django (já protegido contra XSS):

```django
{{ ocorrencias|json_script:"dados-ocorrencias" }}
<script>
  const ocorrencias = JSON.parse(
    document.getElementById("dados-ocorrencias").textContent
  );
</script>
```

- Se algum filtro precisar atualizar sem recarregar a página, usamos uma view simples com `JsonResponse` (sem Django REST Framework).

## 2. Bibliotecas

Todas carregadas por CDN: **sem Node, sem npm e sem etapa de build**.

| Biblioteca | Uso | Licença |
|---|---|---|
| [Django Templates](https://docs.djangoproject.com/en/5.2/topics/templates/) | Renderização das telas | BSD-3 |
| [Tailwind CSS](https://tailwindcss.com/) | Estilo e layout responsivo | MIT |
| [Leaflet](https://leafletjs.com/) | Mapa de ocorrências | BSD-2 |
| [OpenStreetMap](https://www.openstreetmap.org/) | Imagens (tiles) do mapa | ODbL (exige atribuição no mapa) |
| [Chart.js](https://www.chartjs.org/) | Gráficos de estatísticas | MIT |
| [Vue 3](https://vuejs.org/) (opcional, via CDN) | Só em ilhas que precisarem de reatividade | MIT |

APIs nativas do navegador:

- `navigator.geolocation`: posição GPS ao registrar uma ocorrência.

## 3. Estrutura de pastas

```text
backend/
├── templates/
│   ├── base.html            # layout comum (menu, Tailwind, blocos)
│   └── <app>/<tela>.html    # uma pasta por app do Django
└── static/
    ├── js/
    │   ├── mapa.js          # ilha do mapa (Leaflet)
    │   ├── estatisticas.js  # ilha dos gráficos (Chart.js)
    │   └── gps.js           # captura de localização
    └── css/
        └── app.css          # só o que o Tailwind não cobrir
```

Regras:

- Sem `<script>` com lógica dentro do HTML; a lógica fica em `static/js/`. O template só entrega os dados (`json_script`).
- Todo template estende `base.html`.

## 4. Telas

| Tela | Ilha JS | Observação |
|---|---|---|
| Registrar ocorrência | GPS | Tipo escolhido de uma lista definida pelo admin |
| Mapa de ocorrências | Leaflet | Marcadores com tipo e data |
| Detalhe da ocorrência | — | Cartão único abaixo do mapa no celular, sem modal e sem acompanhar |
| Estatísticas | Chart.js | Por região e evolução no tempo |
| Minhas notificações | — | Lista dentro do site, com contador no menu |
| Alertas por área/tipo | Leaflet (opcional) | Escolher área e tipos de ocorrência |
| Administração e relatório | — | Base no Django Admin |

## 5. Responsividade (mobile-first)

- O sistema deve rodar no celular. Cada tela é desenhada primeiro para a largura do celular e depois expandida com os prefixos do Tailwind (`md:`, `lg:`).
- Teste no computador: DevTools (`F12`) → modo dispositivo (`Ctrl+Shift+M`). Também dá para simular a localização em *Sensors*.
- **GPS no celular só funciona em HTTPS ou `localhost`.** Para testar em um celular de verdade, usar um túnel HTTPS (ex.: ngrok).

## 6. Testes (TDD)

- **Framework:** Pytest + `pytest-django` (o mesmo do backend).
- Cada tela tem testes **antes** da implementação, verificando:
  - status da resposta (200, redirecionamento para login, 403/404);
  - template usado (`assertTemplateUsed`);
  - dados enviados ao template (contexto e `json_script`);
  - conteúdo essencial presente no HTML.
- **Cobertura:** `pytest-cov`, meta ≥ 80%. Como as telas são views em Python, elas entram na cobertura.
- O JavaScript fica pequeno e sem regra de negócio; cálculos (estatísticas, filtros) são feitos no Python, onde são testados.

## 7. Padrão de código

| Linguagem | Padrão | Verificador |
|---|---|---|
| Python (views) | PEP 8 | Ruff (já configurado) |
| Templates HTML | Padrão Django | djLint (GPL-3.0, instala via `pip`) — *a confirmar* |
| JavaScript | [Google JavaScript Style Guide](https://google.github.io/styleguide/jsguide.html) | ESLint exige Node — *a decidir com o grupo* |

## 8. Ferramentas de desenvolvimento

- **Editor:** VS Code, com as extensões Python, Ruff, Django e Tailwind CSS IntelliSense.
- **Versionamento:** Git + GitHub, uma branch por funcionalidade (`feature/<nome>`) e Pull Request para a `main`.
- **Gestão:** quadro Scrum/Kanban do grupo, com uma tarefa por tela.
- **Teste no celular:** ngrok (opcional).

## 9. Decisões pendentes

- [ ] Verificador de padrão para templates (djLint?) e para JavaScript.
- [ ] Usar Vue via CDN em alguma ilha ou ficar só com JavaScript puro.
- [ ] Banco: SQLite com latitude/longitude ou PostGIS (afeta como o mapa recebe os dados).

## 10. Estado atual das integrações

**Home (`/`) é de apresentação e navegação.** Segue o layout de referência (cabeçalho, hero com
ilustração vetorial, seção “Explore a plataforma” e rodapé), mas com a identidade verde/creme do
projeto — nenhum azul foi adotado. Dois CTAs (“Criar conta para participar” e “Explorar mapa”) e
três cartões (Mapa, Estatísticas, Alertas). O mapa, os links provisórios e a barra inferior foram
removidos da home; o componente do mapa foi preservado e reutilizado na página própria.

**Tailwind CSS via CDN** é carregado uma vez em `base.html` com `corePlugins: { preflight: false }`
para não alterar as telas de login/cadastro, que continuam em `app.css`. O `tailwind.config`
declara `creme`, `tinta`, `verde`, `verde-escuro`, `salvia`, `borda`, a fonte Nunito e os raios
`botao`/`cartao`. A home, a página `/mapa/` e os includes `arte_urbana.html` e `home_mapa.html`
usam utilitários (`grid`, `md:grid-cols-3`, `gap-*`, `rounded-*`, `bg-salvia/70`, `text-verde`,
etc.); `app.css` mantém tokens, componentes compartilhados, reset e os ajustes específicos do
Leaflet. A ilustração é SVG inline com a paleta do projeto — sem imagem externa e sem dados
simulados.

**Mapa em `/mapa/` (`name="mapa"`), público para visitantes e autenticados.** A página segue a
composição de referência: cabeçalho com marca e “Voltar ao início”, eyebrow “MAPA DE OCORRÊNCIAS”,
título “Explore a cidade.” (com “cidade.” em verde) e subtítulo “Navegue pelo mapa e veja as
ocorrências registradas na sua região.”. Abaixo, um painel branco de cantos de 28 px ocupa 90% da
largura útil e se divide em sidebar de filtros (25%) e área do mapa (75%), separadas por linha
vertical suave; no desktop o painel mediu 1140 px, a sidebar 285 px e o mapa 855 px.

A sidebar traz “Filtros”, “Limpar filtros”, os seletores “Tipo de ocorrência”, “Período” e
“Status” e o botão verde-escuro “Aplicar filtros”. Acima do mapa ficam a busca “Buscar região,
bairro ou endereço...” e o botão “Minha localização”. O canvas tem 520 px no desktop a partir de
`lg` e 550 px em telas grandes (`xl`), com cantos de 20 px; no celular mede 416 px. Marcadores
`L.divIcon` usam ícones verdes por categoria (buracos, iluminação, lixo e calçadas) e, ao selecionar
um marcador real, abre-se **uma única caixa** com categoria, título, local, data, status,
descrição e histórico de atualizações. No desktop ela flutua à direita do canvas; no celular fica
**abaixo do mapa, no fluxo da página**, para que a rolagem da página mostre todo o conteúdo sem
arrastar o mapa. Não há botão “Ver detalhes”, não há segundo modal e não há ação de acompanhar. A
legenda das categorias fica abaixo dessa caixa. Não há gráficos nem estatísticas nesta página.

`mapa.html` carrega
Leaflet `1.9.4` via unpkg com SRI uma única vez (`{% block extra_head %}` /
`{% block extra_scripts %}`) e `static/js/home_mapa.js` inicializa `#home-mapa-canvas`. A região
inicial vem de `MAPA_PADRAO` em `setup/settings.py` (`lat`, `lng`, `zoom`) e é passada como JSON
pela view — sem depender de GPS. Zoom, arrasto e atribuição são reais. Os tiles usam o endpoint
recomendado `tile.openstreetmap.org` (sem subdomínios) como provedor principal e **não** definem
`referrerPolicy`, para que o navegador envie o `Referer` exigido pela política de uso do
OpenStreetMap — `base.html` também declara
`<meta name="referrer" content="strict-origin-when-cross-origin">` para deixar isso explícito. O
CARTO (`light_all`) voltou a atuar apenas em falha técnica (`tileerror`): um bloqueio por política
que responde `200` com imagem de aviso dispara `tileload`, não `tileerror`, e não se resolve trocando
de provedor.

O botão “Minha localização” chama `getCurrentPosition` somente após o clique; permissão negada
ou dispositivo sem GPS apenas atualiza o status, sem interromper o mapa. A mensagem “Nenhuma
ocorrência publicada ainda.” aparece discreta sobre o mapa e não bloqueia a interação; quando
existem dados mas os filtros não retornam nada, o texto muda para “Nenhuma ocorrência com esses
filtros.”.

Não existe ainda modelo, API ou endpoint de ocorrências, estatísticas, alertas ou perfil — e
nenhum foi criado. `configuracao_mapa()` entrega `"ocorrencias": []` e o JS expõe
`window.NossaRua.mapaHome.atualizarOcorrencias(lista)` e `aplicarFiltros()`, prontas para o
contrato futuro com `latitude`, `longitude`, `tipo`, `data` e `status` (mais `bairro`, `endereço`,
`categoria` e `descrição` opcionais). Busca, filtros, contagem e cartão de detalhes funcionam sobre
essa lista; nenhum dado é inventado para preencher o mapa.
Chart.js já é usado na página `/estatisticas/`, com `static/js/estatisticas.js`, sobre dados
vazios até existir o app de ocorrências. Na home, os cartões Estatísticas e Alertas são links
reais para `/estatisticas/` e `/notificacoes/`; no autenticado, o CTA “Registrar ocorrência”
continua desabilitado. O logout é real: usa
`LogoutView` por POST em `/sair/` e retorna para `/`.

## 11. Painel administrativo (`/administracao/`)

Foi acrescentada **uma única rota**, `/administracao/` (`name="administracao:painel"`), com
quatro abas internas — não são quatro páginas:

| Aba | Include | Conteúdo atual |
|---|---|---|
| Relatórios | `administracao/includes/relatorios.html` | Indicadores de uso do sistema com valor `—` e legenda `Sem dados`, estado vazio e exportação desabilitada |
| Configurações | `administracao/includes/configuracoes.html` | Somente gestão de áreas atendidas: cadastro, limites geográficos/coordenadas GPS, edição e remoção, com ações desabilitadas |
| Ocorrências | `administracao/includes/ocorrencias.html` | Lista ocorrências reais; administradores autorizados podem alterar somente o status |
| Usuários | `administracao/includes/usuarios.html` | Tabela vazia e aviso de que nenhuma conta é alterada |

A aba de ocorrências tem duas seções: **Gerenciar ocorrências** lista dados do banco e o modal de
edição permite somente alterar o status; **Tipos de ocorrência** ainda é uma seção visual. A aba de
configurações lista regiões reais, enquanto as ações de cadastro e edição permanecem sem
persistência.

O acesso ao painel exige `is_staff`; a atualização de status também exige a permissão
`ocorrencias.change_ocorrencia` e aceita somente POST com CSRF. O endpoint salva apenas o status
e, quando ele realmente muda, registra atomicamente o status anterior/novo, data/hora e
administrador responsável em `HistoricoStatusOcorrencia`. O `/admin/` nativo do Django também
registra as mudanças feitas por lá. O perfil e o mapa leem status e histórico do banco ao
recarregar; transições anteriores à implantação do histórico não são reconstruídas.

`static/js/admin.js` gerencia as abas, envia alterações de status e ações de banir/reativar por
`fetch` com CSRF e atualiza as tabelas após sucesso. O banimento usa `User.is_active` e mantém
motivo e responsável; as ações de tipos, regiões e outras configurações ainda não são persistidas.

Na tela principal (`/`), o cabeçalho do usuário autenticado mostra o botão **Administração**
somente quando `user.is_staff`, apontando para `{% url 'administracao:painel' %}`. Visitantes e
usuários comuns não veem esse botão. O **Sair** continua sendo o POST real em `/sair/` — apenas
ganhou um ícone para ficar mais visível — e o painel oferece **Voltar ao início** no cabeçalho.
Nenhuma view, URL ou regra de autenticação foi alterada para essa navegação.

As migrations de ocorrências e usuários armazenam, respectivamente, o histórico de status e o
motivo atual do banimento. O app `administracao` não registra modelos no Django Admin; suas
rotas próprias verificam as permissões no servidor. O banimento usa a flag nativa
`User.is_active`, respeitando também a proteção contra auto-banimento e contra desativar o último
superusuário ativo.

Responsividade: a barra de abas usa `overflow-x-auto` e alvos de toque de ao menos 44 px; os
cartões de relatório vão de uma coluna no celular para três a partir de `sm`; os campos de
configuração vão de uma para duas colunas a partir de `md`; as tabelas usam largura mínima com
_contêiner_ rolável horizontalmente. Nenhum CSS novo foi necessário — apenas utilitários
Tailwind já configurados em `base.html` e tokens de `app.css`.

Verificação manual no navegador com usuário `is_staff` temporário (removido ao final):
`/administracao/` carregou com 200, `admin.js` com 200, nenhum erro no console; o clique nas
abas alternou o `tabpanel` e o estado ARIA corretamente. As pendências de integração ficam apenas
nesta documentação; a interface usa textos neutros de produto.
## 12. Central de notificações

A página `/notificacoes/` (`name="notificacoes"`) vive no app `usuarios` e protege o acesso com
`@login_required(login_url="login")`: visitante é encaminhado ao login com `next`; qualquer
usuário autenticado entra, sem exigir `is_staff`. A view `notificacoes_view` está em
`usuarios/views.py`, a rota foi registrada no `frontend/urls.py` existente e a view apenas faz
`render` de `usuarios/notificacoes.html`, sem contexto extra, modelo ou persistência.

A tela reúne três abas na mesma URL, alternadas por `static/js/notificacoes.js` (JavaScript
puro, com ARIA e navegação por teclado):

- **Notificações**: estado vazio “Você ainda não recebeu nenhuma notificação” e explicação de
  que as atualizações das ocorrências acompanhadas aparecerão nessa área;
- **Favoritos**: estado vazio “Nenhuma ocorrência favoritada”, convite para explorar o mapa e
  link real para o mapa existente (`{% url 'mapa' %}`);
- **Preferências**: estado vazio, sem formulário, com o botão **Salvar preferências**
  desabilitado.

Os cartões **Alertas** e **Estatísticas** da home são links reais para `/notificacoes/` e
`/estatisticas/`. Nenhum favorito, notificação, tipo de
ocorrência, API, `fetch`, `localStorage` ou dado fictício foi criado: o conteúdo das três abas é
somente o estado vazio.

Revisão de textos: os avisos “Integração pendente”, “Integrações pendentes”,
“Interface visual com integrações pendentes”, “Aguardando integração” e as frases que citavam
backend, prévia da interface ou futura integração foram removidos da interface. Os textos
de erro, sucesso e validação foram preservados. As pendências técnicas continuam registradas
apenas nesta documentação e em `DESIGN_SYSTEM.md`.

Nenhum modelo, migration, banco, autenticação, painel administrativo, mapa, estatísticas ou home
foi reformulado. Fora do app `usuarios`, as alterações se resumem à rota em `frontend/urls.py`,
ao cartão **Alertas** em `usuarios/templates/usuarios/inicio.html`, ao JavaScript em
`static/js/notificacoes.js` e à remoção do link “Ver mapa de ocorrências” de `login.html` com a
regra CSS `.acesso__visitante`. A primeira versão desta tela chegou a usar um app `notificacoes`
independente; a organização foi simplificada e o app removido, sem deixar registro em
`INSTALLED_APPS` ou `setup/urls.py`.

Integração sobre a `feature/frontend` atual: as estatísticas (`/estatisticas/`, view, template,
script e testes) e a suíte original do frontend foram preservadas. Na resolução de
`frontend/test_views.py`, as contagens de controles desabilitados da home passaram a 0 para
visitante e 1 para autenticado, e `HomeAlertasTests` e `HomeVinculoAdministracaoTests` foram
incorporadas. O link do login voltou a ser removido conforme esta feature. Com a tela de
estatísticas já implementada, o cartão da home passou a redirecionar para `/estatisticas/`.

## 13. Perfil do usuário (`/perfil/`)

A rota `perfil` e `perfil_view` em `usuarios/views.py` apenas renderizam
`usuarios/perfil.html`; a view não consulta modelos, não grava dados e não altera autenticação.
O acesso reutiliza o mesmo `@login_required(login_url="login")` das notificações. A home
autenticada ganhou um link **Perfil** para tornar a tela alcançável pela navegação existente.

O perfil lista as ocorrências reais do usuário autenticado. Cada cartão mostra dados da
ocorrência e status atual; o diálogo de detalhes inclui a linha do tempo das mudanças de status
registradas, com data/hora. Busca, filtros, ordenação e estados vazios são tratados pelo
JavaScript.

`static/js/perfil.js` faz filtragem, ordenação, renderização e abertura/fechamento acessível do
diálogo (foco, `Escape` e `Tab`); os dados vêm da view Django. A página não faz gravações nem
usa `fetch` ou `localStorage`.

Os testes em `usuarios/tests/test_perfil.py` cobrem acesso, includes, indicadores, filtros,
estados vazios, links de configuração e a natureza apenas visual do JavaScript.

**Pendências de integração:** o fim da página traz um único atalho, **Abrir configurações**,
que reaproveita `/notificacoes/` enquanto não existe uma rota própria de configurações; editar
perfil permanece desabilitado no cabeçalho. O histórico registra mudanças a partir da implantação
desta funcionalidade, sem reconstruir transições antigas.
