from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from ocorrencias.models import HistoricoStatusOcorrencia, Ocorrencia
from ocorrencias.services import historico_status_para_exibicao
from regioes.models import Regiao


@login_required(login_url="login")
def notificacoes_view(request: HttpRequest) -> HttpResponse:
    """Exibe a central de alertas com os dados de referência do frontend."""
    return render(
        request,
        "usuarios/notificacoes.html",
        {
            "tipos": Ocorrencia.Tipo.choices,
            "regioes": Regiao.objects.order_by("nome"),
        },
    )


@login_required(login_url="login")
def perfil_view(request: HttpRequest) -> HttpResponse:
    """Renderiza as ocorrências reais registradas pelo usuário autenticado."""
    ocorrencias = (
        Ocorrencia.objects.filter(usuario=request.user)
        .select_related("regiao")
        .prefetch_related(
            Prefetch(
                "mudancas_status",
                queryset=HistoricoStatusOcorrencia.objects.order_by(
                    "alterado_em", "pk"
                ),
            )
        )
        .order_by("-criada_em")
    )
    icones = {
        Ocorrencia.Tipo.BURACO: "buraco",
        Ocorrencia.Tipo.CALCADA: "calcada",
        Ocorrencia.Tipo.ILUMINACAO: "iluminacao",
        Ocorrencia.Tipo.LIXO: "lixo",
        Ocorrencia.Tipo.ALAGAMENTO: "alagamento",
        Ocorrencia.Tipo.ARVORE: "arvore",
    }

    dados_ocorrencias = []
    for ocorrencia in ocorrencias:
        descricao = ocorrencia.descricao or "Sem descrição informada."
        if ocorrencia.localizacao:
            localizacao = (
                f"{ocorrencia.regiao.nome} — "
                f"{ocorrencia.localizacao.y:.5f}, {ocorrencia.localizacao.x:.5f}"
                if ocorrencia.regiao
                else (
                    f"{ocorrencia.localizacao.y:.5f}, "
                    f"{ocorrencia.localizacao.x:.5f}"
                )
            )
        else:
            localizacao = (
                ocorrencia.regiao.nome
                if ocorrencia.regiao
                else "Localização não informada"
            )

        dados_ocorrencias.append(
            {
                "id": ocorrencia.pk,
                "tipo": ocorrencia.get_tipo_display(),
                "icone": icones.get(ocorrencia.tipo, "outros"),
                "descricaoResumida": descricao[:140],
                "descricaoCompleta": descricao,
                "registro": ocorrencia.criada_em.isoformat(),
                "localizacao": localizacao,
                "status": ocorrencia.get_status_display(),
                "historico": historico_status_para_exibicao(ocorrencia),
            }
        )

    return render(
        request,
        "usuarios/perfil.html",
        {"ocorrencias_perfil": dados_ocorrencias},
    )
