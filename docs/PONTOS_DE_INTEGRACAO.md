# Pontos de integração — interface pronta, backend pendente

Este documento concentra as ações cuja interface já está completa. Os dados
reais do Django alimentam os formulários e modais; as solicitações ficam
registradas para que a ligação definitiva seja feita apenas no backend, sem
reconstruir telas, modais, filtros ou validações. A interface não exibe mensagens
de indisponibilidade: os botões usam os verbos da ação final (ativar, banir,
cadastrar, atualizar, desativar).

## Convenção compartilhada

Os scripts `backend/static/js/admin.js`, `backend/static/js/notificacoes.js` e
`backend/static/js/home_mapa.js` registram as solicitações em:

```js
window.NossaRua.acoesPendentes
```

Cada chave guarda os dados reais disponíveis no DOM (`data-*` renderizados pelo
Django). Nenhum script usa `localStorage`, `sessionStorage`, `fetch` ou rotas
inventadas.

Os templates ativos do painel ficam em `backend/templates/administracao/`.
Como `BASE_DIR / "templates"` vem primeiro no carregador do Django, eles têm
precedência sobre as cópias antigas em `backend/administracao/templates/`, que
foram preservadas sem alteração.

## 1. Integrações já operacionais

| Funcionalidade | Origem real | Onde aparece |
| --- | --- | --- |
| Mapa, filtros, busca e detalhes | `configuracao_mapa()` → `json_script` | `/mapa/` e início |
| Tipos e status do mapa | `Ocorrencia.Tipo.choices` / `Status.choices` | filtros, legenda e detalhes |
| Ocorrências do usuário | `usuarios.views.perfil_view` | `/perfil/` |
| Cadastro e login | rotas existentes | `/cadastro/`, `/login/` |
| Registro de ocorrência e GPS | formulário + rota existentes | `/ocorrencias/registrar/` |
| Estatísticas existentes | `frontend.views.estatisticas_view` | `/estatisticas/` |
| Usuários e contadores do painel | `administracao.views.painel_view` | `/administracao/` |
| Edição no Django Admin | `ocorrencias.admin.OcorrenciaAdmin` | `/admin/ocorrencias/...` |

## 2. Acompanhamento e favoritos

**Backend necessário:** modelo/rota para acompanhar e deixar de acompanhar uma
ocorrência, listar favoritos do usuário e sincronizar com o mapa.

Implementado:

- `/mapa/` — botão `data-detalhe-acompanhar`, com `data-ocorrencia-id` real
  quando o payload trouxer `id`; solicitação `acompanharOcorrencia` com
  `{ acao: "acompanhar", ocorrenciaId }`.
- `/notificacoes/` — aba Favoritos com `data-favorito-acao="deixar"`,
  `data-favorito-id`, `data-ocorrencia-id`; solicitação `deixarAcompanhar`.
- Link “Ver no mapa” acrescenta `?ocorrencia=<id>` quando o cartão traz o ID.
  O mapa reconhece o parâmetro, procura o marcador correspondente e registra
  `verOcorrencia` quando o payload também contém o mesmo identificador.

## 3. Notificações e preferências

**Backend necessário:** listagem real de notificações, marcar uma/todas como
lidas, preferências por usuário (tipos, regiões e alertas).

Implementado:

- `data-alertas-marcar-todas` → solicitação `marcarTodasLidas`.
- `data-notificacao-acao="marcar-lida"` → solicitação `marcarLida` com
  `notificacaoId`.
- `data-preferencias-form` com `name="tipos"`, `name="regioes"`,
  `name="alertas"` e `name="todas_regioes"` → solicitação `salvarPreferencias`
  com os valores selecionados.
- Botões “Selecionar todos/Desmarcar todos” e “Todas as regiões” funcionam no
  frontend.

## 4. Gerenciamento administrativo de tipos

**Backend necessário:** modelo de tipo (ou campo `ativo`) e rotas de criação,
edição e desativação; regra para ocultar tipos desativados apenas em novos
registros e preservar rótulos históricos.

Hoje os tipos vêm de `Ocorrencia.Tipo.choices`, portanto a tabela exibe a
situação real “Disponível”. A interface já oferece:

- `data-admin-tipo-acao="novo|editar|desativar"`;
- modais `data-admin-tipo-modal="novo|editar|desativar"` com validação de
  código e descrição, foco, `Tab` e `Escape`;
- solicitações `criarTipo`, `editarTipo` e `desativarTipo` com `tipo` e `rotulo`;
- status em `data-admin-tipos-status`.

## 5. Gerenciamento de regiões/áreas

**Backend necessário:** CRUD de `Regiao`, serialização/validação do limite
geográfico e contrato de erros.

Implementado:

- `data-admin-regiao-acao="nova|editar"` com `data-regiao-id`,
  `data-regiao-codigo` e `data-regiao-nome` reais;
- modais `data-admin-regiao-modal="nova|editar"` com campo `limite` para
  GeoJSON/WKT;
- solicitações `criarRegiao` e `editarRegiao` com `regiaoId`, `codigo`, `nome` e
  `limite`;
- status em `data-admin-regioes-status`.

## 6. Atualização de status e histórico

O painel personalizado salva a mudança de status em
`/administracao/ocorrencias/<id>/status/`, por POST com CSRF e permissão
`ocorrencias.change_ocorrencia`.

Implementado:

- “Atualizar status” abre a edição quando resta uma ocorrência visível após
  filtro; caso contrário orienta a filtrar ou usar “Editar ocorrência”.
- O modal altera somente o status; tipo, região, descrição e usuário não são
  editáveis pelo painel.
- Após salvar, a tabela administrativa mostra o novo status e o perfil/mapa do
  usuário o recebem do banco ao recarregar a página.
- Cada transição real salva status anterior, novo status, data/hora e
  administrador responsável na tabela `HistoricoStatusOcorrencia`, na mesma
  transação da atualização. Reenviar o status atual não cria registro duplicado.
- O perfil e a caixa de detalhes do mapa exibem as transições em ordem
  cronológica, com data e hora. O histórico começa a ser registrado a partir
  desta funcionalidade; mudanças anteriores não são reconstruídas.
- O endpoint rejeita usuários sem permissão e valores de status inválidos.

Ainda não há notificações automáticas para acompanhantes quando o status muda.

## 7. Banimento e reativação

**Backend necessário:** rotas POST com CSRF, verificação de permissão no
servidor, campo de motivo e regras de auto-banimento/último superusuário.

Implementado em `data-admin-usuario-acao="banir|desbanir"` com `data-usuario-id`
e `data-usuario-nome` reais; modais com motivo obrigatório (mínimo 5
caracteres) e solicitação `acaoAdministrativaEmSessao`. Ver também
`docs/INTEGRACAO_BANIMENTO.md`.

## 8. Relatórios e estatísticas

**Disponível:** contagem total de ocorrências, usuários ativos e lista de
usuários; agregações de `estatisticas_view`.

**Necessário:** agregações por status/região e distinção entre usuários
cadastrados e usuários que efetivamente usar o sistema.

Implementado no painel:

- indicador “Usuários cadastrados” calculado sobre a lista real de usuários;
- distribuições por tipo e status calculadas sobre as **50 ocorrências mais
  recentes carregadas no painel**, com filtros de período locais;
- rótulo explicita o recorte para não sugerir total do banco.
