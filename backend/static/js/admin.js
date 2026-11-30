/*
 * Painel administrativo do Nossa Rua.
 *
 * Navegação por abas, filtros locais e modais administrativos. Alterações de
 * status e banimentos são persistidos no backend; outras ações pendentes ficam
 * em `window.NossaRua.acoesPendentes`.
 */
(function () {
  "use strict";

  window.NossaRua = window.NossaRua || {};
  window.NossaRua.acoesPendentes = window.NossaRua.acoesPendentes || {};

  function registrar(chave, dados) {
    window.NossaRua.acoesPendentes[chave] = dados;
  }

  function texto(elemento) {
    return elemento ? elemento.textContent.trim() : "";
  }

  function valor(campo) {
    return campo ? campo.value.trim() : "";
  }

  function csrfToken(form) {
    const campo = form.querySelector('[name="csrfmiddlewaretoken"]');
    return campo ? campo.value : "";
  }

  const abas = Array.from(
    document.querySelectorAll('[role="tab"][data-admin-aba]'),
  );

  function ativar(id) {
    abas.forEach(function (aba) {
      const ativa = aba.dataset.adminAba === id;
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
      ativar(aba.dataset.adminAba);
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
      ativar(abas[proximo].dataset.adminAba);
    });
  });

  function normalizar(valorTexto) {
    return String(valorTexto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  }

  const buscaOcorrencias = document.querySelector(
    "[data-admin-ocorrencias-busca]",
  );
  const filtrosOcorrencias = Array.from(
    document.querySelectorAll("[data-admin-ocorrencias-filtro]"),
  );
  const linhasOcorrencias = Array.from(
    document.querySelectorAll("[data-admin-ocorrencia]"),
  );
  const avisoOcorrenciasVazio = document.querySelector(
    "[data-admin-ocorrencias-vazio]",
  );

  function filtrarOcorrencias() {
    const termo = normalizar(valor(buscaOcorrencias));
    let tipo = "";
    let status = "";

    filtrosOcorrencias.forEach(function (campo) {
      if (campo.dataset.adminOcorrenciasFiltro === "tipo") {
        tipo = campo.value;
      } else if (campo.dataset.adminOcorrenciasFiltro === "status") {
        status = campo.value;
      }
    });

    let visiveis = 0;
    linhasOcorrencias.forEach(function (linha) {
      const combinaTipo = !tipo || linha.dataset.tipo === tipo;
      const combinaStatus = !status || linha.dataset.status === status;
      const combinaBusca =
        !termo || normalizar(linha.dataset.busca).includes(termo);
      const visivel = combinaTipo && combinaStatus && combinaBusca;
      linha.hidden = !visivel;
      if (visivel) {
        visiveis += 1;
      }
    });

    if (avisoOcorrenciasVazio) {
      avisoOcorrenciasVazio.hidden = visiveis > 0;
    }
  }

  if (linhasOcorrencias.length) {
    if (buscaOcorrencias) {
      buscaOcorrencias.addEventListener("input", filtrarOcorrencias);
    }
    filtrosOcorrencias.forEach(function (campo) {
      campo.addEventListener("change", filtrarOcorrencias);
    });
  }

  const buscaUsuarios = document.querySelector("[data-admin-usuarios-busca]");
  const filtroStatusUsuarios = document.querySelector(
    '[data-admin-usuarios-filtro="status"]',
  );
  const linhasUsuarios = Array.from(
    document.querySelectorAll("[data-admin-usuario]"),
  );
  const contadorUsuarios = document.querySelector(
    "[data-admin-usuarios-contador]",
  );
  const avisoUsuariosVazio = document.querySelector(
    "[data-admin-usuarios-vazio]",
  );

  function filtrarUsuarios() {
    const termo = normalizar(valor(buscaUsuarios));
    const status = filtroStatusUsuarios ? filtroStatusUsuarios.value : "";
    let visiveis = 0;

    linhasUsuarios.forEach(function (linha) {
      const combinaStatus = !status || linha.dataset.status === status;
      const combinaBusca =
        !termo || normalizar(linha.dataset.busca).includes(termo);
      const visivel = combinaStatus && combinaBusca;
      linha.hidden = !visivel;
      if (visivel) {
        visiveis += 1;
      }
    });

    if (avisoUsuariosVazio) {
      avisoUsuariosVazio.hidden = visiveis > 0;
    }
    if (contadorUsuarios) {
      contadorUsuarios.textContent = visiveis + " conta(s) visível(is)";
    }
  }

  if (linhasUsuarios.length) {
    if (buscaUsuarios) {
      buscaUsuarios.addEventListener("input", filtrarUsuarios);
    }
    if (filtroStatusUsuarios) {
      filtroStatusUsuarios.addEventListener("change", filtrarUsuarios);
    }
  }

  /* Relatório: indicadores calculados sobre os registros realmente enviados
   * pelo painel (as 50 ocorrências mais recentes e todos os usuários). */
  const relatorioCadastrados = document.querySelector(
    "[data-admin-relatorio-cadastrados]",
  );
  const relatorioTipos = document.querySelector("[data-admin-relatorio-tipos]");
  const relatorioStatus = document.querySelector("[data-admin-relatorio-status]");
  const relatorioInicio = document.querySelector(
    "[data-admin-relatorio-inicio]",
  );
  const relatorioFim = document.querySelector("[data-admin-relatorio-fim]");

  if (relatorioCadastrados) {
    relatorioCadastrados.textContent = String(linhasUsuarios.length);
  }

  function dentroDoPeriodo(linha) {
    const criada = linha.dataset.criadaEm ? linha.dataset.criadaEm.slice(0, 10) : "";
    const inicio = valor(relatorioInicio);
    const fim = valor(relatorioFim);
    if (inicio && criada && criada < inicio) {
      return false;
    }
    if (fim && criada && criada > fim) {
      return false;
    }
    return true;
  }

  function desenharDistribuicao(container, chave, rotulo) {
    if (!container) {
      return;
    }
    const contagens = new Map();
    linhasOcorrencias
      .filter(dentroDoPeriodo)
      .forEach(function (linha) {
        const identificador = linha.dataset[chave] || "";
        if (!identificador) {
          return;
        }
        const nome = linha.dataset[rotulo] || identificador;
        const atual = contagens.get(identificador) || { nome: nome, total: 0 };
        atual.total += 1;
        contagens.set(identificador, atual);
      });

    container.innerHTML = "";
    if (!contagens.size) {
      const vazio = document.createElement("p");
      vazio.className = "mb-0 text-[0.75rem] text-[#879389]";
      vazio.textContent = "Nenhuma ocorrência no período selecionado.";
      container.appendChild(vazio);
      return;
    }

    contagens.forEach(function (item) {
      const linha = document.createElement("div");
      linha.className = "flex items-center justify-between gap-3 text-[0.75rem]";
      const nome = document.createElement("span");
      nome.className = "font-semibold text-tinta";
      nome.textContent = item.nome;
      const total = document.createElement("strong");
      total.className = "font-extrabold text-verde-escuro";
      total.textContent = String(item.total);
      linha.appendChild(nome);
      linha.appendChild(total);
      container.appendChild(linha);
    });
  }

  function atualizarRelatorio() {
    desenharDistribuicao(relatorioTipos, "tipo", "rotuloTipo");
    desenharDistribuicao(relatorioStatus, "status", "rotuloStatus");
  }

  if (relatorioInicio) {
    relatorioInicio.addEventListener("change", atualizarRelatorio);
  }
  if (relatorioFim) {
    relatorioFim.addEventListener("change", atualizarRelatorio);
  }
  atualizarRelatorio();

  const statusAcoes = document.querySelector("[data-admin-usuarios-status]");
  const statusOcorrencias = document.querySelector(
    "[data-admin-ocorrencias-status]",
  );
  const statusTipos = document.querySelector("[data-admin-tipos-status]");
  const statusRegioes = document.querySelector("[data-admin-regioes-status]");
  const modais = Array.from(
    document.querySelectorAll(
      "[data-admin-usuario-modal], [data-admin-ocorrencia-modal], [data-admin-tipo-modal], [data-admin-regiao-modal]",
    ),
  );
  let modalAberto = null;
  let ultimoFoco = null;
  let usuarioSelecionado = null;
  let registroSelecionado = null;

  function focoNoModal(modal) {
    const primeiro = modal.querySelector(
      'button, textarea, input, select, [tabindex]:not([tabindex="-1"])',
    );
    if (primeiro) {
      primeiro.focus();
    }
  }

  function preencherCampo(modal, seletor, valor) {
    const campo = modal.querySelector(seletor);
    if (campo) {
      campo.value = valor || "";
    }
  }

  function preencherRotulo(modal, seletor, texto) {
    const rotulo = modal.querySelector(seletor);
    if (rotulo) {
      rotulo.textContent = texto || "registro selecionado";
    }
  }

  function abrirModal(modal, botao) {
    if (!modal) {
      return;
    }
    if (modalAberto) {
      fecharModal(false);
    }
    ultimoFoco = botao;
    registroSelecionado = null;

    if (modal.dataset.adminUsuarioModal) {
      usuarioSelecionado = {
        id: botao ? botao.dataset.usuarioId : "",
        nome: botao ? botao.dataset.usuarioNome : "",
        banirUrl: botao ? botao.dataset.usuarioBanirUrl : "",
        desbanirUrl: botao ? botao.dataset.usuarioDesbanirUrl : "",
      };
      modal.querySelectorAll("[data-admin-usuario-nome]").forEach(function (nome) {
        nome.textContent = usuarioSelecionado.nome || "usuário selecionado";
      });
    } else if (modal.dataset.adminTipoModal) {
      registroSelecionado = {
        valor: botao ? botao.dataset.tipoValor : "",
        rotulo: botao ? botao.dataset.tipoRotulo : "",
      };
      preencherRotulo(
        modal,
        "[data-admin-tipo-selecionado]",
        registroSelecionado.rotulo,
      );
      preencherCampo(
        modal,
        "[data-admin-tipo-codigo]",
        registroSelecionado.valor,
      );
      preencherCampo(
        modal,
        "[data-admin-tipo-nome]",
        registroSelecionado.rotulo,
      );
    } else if (modal.dataset.adminRegiaoModal) {
      registroSelecionado = {
        valor: botao ? botao.dataset.regiaoId : "",
        rotulo: botao ? botao.dataset.regiaoNome : "",
        codigo: botao ? botao.dataset.regiaoCodigo : "",
      };
      preencherRotulo(
        modal,
        "[data-admin-regiao-selecionado]",
        registroSelecionado.rotulo,
      );
      preencherCampo(
        modal,
        "[data-admin-regiao-id]",
        registroSelecionado.valor,
      );
      preencherCampo(
        modal,
        "[data-admin-regiao-codigo]",
        registroSelecionado.codigo,
      );
      preencherCampo(
        modal,
        "[data-admin-regiao-nome]",
        registroSelecionado.rotulo,
      );
    }

    modal.hidden = false;
    modalAberto = modal;
    document.body.classList.add("perfil-modal-aberto");
    focoNoModal(modal);
  }

  function abrirModalOcorrencia(botao) {
    const modal = modais.find(function (item) {
      return item.dataset.adminOcorrenciaModal === "editar";
    });
    if (!modal) {
      return;
    }
    const linha = botao ? botao.closest("[data-admin-ocorrencia]") : null;
    const dados = linha ? linha.dataset : {};
    const id = botao ? botao.dataset.ocorrenciaId : "";

    const campoId = modal.querySelector("[data-admin-ocorrencia-id]");
    if (campoId) {
      campoId.value = id || "";
    }
    const exibicaoId = modal.querySelector("[data-admin-ocorrencia-id-exibicao]");
    if (exibicaoId) {
      exibicaoId.textContent = id || "—";
    }
    const descricao = modal.querySelector("[data-admin-ocorrencia-descricao]");
    if (descricao) {
      descricao.textContent =
        dados.ocorrenciaDescricao || "Sem descrição informada.";
    }
    const tipo = modal.querySelector("[data-admin-ocorrencia-tipo]");
    if (tipo) {
      tipo.textContent = dados.rotuloTipo || "Tipo não informado";
    }

    const form = modal.querySelector('[data-admin-ocorrencia-form="editar"]');
    if (form) {
      form.dataset.statusUrl = botao ? botao.dataset.statusUrl || "" : "";
      const campoStatus = form.querySelector(
        '[data-admin-ocorrencia-campo="status"]',
      );
      if (campoStatus) {
        campoStatus.value = dados.ocorrenciaStatus || "";
      }
      const statusFormulario = form.querySelector(
        "[data-admin-ocorrencia-form-status]",
      );
      if (statusFormulario) {
        statusFormulario.textContent = "";
      }
    }
    if (statusOcorrencias) {
      statusOcorrencias.textContent = "";
    }
    abrirModal(modal, botao);
  }

  function fecharModal(restaurarFoco) {
    if (!modalAberto) {
      return;
    }
    const modal = modalAberto;
    const form = modal.querySelector("form");
    if (form) {
      form.reset();
    }
    const erro = modal.querySelector("[data-admin-usuario-erro], [data-admin-tipo-erro], [data-admin-regiao-erro]");
    if (erro) {
      erro.hidden = true;
    }
    if (statusOcorrencias && modal.dataset.adminOcorrenciaModal) {
      statusOcorrencias.textContent = "";
    }
    modal.hidden = true;
    modalAberto = null;
    usuarioSelecionado = null;
    registroSelecionado = null;
    document.body.classList.remove("perfil-modal-aberto");
    if (restaurarFoco && ultimoFoco) {
      ultimoFoco.focus();
    }
    ultimoFoco = null;
  }

  function validarMotivo(modal) {
    const campo = modal.querySelector("[data-admin-usuario-motivo]");
    const erro = modal.querySelector("[data-admin-usuario-erro]");
    if (!campo || !erro) {
      return true;
    }
    const valido = campo.value.trim().length >= 5;
    erro.hidden = valido;
    campo.setAttribute("aria-invalid", valido ? "false" : "true");
    if (!valido) {
      campo.focus();
    }
    return valido;
  }

  function atualizarStatusVisualUsuario(linha, banido, motivo) {
    const celulaStatus = linha.querySelector(
      "[data-admin-usuario-status-cell]",
    );
    const botao = linha.querySelector("[data-admin-usuario-acao]");
    if (!celulaStatus || !botao) {
      return;
    }

    celulaStatus.innerHTML = "";
    const etiqueta = document.createElement("span");
    etiqueta.className = banido
      ? "inline-flex min-h-[1.75rem] items-center rounded-full bg-red-50 px-2.5 py-1 text-[0.6875rem] font-extrabold text-red-700"
      : "inline-flex min-h-[1.75rem] items-center rounded-full bg-salvia/70 px-2.5 py-1 text-[0.6875rem] font-extrabold text-verde-escuro";
    etiqueta.textContent = banido ? "Banido" : "Ativo";
    celulaStatus.appendChild(etiqueta);

    if (banido && motivo) {
      const detalhe = document.createElement("span");
      detalhe.className =
        "mt-1 block max-w-[18rem] break-words text-[0.6875rem] leading-relaxed text-[#879389]";
      detalhe.textContent = "Motivo: " + motivo;
      celulaStatus.appendChild(detalhe);
    }

    linha.dataset.status = banido ? "banido" : "ativo";
    botao.dataset.adminUsuarioAcao = banido ? "desbanir" : "banir";
    botao.className = banido
      ? "inline-flex min-h-[2.25rem] items-center rounded-xl border border-verde px-3 text-[0.75rem] font-extrabold text-verde transition hover:bg-salvia/40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-verde"
      : "inline-flex min-h-[2.25rem] items-center rounded-xl border border-red-200 px-3 text-[0.75rem] font-extrabold text-red-700 transition hover:bg-red-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-red-600";
    botao.textContent = banido ? "Desbanir usuário" : "Banir usuário";
  }

  function validarRegiao(modal) {
    const codigo = modal.querySelector("[data-admin-regiao-codigo]");
    const nome = modal.querySelector("[data-admin-regiao-nome]");
    const erro = modal.querySelector("[data-admin-regiao-erro]");
    const valido = Boolean(valor(codigo) && valor(nome));
    if (erro) {
      erro.hidden = valido;
    }
    if (!valido && codigo && !valor(codigo)) {
      codigo.focus();
    } else if (!valido && nome) {
      nome.focus();
    }
    return valido;
  }

  function validarTipo(modal) {
    if (modal.dataset.adminTipoModal === "desativar") {
      return true;
    }
    const codigo = modal.querySelector("[data-admin-tipo-codigo]");
    const nome = modal.querySelector("[data-admin-tipo-nome]");
    const erro = modal.querySelector("[data-admin-tipo-erro]");
    const valido = Boolean(valor(codigo) && valor(nome));
    if (erro) {
      erro.hidden = valido;
    }
    if (!valido && codigo && !valor(codigo)) {
      codigo.focus();
    } else if (!valido && nome) {
      nome.focus();
    }
    return valido;
  }

  document.addEventListener("click", function (evento) {
    const acaoOcorrencia = evento.target.closest(
      '[data-admin-ocorrencia-acao="editar"]',
    );
    if (acaoOcorrencia) {
      abrirModalOcorrencia(acaoOcorrencia);
      return;
    }

    const acaoStatus = evento.target.closest(
      '[data-admin-ocorrencia-acao="atualizar-status"]',
    );
    if (acaoStatus) {
      const visiveis = linhasOcorrencias.filter(function (linha) {
        return !linha.hidden;
      });
      if (visiveis.length === 1) {
        const botaoEditar = visiveis[0].querySelector(
          '[data-admin-ocorrencia-acao="editar"]',
        );
        if (botaoEditar) {
          abrirModalOcorrencia(botaoEditar);
          return;
        }
      }
      if (buscaOcorrencias) {
        buscaOcorrencias.focus();
      }
      if (statusOcorrencias) {
        statusOcorrencias.textContent = visiveis.length
          ? "Filtre até restar uma ocorrência ou use “Editar ocorrência” na linha desejada."
          : "Não há ocorrências visíveis para atualizar.";
      }
      return;
    }

    const acaoTipo = evento.target.closest("[data-admin-tipo-acao]");
    if (acaoTipo) {
      const modal = modais.find(function (item) {
        return item.dataset.adminTipoModal === acaoTipo.dataset.adminTipoAcao;
      });
      abrirModal(modal, acaoTipo);
      return;
    }

    const acaoRegiao = evento.target.closest("[data-admin-regiao-acao]");
    if (acaoRegiao) {
      const modal = modais.find(function (item) {
        return item.dataset.adminRegiaoModal === acaoRegiao.dataset.adminRegiaoAcao;
      });
      abrirModal(modal, acaoRegiao);
      return;
    }

    const acao = evento.target.closest("[data-admin-usuario-acao]");
    if (acao) {
      const modal = modais.find(function (item) {
        return item.dataset.adminUsuarioModal === acao.dataset.adminUsuarioAcao;
      });
      abrirModal(modal, acao);
      return;
    }
    if (
      evento.target.closest(
        "[data-admin-usuario-fechar], [data-admin-ocorrencia-fechar], [data-admin-tipo-fechar], [data-admin-regiao-fechar]",
      )
    ) {
      fecharModal(true);
      return;
    }
    if (modalAberto && evento.target === modalAberto) {
      fecharModal(true);
    }
  });

  modais.forEach(function (modal) {
    const campo = modal.querySelector("[data-admin-usuario-motivo]");
    if (campo) {
      campo.addEventListener("input", function () {
        if (!campo.getAttribute("aria-invalid")) {
          return;
        }
        validarMotivo(modal);
      });
    }

    const formUsuario = modal.querySelector("[data-admin-usuario-form]");
    if (formUsuario) {
      formUsuario.addEventListener("submit", async function (evento) {
        evento.preventDefault();
        const acao = modal.dataset.adminUsuarioModal;
        const banir = acao === "banir";
        if (banir && !validarMotivo(modal)) {
          return;
        }
        const url = usuarioSelecionado
          ? banir
            ? usuarioSelecionado.banirUrl
            : usuarioSelecionado.desbanirUrl
          : "";
        const botaoEnviar = formUsuario.querySelector('[type="submit"]');
        if (!url || !usuarioSelecionado) {
          if (statusAcoes) {
            statusAcoes.textContent =
              "Não foi possível identificar a conta selecionada. Atualize a página e tente novamente.";
          }
          return;
        }
        if (statusAcoes) {
          statusAcoes.textContent = "";
        }
        if (botaoEnviar) {
          botaoEnviar.disabled = true;
        }

        try {
          const tokenCsrf = csrfToken(formUsuario);
          const corpo = new URLSearchParams({
            csrfmiddlewaretoken: tokenCsrf,
          });
          if (banir) {
            corpo.set("motivo", campo ? campo.value.trim() : "");
          }
          const resposta = await fetch(url, {
            method: "POST",
            headers: {
              "Content-Type": "application/x-www-form-urlencoded",
              "X-CSRFToken": tokenCsrf,
            },
            body: corpo,
            credentials: "same-origin",
          });
          let dados;
          try {
            dados = await resposta.json();
          } catch (erro) {
            throw new Error(
              resposta.status === 403
                ? "Sua sessão expirou ou não permite essa ação. Atualize a página e tente novamente."
                : "O servidor não retornou uma resposta válida. Tente novamente.",
            );
          }
          if (!resposta.ok) {
            throw new Error(dados.detail || "Não foi possível alterar a conta.");
          }

          const linha = linhasUsuarios.find(function (item) {
            return item.dataset.usuarioId === String(dados.id);
          });
          let focoRestauravel = true;
          if (linha) {
            atualizarStatusVisualUsuario(linha, !dados.is_active, dados.motivo);
            filtrarUsuarios();
            const linhaDoFoco = ultimoFoco
              ? ultimoFoco.closest("[data-admin-usuario]")
              : null;
            focoRestauravel = !linhaDoFoco || !linhaDoFoco.hidden;
          }
          if (statusAcoes) {
            statusAcoes.textContent = dados.detail;
          }
          fecharModal(focoRestauravel);
          if (!focoRestauravel) {
            if (filtroStatusUsuarios) {
              filtroStatusUsuarios.focus();
            } else if (buscaUsuarios) {
              buscaUsuarios.focus();
            }
          }
        } catch (erro) {
          if (statusAcoes) {
            statusAcoes.textContent =
              erro instanceof Error
                ? erro.message
                : "Não foi possível alterar a conta. Tente novamente.";
          }
        } finally {
          if (botaoEnviar) {
            botaoEnviar.disabled = false;
          }
        }
      });
    }

    const formTipo = modal.querySelector("[data-admin-tipo-form]");
    if (formTipo) {
      formTipo.addEventListener("submit", function (evento) {
        evento.preventDefault();
        if (!validarTipo(modal)) {
          return;
        }
        const acao = modal.dataset.adminTipoModal;
        const dados = {
          acao: acao,
          tipo: valor(modal.querySelector("[data-admin-tipo-codigo]")),
          rotulo: valor(modal.querySelector("[data-admin-tipo-nome]")),
        };
        registrar(
          acao === "novo" ? "criarTipo" : acao === "editar" ? "editarTipo" : "desativarTipo",
          dados,
        );
        if (statusTipos) {
          statusTipos.textContent = "";
        }
        fecharModal(true);
      });
    }

    const formRegiao = modal.querySelector("[data-admin-regiao-form]");
    if (formRegiao) {
      formRegiao.addEventListener("submit", function (evento) {
        evento.preventDefault();
        if (!validarRegiao(modal)) {
          return;
        }
        const acao = modal.dataset.adminRegiaoModal;
        const dados = {
          acao: acao,
          regiaoId: registroSelecionado ? registroSelecionado.valor : "",
          codigo: valor(modal.querySelector("[data-admin-regiao-codigo]")),
          nome: valor(modal.querySelector("[data-admin-regiao-nome]")),
          limite: valor(modal.querySelector("[data-admin-regiao-limite]")),
        };
        registrar(acao === "nova" ? "criarRegiao" : "editarRegiao", dados);
        if (statusRegioes) {
          statusRegioes.textContent = "";
        }
        fecharModal(true);
      });
    }
  });

  const formOcorrencia = document.querySelector(
    '[data-admin-ocorrencia-form="editar"]',
  );
  if (formOcorrencia) {
    formOcorrencia.addEventListener("submit", async function (evento) {
      evento.preventDefault();
      const id = valor(formOcorrencia.querySelector("[data-admin-ocorrencia-id]"));
      const campoStatus = formOcorrencia.querySelector(
        '[data-admin-ocorrencia-campo="status"]',
      );
      const statusFormulario = formOcorrencia.querySelector(
        "[data-admin-ocorrencia-form-status]",
      );
      if (!id) {
        if (statusFormulario) {
          statusFormulario.textContent =
            "Selecione uma ocorrência na tabela antes de continuar.";
        }
        return;
      }
      if (!campoStatus || !formOcorrencia.dataset.statusUrl) {
        if (statusFormulario) {
          statusFormulario.textContent =
            "Não foi possível identificar a ocorrência. Feche e abra a edição novamente.";
        }
        return;
      }

      const botaoSalvar = formOcorrencia.querySelector('[type="submit"]');
      if (botaoSalvar) {
        botaoSalvar.disabled = true;
      }
      if (statusFormulario) {
        statusFormulario.textContent = "";
      }

      try {
        const tokenCsrf = csrfToken(formOcorrencia);
        const resposta = await fetch(formOcorrencia.dataset.statusUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/x-www-form-urlencoded",
            "X-CSRFToken": tokenCsrf,
          },
          body: new URLSearchParams({
            status: campoStatus.value,
            csrfmiddlewaretoken: tokenCsrf,
          }),
          credentials: "same-origin",
        });
        const respostaTexto = await resposta.text();
        let dados;
        try {
          dados = JSON.parse(respostaTexto);
        } catch (erro) {
          if (resposta.status === 403) {
            throw new Error(
              "Sua sessão expirou ou não permite essa alteração. Atualize a página e tente novamente.",
            );
          }
          throw new Error(
            "O servidor não retornou uma resposta válida. Tente novamente.",
          );
        }
        if (!resposta.ok) {
          throw new Error(
            dados.detail || "Não foi possível atualizar o status.",
          );
        }

        const linha = linhasOcorrencias.find(function (item) {
          return item.dataset.ocorrenciaId === String(dados.id);
        });
        if (linha) {
          linha.dataset.status = dados.status;
          linha.dataset.ocorrenciaStatus = dados.status;
          linha.dataset.rotuloStatus = dados.status_display;
          const etiqueta = linha.querySelector(
            "[data-admin-ocorrencia-status-label]",
          );
          if (etiqueta) {
            etiqueta.textContent = dados.status_display;
          }
        }
        filtrarOcorrencias();
        if (statusOcorrencias) {
          statusOcorrencias.textContent = "Status atualizado com sucesso.";
        }
        fecharModal(true);
      } catch (erro) {
        if (statusFormulario) {
          statusFormulario.textContent =
            erro instanceof Error
              ? erro.message
              : "Não foi possível atualizar o status. Tente novamente.";
        }
      } finally {
        if (botaoSalvar) {
          botaoSalvar.disabled = false;
        }
      }
    });
  }

  document.addEventListener("keydown", function (evento) {
    if (!modalAberto) {
      return;
    }
    if (evento.key === "Escape") {
      fecharModal(true);
      return;
    }
    if (evento.key !== "Tab") {
      return;
    }
    const focaveis = Array.from(
      modalAberto.querySelectorAll(
        "button, textarea, input, select, [tabindex]:not([tabindex='-1'])",
      ),
    ).filter(function (elemento) {
      return !elemento.disabled && elemento.offsetParent !== null;
    });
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
})();
