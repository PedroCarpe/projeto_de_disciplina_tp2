/*
 * Perfil do usuário — camada visual de demonstração.
 *
 * DADOS_FICTICIOS existe apenas para validar a interface. Na integração com o
 * backend, substitua essa constante (ou use window.NossaRua.perfil.atualizarOcorrencias)
 * mantendo o contrato: id, tipo, icone, descricaoResumida, descricaoCompleta,
 * registro (ISO), localizacao, status, atualizacao (ISO) e historico[].
 * Este arquivo não envia requisições, não grava nada e não executa CRUD.
 */
(function () {
  "use strict";

  const DADOS_FICTICIOS = {
    ocorrencias: [
      {
        id: 1042,
        tipo: "Iluminação pública",
        icone: "iluminacao",
        descricaoResumida: "Poste apagado há três noites em frente à praça.",
        descricaoCompleta:
          "O poste de iluminação em frente à praça permanece apagado desde a última segunda-feira. A área fica escura à noite e dificulta o acesso de pedestres.",
        registro: "2026-11-26T19:40:00",
        localizacao: "Rua das Acácias, 120 — Vila Nova",
        status: "Em andamento",
        atualizacao: "2026-11-27T09:10:00",
        historico: [
          {
            status: "Pendente",
            data: "2026-11-26T19:40:00",
            nota: "Ocorrência registrada pelo usuário.",
          },
          {
            status: "Em andamento",
            data: "2026-11-27T09:10:00",
            nota: "Solicitação encaminhada à concessionária de iluminação.",
          },
        ],
      },
      {
        id: 1038,
        tipo: "Buraco na via",
        icone: "buraco",
        descricaoResumida: "Buraco profundo próximo à faixa de pedestres.",
        descricaoCompleta:
          "Há um buraco na pista, junto à faixa de pedestres. O local oferece risco para bicicletas e para pessoas com mobilidade reduzida, especialmente em dias de chuva.",
        registro: "2026-11-20T08:15:00",
        localizacao: "Av. Central, 340 — Centro",
        status: "Pendente",
        atualizacao: "2026-11-20T08:15:00",
        historico: [
          {
            status: "Pendente",
            data: "2026-11-20T08:15:00",
            nota: "Ocorrência registrada pelo usuário.",
          },
        ],
      },
      {
        id: 1015,
        tipo: "Descarte irregular de lixo",
        icone: "lixo",
        descricaoResumida: "Entulho acumulado na calçada da praça.",
        descricaoCompleta:
          "Foi registrado acúmulo de entulho e sacos de lixo na calçada em frente à praça. A equipe de limpeza removeu o material e orientou os comerciantes da região.",
        registro: "2026-10-14T14:05:00",
        localizacao: "Praça das Palmeiras, s/n — Jardim Alto",
        status: "Resolvida",
        atualizacao: "2026-10-17T11:30:00",
        historico: [
          {
            status: "Pendente",
            data: "2026-10-14T14:05:00",
            nota: "Ocorrência registrada pelo usuário.",
          },
          {
            status: "Em andamento",
            data: "2026-10-15T09:45:00",
            nota: "Coleta extraordinária agendada pela prefeitura.",
          },
          {
            status: "Resolvida",
            data: "2026-10-17T11:30:00",
            nota: "Local limpo e vistoriado.",
          },
        ],
      },
      {
        id: 987,
        tipo: "Calçada danificada",
        icone: "calcada",
        descricaoResumida: "Piso levantado em frente à escola municipal.",
        descricaoCompleta:
          "Diversas placas do piso estão levantadas em frente à escola. Crianças e responsáveis precisam desviar do trecho durante o horário de entrada e saída.",
        registro: "2026-09-03T07:55:00",
        localizacao: "Rua São Bento, 88 — Vila Escola",
        status: "Em andamento",
        atualizacao: "2026-09-08T16:20:00",
        historico: [
          {
            status: "Pendente",
            data: "2026-09-03T07:55:00",
            nota: "Ocorrência registrada pelo usuário.",
          },
          {
            status: "Em andamento",
            data: "2026-09-08T16:20:00",
            nota: "Serviço de reparo incluído na programação da obra.",
          },
        ],
      },
      {
        id: 941,
        tipo: "Alagamento",
        icone: "alagamento",
        descricaoResumida: "Água acumulada na passagem sob o viaduto.",
        descricaoCompleta:
          "Após chuva forte, o trecho sob o viaduto ficou alagado. A drenagem foi limpa e o trânsito voltou ao normal no mesmo dia.",
        registro: "2026-06-18T17:35:00",
        localizacao: "Av. do Viaduto, km 2 — Zona Leste",
        status: "Resolvida",
        atualizacao: "2026-06-19T10:05:00",
        historico: [
          {
            status: "Pendente",
            data: "2026-06-18T17:35:00",
            nota: "Ocorrência registrada pelo usuário.",
          },
          {
            status: "Em andamento",
            data: "2026-06-18T20:10:00",
            nota: "Equipe de drenagem acionada.",
          },
          {
            status: "Resolvida",
            data: "2026-06-19T10:05:00",
            nota: "Bueiros desobstruídos e via liberada.",
          },
        ],
      },
      {
        id: 876,
        tipo: "Árvore com risco de queda",
        icone: "arvore",
        descricaoResumida: "Galhos secos pendentes sobre a calçada.",
        descricaoCompleta:
          "A árvore em frente ao número 45 apresenta galhos secos e inclinados sobre a calçada. A poda foi solicitada para evitar acidentes em dias de vento.",
        registro: "2026-02-11T12:25:00",
        localizacao: "Rua das Palmeiras, 45 — Vila Verde",
        status: "Pendente",
        atualizacao: "2026-02-11T12:25:00",
        historico: [
          {
            status: "Pendente",
            data: "2026-02-11T12:25:00",
            nota: "Ocorrência registrada pelo usuário.",
          },
        ],
      },
    ],
  };

  const ICONES = {
    iluminacao: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.4.9 1 1 1.6h5c.1-.6.4-1.2 1-1.6A6 6 0 0 0 12 3Z" /></svg>`,
    buraco: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 15h18M6 15a6 6 0 0 1 12 0M12 9V5m-3 2 3-2 3 2" /></svg>`,
    lixo: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V5h6v2m-8 0 1 13h8l1-13M10 11v5m4-5v5" /></svg>`,
    calcada: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 17 6-4 6 4 6-4M3 21h18M8 7l5-3 5 3-5 3-5-3Z" /></svg>`,
    alagamento: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3s6 6.4 6 10.5A6 6 0 0 1 6 13.5C6 9.4 12 3 12 3ZM6 19c1.5 1 3 1 4.5 0s3-1 4.5 0 3 1 4.5 0" /></svg>`,
    arvore: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 21v-6M12 15a5 5 0 1 0-4-8 4.5 4.5 0 0 0 1 8.9M12 15a4.5 4.5 0 0 0 4-8.9 5 5 0 0 0-4 8.9Z" /></svg>`,
    outros: `<svg class="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8h.01M11 12h1v4h1" /></svg>`,
  };

  const referencias = {
    lista: document.querySelector("[data-perfil-lista]"),
    vazioGeral: document.querySelector('[data-perfil-vazio="geral"]'),
    vazioFiltros: document.querySelector('[data-perfil-vazio="filtros"]'),
    contador: document.querySelector("[data-perfil-contador]"),
    busca: document.querySelector("[data-perfil-busca]"),
    filtros: Array.from(document.querySelectorAll("[data-perfil-filtro]")),
    ordem: document.querySelector("[data-perfil-ordem]"),
    limpar: Array.from(document.querySelectorAll("[data-perfil-limpar]")),
    resumo: Array.from(document.querySelectorAll("[data-perfil-resumo]")),
    modal: document.querySelector("[data-perfil-modal]"),
    modalTitulo: document.querySelector("[data-perfil-modal-titulo]"),
    modalCorpo: document.querySelector("[data-perfil-modal-corpo]"),
    modalFechar: document.querySelector("[data-perfil-fechar]"),
  };

  if (!referencias.lista || !referencias.modal) {
    return;
  }

  let ultimoFoco = null;

  function escapar(texto) {
    return String(texto ?? "").replace(/[&<>"']/g, function (caractere) {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      }[caractere];
    });
  }

  function normalizar(texto) {
    return String(texto ?? "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  function formatarDataHora(valor) {
    const data = new Date(valor);
    if (Number.isNaN(data.getTime())) {
      return escapar(valor);
    }
    return new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(data);
  }

  function classeStatus(status) {
    if (status === "Pendente") {
      return "perfil-status--pendente";
    }
    if (status === "Em andamento") {
      return "perfil-status--andamento";
    }
    return "perfil-status--resolvida";
  }

  function etiquetaStatus(status) {
    return `<span class="perfil-status ${classeStatus(status)}">${escapar(status)}</span>`;
  }

  function dentroDoPeriodo(registro, periodo) {
    if (periodo === "todos") {
      return true;
    }
    const alvo = new Date(registro);
    if (Number.isNaN(alvo.getTime())) {
      return false;
    }
    if (periodo === "ano") {
      return alvo.getFullYear() === new Date().getFullYear();
    }
    const dias = periodo === "30" ? 30 : 90;
    const limite = new Date();
    limite.setDate(limite.getDate() - dias);
    return alvo >= limite;
  }

  function popularTipos() {
    const seletor = referencias.filtros.find(function (campo) {
      return campo.dataset.perfilFiltro === "tipo";
    });
    if (!seletor) {
      return;
    }
    while (seletor.options.length > 1) {
      seletor.remove(1);
    }
    const tipos = Array.from(
      new Set(
        DADOS_FICTICIOS.ocorrencias.map(function (ocorrencia) {
          return ocorrencia.tipo;
        }),
      ),
    ).sort(function (a, b) {
      return a.localeCompare(b, "pt-BR");
    });
    tipos.forEach(function (tipo) {
      seletor.add(new Option(tipo, tipo));
    });
  }

  function atualizarResumo() {
    const ocorrencias = DADOS_FICTICIOS.ocorrencias;
    const contagens = {
      total: ocorrencias.length,
      pendentes: ocorrencias.filter(function (item) {
        return item.status === "Pendente";
      }).length,
      andamento: ocorrencias.filter(function (item) {
        return item.status === "Em andamento";
      }).length,
      resolvidas: ocorrencias.filter(function (item) {
        return item.status === "Resolvida";
      }).length,
    };

    referencias.resumo.forEach(function (elemento) {
      const chave = elemento.dataset.perfilResumo;
      if (chave in contagens) {
        elemento.textContent = String(contagens[chave]);
      }
    });
  }

  function ocorrenciasFiltradas() {
    const termo = normalizar(referencias.busca ? referencias.busca.value : "");
    let status = "todos";
    let tipo = "todos";
    let periodo = "todos";

    referencias.filtros.forEach(function (campo) {
      if (campo.dataset.perfilFiltro === "status") {
        status = campo.value;
      } else if (campo.dataset.perfilFiltro === "tipo") {
        tipo = campo.value;
      } else if (campo.dataset.perfilFiltro === "periodo") {
        periodo = campo.value;
      }
    });

    const lista = DADOS_FICTICIOS.ocorrencias.filter(function (ocorrencia) {
      const texto = normalizar(
        [ocorrencia.tipo, ocorrencia.descricaoResumida, ocorrencia.localizacao].join(
          " ",
        ),
      );
      const combinaTexto = !termo || texto.includes(termo);
      const combinaStatus = status === "todos" || ocorrencia.status === status;
      const combinaTipo = tipo === "todos" || ocorrencia.tipo === tipo;
      const combinaPeriodo = dentroDoPeriodo(ocorrencia.registro, periodo);
      return combinaTexto && combinaStatus && combinaTipo && combinaPeriodo;
    });

    const maisAntigas = referencias.ordem && referencias.ordem.value === "antigas";
    return lista.sort(function (a, b) {
      const diferenca = new Date(a.registro) - new Date(b.registro);
      return maisAntigas ? diferenca : -diferenca;
    });
  }

  function cartaoOcorrencia(ocorrencia) {
    const icone = ICONES[ocorrencia.icone] || ICONES.outros;
    return `
      <article class="perfil-cartao p-5 sm:p-6" data-perfil-ocorrencia="${escapar(ocorrencia.id)}">
        <div class="flex flex-wrap items-start gap-3">
          <span class="feature-icon grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-salvia/70 text-verde">${icone}</span>
          <div class="min-w-0 flex-1">
            <h3 class="m-0 text-[0.9375rem] font-extrabold text-verde-escuro">${escapar(ocorrencia.tipo)}</h3>
            <p class="mb-0 mt-1 text-[0.8125rem] leading-relaxed text-[#67756c]">${escapar(ocorrencia.descricaoResumida)}</p>
          </div>
          ${etiquetaStatus(ocorrencia.status)}
        </div>

        <dl class="mb-0 mt-4 grid grid-cols-1 gap-3 text-[0.75rem] sm:grid-cols-2">
          <div>
            <dt class="font-extrabold uppercase tracking-[0.08em] text-[#879389]">Registro</dt>
            <dd class="mb-0 mt-0.5 text-tinta">${formatarDataHora(ocorrencia.registro)}</dd>
          </div>
          <div>
            <dt class="font-extrabold uppercase tracking-[0.08em] text-[#879389]">Localização</dt>
            <dd class="mb-0 mt-0.5 text-tinta">${escapar(ocorrencia.localizacao)}</dd>
          </div>
          <div class="sm:col-span-2">
            <dt class="font-extrabold uppercase tracking-[0.08em] text-[#879389]">Última atualização</dt>
            <dd class="mb-0 mt-0.5 text-tinta">${formatarDataHora(ocorrencia.atualizacao)}</dd>
          </div>
        </dl>

        <button type="button" data-perfil-detalhes="${escapar(ocorrencia.id)}" class="botao botao--secundario home__botao-pequeno mt-4 inline-flex w-auto items-center gap-2">
          Ver detalhes
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 12h15m-5-5 5 5 5 5" />
          </svg>
        </button>
      </article>`;
  }

  function renderizar() {
    const encontradas = ocorrenciasFiltradas();
    const total = DADOS_FICTICIOS.ocorrencias.length;

    referencias.lista.innerHTML = "";
    referencias.vazioGeral.hidden = total !== 0;
    referencias.vazioFiltros.hidden = !(total > 0 && encontradas.length === 0);

    if (referencias.contador) {
      const rotulo = encontradas.length === 1 ? "ocorrência" : "ocorrências";
      referencias.contador.textContent = `${encontradas.length} ${rotulo}`;
    }

    if (!referencias.vazioFiltros.hidden) {
      return;
    }

    referencias.lista.innerHTML = encontradas.map(cartaoOcorrencia).join("");
  }

  function corpoDetalhes(ocorrencia) {
    const historico = (ocorrencia.historico || [])
      .map(function (item) {
        return `
          <li class="perfil-linha-tempo__item">
            <div class="flex flex-wrap items-center gap-2">
              ${etiquetaStatus(item.status)}
              <time datetime="${escapar(item.data)}" class="text-[0.75rem] font-bold text-tinta">${formatarDataHora(item.data)}</time>
            </div>
            <p class="mb-0 mt-1 text-[0.8125rem] leading-relaxed text-[#67756c]">${escapar(item.nota)}</p>
          </li>`;
      })
      .join("");

    return `
      <p class="mb-0 text-sm leading-[1.75] text-[#67756c]">${escapar(ocorrencia.descricaoCompleta)}</p>
      <dl class="mb-0 mt-5 grid grid-cols-1 gap-4 text-[0.8125rem] sm:grid-cols-2">
        <div>
          <dt class="font-extrabold uppercase tracking-[0.08em] text-[#879389]">Status atual</dt>
          <dd class="mb-0 mt-1.5">${etiquetaStatus(ocorrencia.status)}</dd>
        </div>
        <div>
          <dt class="font-extrabold uppercase tracking-[0.08em] text-[#879389]">Data do registro</dt>
          <dd class="mb-0 mt-1.5 font-bold text-tinta">${formatarDataHora(ocorrencia.registro)}</dd>
        </div>
        <div class="sm:col-span-2">
          <dt class="font-extrabold uppercase tracking-[0.08em] text-[#879389]">Localização</dt>
          <dd class="mb-0 mt-1.5 text-tinta">${escapar(ocorrencia.localizacao)}</dd>
        </div>
      </dl>
      <h3 class="mb-0 mt-6 text-sm font-extrabold text-tinta">Histórico de atualizações</h3>
      <ol class="perfil-linha-tempo mt-4">${historico}</ol>`;
  }

  function focaveisNoModal() {
    return Array.from(
      referencias.modal.querySelectorAll(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
      ),
    ).filter(function (elemento) {
      return !elemento.hasAttribute("disabled");
    });
  }

  function abrirDetalhes(id) {
    const ocorrencia = DADOS_FICTICIOS.ocorrencias.find(function (item) {
      return String(item.id) === String(id);
    });
    if (!ocorrencia) {
      return;
    }

    ultimoFoco = document.activeElement;
    referencias.modalTitulo.textContent = ocorrencia.tipo;
    referencias.modalCorpo.innerHTML = corpoDetalhes(ocorrencia);
    referencias.modal.hidden = false;
    document.body.classList.add("perfil-modal-aberto");
    referencias.modalFechar.focus();
  }

  function fecharDetalhes() {
    referencias.modal.hidden = true;
    referencias.modalCorpo.innerHTML = "";
    document.body.classList.remove("perfil-modal-aberto");
    if (ultimoFoco && typeof ultimoFoco.focus === "function") {
      ultimoFoco.focus();
    }
    ultimoFoco = null;
  }

  function limparFiltros() {
    if (referencias.busca) {
      referencias.busca.value = "";
    }
    referencias.filtros.forEach(function (campo) {
      campo.value = "todos";
    });
    if (referencias.ordem) {
      referencias.ordem.value = "recentes";
    }
    renderizar();
  }

  if (referencias.busca) {
    referencias.busca.addEventListener("input", renderizar);
  }
  referencias.filtros.forEach(function (campo) {
    campo.addEventListener("change", renderizar);
  });
  if (referencias.ordem) {
    referencias.ordem.addEventListener("change", renderizar);
  }
  referencias.limpar.forEach(function (botao) {
    botao.addEventListener("click", limparFiltros);
  });

  referencias.lista.addEventListener("click", function (evento) {
    const botao = evento.target.closest("[data-perfil-detalhes]");
    if (botao) {
      abrirDetalhes(botao.dataset.perfilDetalhes);
    }
  });

  referencias.modalFechar.addEventListener("click", fecharDetalhes);
  referencias.modal.addEventListener("click", function (evento) {
    if (evento.target === referencias.modal) {
      fecharDetalhes();
    }
  });

  referencias.modal.addEventListener("keydown", function (evento) {
    if (evento.key !== "Tab") {
      return;
    }
    const focaveis = focaveisNoModal();
    if (!focaveis.length) {
      return;
    }
    const primeiro = focaveis[0];
    const ultimo = focaveis[focaveis.length - 1];
    if (evento.shiftKey && document.activeElement === primeiro) {
      evento.preventDefault();
      ultimo.focus();
    } else if (!evento.shiftKey && document.activeElement === ultimo) {
      evento.preventDefault();
      primeiro.focus();
    }
  });

  document.addEventListener("keydown", function (evento) {
    if (evento.key === "Escape" && !referencias.modal.hidden) {
      fecharDetalhes();
    }
  });

  window.NossaRua = window.NossaRua || {};
  window.NossaRua.perfil = {
    atualizarOcorrencias: function (lista) {
      DADOS_FICTICIOS.ocorrencias = Array.isArray(lista) ? lista : [];
      popularTipos();
      atualizarResumo();
      renderizar();
    },
  };

  popularTipos();
  atualizarResumo();
  renderizar();
})();
