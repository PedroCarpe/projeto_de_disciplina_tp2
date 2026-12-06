import json

from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.db import transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
    require_POST,
)

from ocorrencias.models import HistoricoStatusOcorrencia, Ocorrencia
from ocorrencias.services import historico_status_para_exibicao
from regioes.models import Regiao
from usuarios.models import (
    FavoritoOcorrencia,
    Notificacao,
    PreferenciaNotificacao,
    TipoPreferencia,
)


@login_required(login_url="login")
def notificacoes_view(request: HttpRequest) -> HttpResponse:
    """Exibe as notificações do usuário e suas opções de preferência."""
    notificacoes = Notificacao.objects.filter(usuario=request.user)
    favoritos = FavoritoOcorrencia.objects.filter(usuario=request.user).select_related(
        "ocorrencia",
        "ocorrencia__regiao",
    )
    nao_lidas = notificacoes.filter(lida=False).count()
    filtro = request.GET.get("lida", "todas")

    if filtro == "true":
        notificacoes = notificacoes.filter(lida=True)
    elif filtro == "false":
        notificacoes = notificacoes.filter(lida=False)
    else:
        filtro = "todas"

    return render(
        request,
        "usuarios/notificacoes.html",
        {
            "notificacoes": notificacoes.select_related("ocorrencia__regiao"),
            "favoritos": [
                {
                    "id": favorito.pk,
                    "ocorrencia_id": favorito.ocorrencia_id,
                    "tipo": favorito.ocorrencia.get_tipo_display(),
                    "status": favorito.ocorrencia.get_status_display(),
                    "titulo": f"Ocorrência #{favorito.ocorrencia_id}",
                    "localizacao": (
                        favorito.ocorrencia.regiao.nome
                        if favorito.ocorrencia.regiao
                        else (
                            f"{favorito.ocorrencia.localizacao.y:.5f}, "
                            f"{favorito.ocorrencia.localizacao.x:.5f}"
                            if favorito.ocorrencia.localizacao
                            else "Localização não informada"
                        )
                    ),
                    "acompanhando_desde": favorito.criado_em,
                }
                for favorito in favoritos
            ],
            "nao_lidas": nao_lidas,
            "filtro": filtro,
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
                else (f"{ocorrencia.localizacao.y:.5f}, {ocorrencia.localizacao.x:.5f}")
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


@login_required(login_url="login")
@require_http_methods(["GET", "POST"])
def favoritos_view(request: HttpRequest) -> JsonResponse:
    """Lista favoritos ou registra uma nova ocorrência acompanhada."""

    if request.method == "GET":
        favoritos = FavoritoOcorrencia.objects.filter(
            usuario=request.user
        ).select_related("ocorrencia", "ocorrencia__regiao")

        dados = [
            {
                "id": favorito.pk,
                "ocorrencia": {
                    "id": favorito.ocorrencia_id,
                    "tipo": favorito.ocorrencia.get_tipo_display(),
                    "status": favorito.ocorrencia.get_status_display(),
                    "descricao": favorito.ocorrencia.descricao,
                    "criada_em": favorito.ocorrencia.criada_em.isoformat(),
                    "regiao": (
                        favorito.ocorrencia.regiao.nome
                        if favorito.ocorrencia.regiao
                        else None
                    ),
                },
                "criado_em": favorito.criado_em.isoformat(),
            }
            for favorito in favoritos
        ]

        return JsonResponse({"favoritos": dados})

    try:
        dados = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"erro": "O corpo da requisição deve conter um JSON válido."},
            status=400,
        )

    if not isinstance(dados, dict):
        return JsonResponse(
            {"erro": "Envie um objeto JSON."},
            status=400,
        )

    ocorrencia_id = dados.get("ocorrencia_id")

    if (
        isinstance(ocorrencia_id, bool)
        or not isinstance(ocorrencia_id, int)
        or ocorrencia_id <= 0
    ):
        return JsonResponse(
            {"erro": "Informe um ID de ocorrência válido."},
            status=400,
        )

    ocorrencia = get_object_or_404(Ocorrencia, pk=ocorrencia_id)

    favorito, criado = FavoritoOcorrencia.objects.get_or_create(
        usuario=request.user,
        ocorrencia=ocorrencia,
    )

    return JsonResponse(
        {
            "id": favorito.pk,
            "ocorrencia_id": ocorrencia.pk,
            "criado": criado,
        },
        status=201 if criado else 200,
    )


@login_required(login_url="login")
@require_http_methods(["DELETE"])
def favorito_remover_view(
    request: HttpRequest,
    favorito_id: int,
) -> HttpResponse:
    """Remove somente um favorito pertencente ao usuário autenticado."""

    favorito = get_object_or_404(
        FavoritoOcorrencia,
        pk=favorito_id,
        usuario=request.user,
    )

    favorito.delete()

    return HttpResponse(status=204)


@login_required(login_url="login")
@require_http_methods(["GET"])
def favorito_status_view(
    request: HttpRequest,
    ocorrencia_id: int,
) -> JsonResponse:
    """Consulta se uma ocorrência está favoritada pelo usuário."""

    ocorrencia = get_object_or_404(Ocorrencia, pk=ocorrencia_id)

    favorito = FavoritoOcorrencia.objects.filter(
        usuario=request.user,
        ocorrencia=ocorrencia,
    ).first()

    return JsonResponse(
        {
            "ocorrencia_id": ocorrencia.pk,
            "favoritado": favorito is not None,
            "favorito_id": favorito.pk if favorito else None,
        }
    )


def serializar_preferencias(preferencia):
    return {
        "tipos": list(
            preferencia.tipos.order_by("codigo").values_list(
                "codigo",
                flat=True,
            )
        ),
        "regioes": list(
            preferencia.regioes.order_by("pk").values_list(
                "pk",
                flat=True,
            )
        ),
        "todas_regioes": preferencia.todas_regioes,
        "notificar_status": preferencia.notificar_status,
        "notificar_tipos": preferencia.notificar_tipos,
        "notificar_regioes": preferencia.notificar_regioes,
    }


def validar_preferencias(dados):
    if not isinstance(dados, dict):
        raise ValueError("Os dados devem ser um objeto JSON.")

    campos_booleanos = (
        "todas_regioes",
        "notificar_status",
        "notificar_tipos",
        "notificar_regioes",
    )

    campos_obrigatorios = {
        "tipos",
        "regioes",
        *campos_booleanos,
    }

    if campos_obrigatorios - dados.keys():
        raise ValueError("Existem campos obrigatórios ausentes.")

    # Validar os campos booleanos.
    for campo in campos_booleanos:
        if not isinstance(dados[campo], bool):
            raise ValueError(f"O campo '{campo}' deve ser booleano.")

    tipos = dados["tipos"]
    regioes = dados["regioes"]

    # Validar a estrutura da lista de tipos.
    if not isinstance(tipos, list):
        raise ValueError("O campo 'tipos' deve ser uma lista.")

    if not all(isinstance(tipo, str) for tipo in tipos):
        raise ValueError("Os códigos dos tipos devem ser strings.")

    # Validar a estrutura da lista de regiões.
    if not isinstance(regioes, list):
        raise ValueError("O campo 'regioes' deve ser uma lista.")

    if not all(
        type(regiao) is int and 0 < regiao <= 9223372036854775807 for regiao in regioes
    ):
        raise ValueError(
            "Os identificadores das regiões devem ser inteiros positivos válidos."
        )

    # Consultar os tipos no banco de dados.
    tipos_encontrados = list(
        TipoPreferencia.objects.filter(
            codigo__in=tipos,
        )
    )

    codigos_encontrados = {tipo.codigo for tipo in tipos_encontrados}

    if codigos_encontrados != set(tipos):
        raise ValueError("Um ou mais tipos de ocorrência são inválidos.")

    # Consultar as regiões no banco de dados.
    regioes_encontradas = list(
        Regiao.objects.filter(
            pk__in=regioes,
        )
    )

    ids_encontrados = {regiao.pk for regiao in regioes_encontradas}

    if ids_encontrados != set(regioes):
        raise ValueError("Uma ou mais regiões são inválidas.")

    return tipos_encontrados, regioes_encontradas


@login_required(login_url="login")
@require_http_methods(["GET", "POST"])
def preferencias_view(request):

    if request.method == "GET":
        preferencia, _ = PreferenciaNotificacao.objects.get_or_create(
            usuario=request.user,
        )

        return JsonResponse(serializar_preferencias(preferencia))

    # Interpretar e validar os dados recebidos.
    try:
        dados = json.loads(request.body)

        tipos, regioes = validar_preferencias(dados)

    except (ValueError, UnicodeDecodeError) as erro:
        return JsonResponse(
            {"erro": str(erro)},
            status=400,
        )

    # Persistir as preferências de maneira atômica.
    with transaction.atomic():
        preferencia, _ = (
            PreferenciaNotificacao.objects.select_for_update().get_or_create(
                usuario=request.user,
            )
        )

        preferencia.todas_regioes = dados["todas_regioes"]
        preferencia.notificar_status = dados["notificar_status"]
        preferencia.notificar_tipos = dados["notificar_tipos"]
        preferencia.notificar_regioes = dados["notificar_regioes"]

        preferencia.save()

        preferencia.tipos.set(tipos)
        preferencia.regioes.set(regioes)

        resposta = serializar_preferencias(preferencia)

    return JsonResponse(resposta)


@login_required(login_url="login")
@require_GET
def alertas_view(request):
    notificacoes = Notificacao.objects.filter(usuario=request.user)

    lida = request.GET.get("lida")

    if lida == "true":
        notificacoes = notificacoes.filter(lida=True)
    elif lida == "false":
        notificacoes = notificacoes.filter(lida=False)
    elif lida is not None:
        return JsonResponse(
            {"erro": "Filtro inválido."},
            status=400,
        )

    dados = list(
        notificacoes.values(
            "id",
            "ocorrencia_id",
            "tipo",
            "mensagem",
            "lida",
            "criada_em",
            "lida_em",
        )
    )

    return JsonResponse({"notificacoes": dados})


@login_required(login_url="login")
@require_POST
def marcar_notificacao_lida_view(request, notificacao_id):
    notificacao = get_object_or_404(
        Notificacao,
        pk=notificacao_id,
        usuario=request.user,
    )

    notificacao.marcar_como_lida()

    return JsonResponse(
        {
            "id": notificacao.pk,
            "lida": notificacao.lida,
            "lida_em": notificacao.lida_em,
        }
    )


@login_required(login_url="login")
@require_POST
def marcar_todas_lidas_view(request):
    quantidade = Notificacao.objects.filter(
        usuario=request.user,
        lida=False,
    ).update(
        lida=True,
        lida_em=timezone.now(),
    )

    return JsonResponse({"marcadas": quantidade})


@login_required(login_url="login")
@require_GET
def contagem_notificacoes_view(request):
    quantidade = Notificacao.objects.filter(
        usuario=request.user,
        lida=False,
    ).count()

    return JsonResponse({"nao_lidas": quantidade})
