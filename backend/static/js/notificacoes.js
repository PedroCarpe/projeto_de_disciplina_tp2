/*
 * Central de alertas: navegação pelas abas, seleção visual dos filtros e
 * ações de leitura, acompanhamento e preferências do painel do usuário.
 *
 * As ações desta página usam as rotas do backend.
 */
(function () {
  "use strict";

  const abas = Array.from(
    document.querySelectorAll('[role="tab"][data-notificacao-aba]'),
  );

  function ativar(id) {
    abas.forEach(function (aba) {
      const ativa = aba.dataset.notificacaoAba === id;
      aba.setAttribute("aria-selected", ativa ? "true" : "false");
      aba.tabIndex = ativa ? 0 : -1;
      aba.classList.toggle("border-verde-escuro", ativa);
      aba.classList.toggle("bg-verde-escuro", ativa);
      aba.classList.toggle("text-white", ativa);
      aba.classList.toggle("hover:bg-[#173e31]", ativa);
      aba.classList.toggle("border-borda", !ativa);
      aba.classList.toggle("bg-white", !ativa);
      aba.classList.toggle("text-verde-escuro", !ativa);
      aba.classList.toggle("hover:bg-salvia/40", !ativa);
      const painel = document.getElementById(aba.getAttribute("aria-controls"));
      if (painel) {
        painel.hidden = !ativa;
      }
    });
  }

  abas.forEach(function (aba, indice) {
    aba.addEventListener("click", function () {
      ativar(aba.dataset.notificacaoAba);
    });

    aba.addEventListener("keydown", function (evento) {
      let proximo = null;

      switch (evento.key) {
        case "ArrowRight":
          proximo = (indice + 1) % abas.length;
          break;
        case "ArrowLeft":
          proximo = (indice - 1 + abas.length) % abas.length;
          break;
        case "Home":
          proximo = 0;
          break;
        case "End":
          proximo = abas.length - 1;
          break;
        default:
          return;
      }

      evento.preventDefault();
      abas[proximo].focus();
      ativar(abas[proximo].dataset.notificacaoAba);
    });
  });

  const tiposPreferencia = Array.from(
    document.querySelectorAll("[data-preferencia-tipo]"),
  );
  const regioesPreferencia = Array.from(
    document.querySelectorAll("[data-preferencia-regiao]"),
  );
  const todasRegioes = document.querySelector("[data-preferencia-todas-regioes]");

  let marcandoLeitura = false;

  async function marcarNotificacoesLidas(botao) {
    if (marcandoLeitura) return;

    const painel = botao.closest("#painel-notificacoes");
    const status = painel.querySelector("[data-alertas-status]");
    const token = painel.querySelector('[name="csrfmiddlewaretoken"]');
    marcandoLeitura = true;
    botao.disabled = true;
    status.textContent = "Atualizando notificações...";

    try {
      const resposta = await fetch(botao.dataset.url, {
        method: "POST",
        headers: { "X-CSRFToken": token.value },
      });
      if (!resposta.ok || resposta.redirected) {
        throw new Error("Falha ao atualizar notificações.");
      }
      window.location.reload();
    } catch (erro) {
      status.textContent = "Não foi possível atualizar as notificações.";
      botao.disabled = false;
      marcandoLeitura = false;
      console.error(erro);
    }
  }

  document.addEventListener("click", function (evento) {
    const selecionar = evento.target.closest("[data-preferencias-tipos]");
    if (selecionar) {
      const marcar = selecionar.dataset.preferenciasTipos === "todos";
      tiposPreferencia.forEach(function (campo) {
        campo.checked = marcar;
      });
      return;
    }

    const botaoLeitura = evento.target.closest(
      '[data-alertas-marcar-todas], [data-notificacao-acao="marcar-lida"]',
    );
    if (botaoLeitura) {
      marcarNotificacoesLidas(botaoLeitura);
      return;
    }

    const deixar = evento.target.closest('[data-favorito-acao="deixar"]');
    if (deixar) {
      const painel = deixar.closest("#painel-favoritos");
      const status = painel.querySelector("[data-favoritos-status]");
      const token = painel.querySelector('[name="csrfmiddlewaretoken"]');
      deixar.disabled = true;
      status.textContent = "Removendo dos favoritos...";

      fetch(deixar.dataset.url, {
        method: "DELETE",
        credentials: "same-origin",
        headers: { "X-CSRFToken": token.value },
      })
        .then(function (resposta) {
          if (!resposta.ok) {
            throw new Error("Falha ao remover favorito.");
          }
          window.location.reload();
        })
        .catch(function (erro) {
          status.textContent = "Não foi possível remover o favorito. Tente novamente.";
          deixar.disabled = false;
          console.error(erro);
        });
    }
  });

  if (todasRegioes) {
    todasRegioes.addEventListener("change", function () {
      regioesPreferencia.forEach(function (campo) {
        campo.checked = todasRegioes.checked;
      });
    });
  }

const formPreferencias = document.querySelector(
  "[data-preferencias-form]",
);

if (formPreferencias) {
  const urlPreferencias =
    formPreferencias.dataset.preferenciasUrl;

  const botaoSalvar = formPreferencias.querySelector(
    "[data-preferencias-salvar]",
  );

  const statusPreferencias = formPreferencias.querySelector(
    "[data-preferencias-status]",
  );

  const tokenCsrf = formPreferencias.querySelector(
    '[name="csrfmiddlewaretoken"]',
  ).value;

  const alertasPreferencia = Array.from(
    formPreferencias.querySelectorAll(
      "[data-preferencia-alerta]",
    ),
  );

  const controlesPreferencias = Array.from(
    formPreferencias.querySelectorAll(
      'input[type="checkbox"], button',
    ),
  );

  let preferenciasCarregadas = false;
  let salvandoPreferencias = false;

  function bloquearFormulario(bloqueado) {
    controlesPreferencias.forEach(function (campo) {
      campo.disabled = bloqueado;
    });
  }

  function exibirStatus(mensagem, erro = false) {
    statusPreferencias.textContent = mensagem;

    statusPreferencias.classList.toggle(
      "text-red-600",
      erro,
    );

    statusPreferencias.classList.toggle(
      "text-verde-escuro",
      !erro,
    );

    statusPreferencias.classList.remove(
      "text-[#67756c]",
    );
  }

  function aplicarPreferencias(dados) {
    const tiposSelecionados = new Set(dados.tipos);
    const regioesSelecionadas = new Set(dados.regioes);

    tiposPreferencia.forEach(function (campo) {
      campo.checked = tiposSelecionados.has(campo.value);
    });

    regioesPreferencia.forEach(function (campo) {
      campo.checked = regioesSelecionadas.has(
        Number(campo.value),
      );
    });

    todasRegioes.checked = dados.todas_regioes;

    alertasPreferencia.forEach(function (campo) {
      const chave =
        "notificar_" + campo.dataset.preferenciaAlerta;

      campo.checked = dados[chave];
    });
  }

  function coletarPreferencias() {
    const dados = {
      tipos: tiposPreferencia
        .filter(function (campo) {
          return campo.checked;
        })
        .map(function (campo) {
          return campo.value;
        }),

      regioes: regioesPreferencia
        .filter(function (campo) {
          return campo.checked;
        })
        .map(function (campo) {
          return Number(campo.value);
        }),

      todas_regioes: todasRegioes.checked,

      notificar_status: false,
      notificar_tipos: false,
      notificar_regioes: false,
    };

    alertasPreferencia.forEach(function (campo) {
      const chave =
        "notificar_" + campo.dataset.preferenciaAlerta;

      dados[chave] = campo.checked;
    });

    return dados;
  }

  async function carregarPreferencias() {
    bloquearFormulario(true);

    exibirStatus("Carregando preferências...");

    try {
      const resposta = await fetch(urlPreferencias, {
        method: "GET",
        credentials: "same-origin",
        headers: {
          Accept: "application/json",
        },
      });

      if (!resposta.ok || resposta.redirected) {
        throw new Error(
          "Não foi possível carregar as preferências.",
        );
      }

      const dados = await resposta.json();

      aplicarPreferencias(dados);

      preferenciasCarregadas = true;

      exibirStatus("");
    } catch (erro) {
      preferenciasCarregadas = false;

      exibirStatus(
        "Não foi possível carregar as preferências. " +
        "Recarregue a página e tente novamente.",
        true,
      );
    } finally {
      bloquearFormulario(!preferenciasCarregadas);
    }
  }

  async function salvarPreferencias(evento) {
    evento.preventDefault();

    if (
      !preferenciasCarregadas ||
      salvandoPreferencias
    ) {
      return;
    }

    const dados = coletarPreferencias();

    salvandoPreferencias = true;

    bloquearFormulario(true);

    botaoSalvar.textContent = "Salvando...";

    exibirStatus("Salvando preferências...");

    try {
      const resposta = await fetch(urlPreferencias, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-CSRFToken": tokenCsrf,
        },
        body: JSON.stringify(dados),
      });

      if (!resposta.ok || resposta.redirected) {
        throw new Error(
          "Não foi possível salvar as preferências.",
        );
      }

      const preferenciasSalvas = await resposta.json();

      aplicarPreferencias(preferenciasSalvas);

      exibirStatus(
        "Preferências salvas com sucesso!",
      );
    } catch (erro) {
      exibirStatus(
        "Não foi possível salvar as preferências. " +
        "Tente novamente.",
        true,
      );
    } finally {
      salvandoPreferencias = false;

      bloquearFormulario(false);

      botaoSalvar.textContent = "Salvar preferências";
    }
  }

  formPreferencias.addEventListener(
    "submit",
    salvarPreferencias,
  );

  carregarPreferencias();
}

  /* Os cartões já trazem o identificador real quando o backend o envia.
   * O parâmetro de consulta é apenas um ponto de chegada no mapa; a abertura
   * do marcador depende de o payload do mapa também conter o mesmo `id`. */
  document
    .querySelectorAll("[data-notificacao-ver], [data-favorito-ver]")
    .forEach(function (link) {
      const id = link.dataset.ocorrenciaId;
      if (!id) {
        return;
      }
      const destino = new URL(link.href, window.location.href);
      destino.searchParams.set("ocorrencia", id);
      link.href = destino.toString();
    });
})();
