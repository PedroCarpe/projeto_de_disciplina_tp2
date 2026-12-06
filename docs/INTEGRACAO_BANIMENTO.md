# Integração futura — banimento de usuários no painel administrativo

A aba **Usuários** do painel (`administracao/painel.html`) já tem a interface e
as interações de confirmação concluídas. Os botões usam os verbos **Banir** e
**Desbanir**; a ligação com o backend ainda deve ser feita, sem exibir mensagens
de sucesso antecipadas.

## Estado atual

- A listagem usa `administracao.views.painel_view`, que já envia
  `User.objects.order_by("username")` em `usuarios`.
- `is_active=False` é exibido como **Banido**; `is_active=True`, como **Ativo**.
- O template também reconhece, quando existirem, os atributos `banido` e
  `motivo_banimento` (ainda inexistentes no modelo atual).
- Cada botão carrega o identificador real do usuário:
  - `data-admin-usuario-acao="banir"` ou `"desbanir"`;
  - `data-usuario-id="{{ usuario.pk }}"`;
  - `data-usuario-nome="{{ usuario.get_full_name|default:usuario.username }}"`.
- Os modais usam `data-admin-usuario-modal="banir|desbanir"`,
  `role="dialog"`, `aria-modal="true"` e focos controlados por
  `backend/static/js/admin.js` (teclado: `Tab` e `Escape`).
- O botão **Confirmar banimento** é vermelho (`bg-red-600`) e exige motivo com
  pelo menos 5 caracteres; o aviso de erro aparece em
  `[data-admin-usuario-erro]`.

## Pontos de integração para o backend

1. **Modelo/persistência**
   - Definir onde ficará o estado de banimento. Se for `is_active=False`,
     reaproveite o campo atual do Django.
   - Para exibir o motivo, adicione um campo como `motivo_banimento` (e, se
     útil, `banido_em` / `banido_por`). O template já lê
     `{{ usuario.motivo_banimento }}` e `{{ usuario.banido }}` sem quebrar caso
     não existam.
   - Atualize `painel_view` para enviar os novos campos e, se houver regra
     própria de banimento distinta de `is_active`, trocar a condição do
     template (`usuario.banido or not usuario.is_active`).

2. **Rotas/endpoints**
   - Criar duas operações (ex.: `POST /administracao/usuarios/<id>/banir/` e
     `POST /administracao/usuarios/<id>/desbanir/`), protegidas por
     `login_required` + `staff_required`, com CSRF e validação de permissão no
     servidor.
   - O painel deve continuar com o bloqueio atual: somente `is_staff` acessa a
     página; usuários comuns recebem 403.
   - Não permitir que um administrador ban a si mesmo ou remova o último
     superusuário ativo.

3. **Contrato sugerido**
   - Banimento: `{ "usuario_id": <int>, "motivo": <string> }`.
   - Reativação: `{ "usuario_id": <int> }`.
   - Resposta de sucesso: `{ "ok": true, "status": "banido|ativo", "motivo": "..." }`.
   - Resposta de erro: `{ "ok": false, "erro": "<mensagem>" }` com status HTTP
     adequado (400/403/404).

4. **Ligação no JavaScript**
   - Em `backend/static/js/admin.js`, dentro do listener `submit` de
     `[data-admin-usuario-form]`, a solicitação já está montada em
     `intencaoAcao` (`acao`, `usuarioId`, `motivo`) e registrada em
     `window.NossaRua.acoesPendentes.acaoAdministrativaEmSessao`.
   - Substitua apenas o registro da solicitação pelo envio ao endpoint real,
     com o token CSRF do cookie/Django.
   - No retorno, atualize a linha correspondente: `data-status`, badge de
     status, texto do motivo, `data-admin-usuario-acao` e o rótulo do botão;
     recalcule o contador `[data-admin-usuarios-contador]`.
   - Trate falhas com mensagem de erro em `[data-admin-usuarios-status]` e
     mantenha o modal fechado somente após resposta confirmada.
   - Não use `localStorage`/`sessionStorage` como fonte de verdade.

5. **Testes**
   - Os testes atuais verificam a estrutura visual, o `data-usuario-id` real,
     o estado `banido` para `is_active=False` e a ausência de requisições.
   - Quando os endpoints existirem, adicione testes de integração para
     banir/desbanir, validação do motivo, CSRF, permissão de staff e
     atualização da listagem.

## Fora do escopo desta rodada

- Não houve alteração em models, migrations, views de terceiros, rotas ou
  banco de dados.
- Não foi implementado bloqueio de acesso, persistência, alteração de
  permissões nem mensagem de sucesso.
- Nenhum arquivo de autoria de terceiros foi modificado nesta entrega.
