/*
 * Central de alertas: navegação pelas abas, seleção visual dos filtros e
 * ações de leitura, acompanhamento e preferências do painel do usuário.
 *
 * As solicitações ficam em `window.NossaRua.acoesPendentes`, documentado em
 * docs/PONTOS_DE_INTEGRACAO.md, para serem concluídas no backend.
 */
(function () {
  "use strict";

  window.NossaRua = window.NossaRua || {};
  window.NossaRua.acoesPendentes = window.NossaRua.acoesPendentes || {};

  function registrar(chave, dados) {
    window.NossaRua.acoesPendentes[chave] = dados;
  }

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

  document.addEventListener("click", function (evento) {
    const selecionar = evento.target.closest("[data-preferencias-tipos]");
    if (selecionar) {
      const marcar = selecionar.dataset.preferenciasTipos === "todos";
      tiposPreferencia.forEach(function (campo) {
        campo.checked = marcar;
      });
      return;
    }

    const marcarTodas = evento.target.closest("[data-alertas-marcar-todas]");
    if (marcarTodas) {
      registrar("marcarTodasLidas", { acao: "marcar-todas-lidas" });
      return;
    }

    const marcarLida = evento.target.closest(
      '[data-notificacao-acao="marcar-lida"]',
    );
    if (marcarLida) {
      const cartao = marcarLida.closest("[data-notificacao]");
      registrar("marcarLida", {
        acao: "marcar-lida",
        notificacaoId: cartao ? cartao.dataset.notificacaoId : "",
      });
      return;
    }

    const deixar = evento.target.closest('[data-favorito-acao="deixar"]');
    if (deixar) {
      const cartao = deixar.closest("[data-favorito]");
      registrar("deixarAcompanhar", {
        acao: "deixar-de-acompanhar",
        favoritoId: cartao ? cartao.dataset.favoritoId : "",
        ocorrenciaId: cartao ? cartao.dataset.ocorrenciaId : "",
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

  const formPreferencias = document.querySelector("[data-preferencias-form]");
  if (formPreferencias) {
    formPreferencias.addEventListener("submit", function (evento) {
      evento.preventDefault();
      registrar("salvarPreferencias", {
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
            return campo.value;
          }),
        todasRegioes: Boolean(todasRegioes && todasRegioes.checked),
        alertas: Array.from(
          document.querySelectorAll("[data-preferencia-alerta]"),
        )
          .filter(function (campo) {
            return campo.checked;
          })
          .map(function (campo) {
            return campo.dataset.preferenciaAlerta;
          }),
      });
    });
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
      const separador = link.getAttribute("href").includes("?") ? "&" : "?";
      link.setAttribute(
        "href",
        link.getAttribute("href") + separador + "ocorrencia=" + encodeURIComponent(id),
      );
    });
})();
