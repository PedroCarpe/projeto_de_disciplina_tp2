import csv
from datetime import date

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.http import (
    HttpRequest,
    HttpResponse,
    HttpResponseForbidden,
    JsonResponse,
    QueryDict,
)
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from ocorrencias.models import Ocorrencia
from ocorrencias.services import atualizar_status_ocorrencia
from regioes.models import Regiao
from usuarios.models import BanimentoUsuario

ROTULOS_RELATORIO = {
    "ocorrencias": "Ocorrências no período",
    "resolvidas": "Ocorrências resolvidas",
    "taxa_resolucao": "Taxa de resolução (%)",
    "novos_cadastros": "Novos cadastros",
    "acessaram": "Usuários que acessaram",
    "usuarios_ativos": "Usuários ativos",
}


def ler_periodo(dados: QueryDict) -> tuple[date | None, date | None, str]:
    """Lê o período do relatório e devolve (início, fim, mensagem de erro)."""
    try:
        inicio = (
            date.fromisoformat(dados["relatorio_inicio"])
            if dados.get("relatorio_inicio")
            else None
        )
        fim = (
            date.fromisoformat(dados["relatorio_fim"])
            if dados.get("relatorio_fim")
            else None
        )
    except ValueError:
        return None, None, "Informe datas válidas."
    if inicio and fim and inicio > fim:
        return None, None, "A data inicial deve ser anterior à final."
    return inicio, fim, ""


def montar_relatorio(inicio: date | None, fim: date | None) -> dict:
    """Calcula os indicadores de uso da plataforma no período informado."""
    ocorrencias = Ocorrencia.objects.all()
    cadastros = User.objects.all()
    # shortcut: o Django guarda só o último login; registrar cada acesso
    # exigiria uma tabela de logs.
    acessos = User.objects.filter(last_login__isnull=False)
    if inicio:
        ocorrencias = ocorrencias.filter(criada_em__date__gte=inicio)
        cadastros = cadastros.filter(date_joined__date__gte=inicio)
        acessos = acessos.filter(last_login__date__gte=inicio)
    if fim:
        ocorrencias = ocorrencias.filter(criada_em__date__lte=fim)
        cadastros = cadastros.filter(date_joined__date__lte=fim)
        acessos = acessos.filter(last_login__date__lte=fim)

    total = ocorrencias.count()
    resolvidas = ocorrencias.filter(status=Ocorrencia.Status.RESOLVIDO).count()
    return {
        "ocorrencias": total,
        "resolvidas": resolvidas,
        "taxa_resolucao": round(100 * resolvidas / total) if total else 0,
        "novos_cadastros": cadastros.count(),
        "acessaram": acessos.count(),
        "usuarios_ativos": User.objects.filter(is_active=True).count(),
    }


def exportar_relatorio_csv(
    relatorio: dict, inicio: date | None, fim: date | None
) -> HttpResponse:
    """Devolve o relatório como arquivo CSV para download."""
    resposta = HttpResponse(content_type="text/csv; charset=utf-8")
    resposta["Content-Disposition"] = 'attachment; filename="relatorio.csv"'
    resposta.write("\ufeff")  # BOM: faz o Excel reconhecer os acentos
    escritor = csv.writer(resposta)
    escritor.writerow(["Indicador", "Valor"])
    escritor.writerow(["Início", inicio.isoformat() if inicio else "—"])
    escritor.writerow(["Fim", fim.isoformat() if fim else "—"])
    for chave, rotulo in ROTULOS_RELATORIO.items():
        escritor.writerow([rotulo, relatorio[chave]])
    return resposta


@login_required(login_url="login")
def painel_view(request: HttpRequest) -> HttpResponse:
    """Painel administrativo com os dados já disponíveis no banco."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Acesso restrito aos administradores.")

    inicio, fim, erro = ler_periodo(request.GET)
    relatorio = montar_relatorio(inicio, fim)
    if request.GET.get("formato") == "csv" and not erro:
        return exportar_relatorio_csv(relatorio, inicio, fim)

    return render(
        request,
        "administracao/painel.html",
        {
            "ocorrencias": Ocorrencia.objects.select_related(
                "usuario", "regiao"
            ).order_by("-criada_em")[:50],
            "tipos": Ocorrencia.Tipo.choices,
            "status": Ocorrencia.Status.choices,
            "regioes": Regiao.objects.order_by("nome"),
            "usuarios": User.objects.select_related("banimento").order_by("username"),
            "relatorio": relatorio,
            "periodo": {"inicio": inicio, "fim": fim, "erro": erro},
        },
    )


@login_required(login_url="login")
@require_POST
def atualizar_status_ocorrencia_view(
    request: HttpRequest, ocorrencia_id: int
) -> JsonResponse:
    """Atualiza somente o status de uma ocorrência pelo painel administrativo."""
    if not request.user.is_staff or not request.user.has_perm(
        "ocorrencias.change_ocorrencia"
    ):
        return JsonResponse(
            {"detail": "Você não tem permissão para alterar ocorrências."},
            status=403,
        )

    ocorrencia = get_object_or_404(Ocorrencia, pk=ocorrencia_id)
    status = request.POST.get("status", "")
    if status not in Ocorrencia.Status.values:
        return JsonResponse(
            {"detail": "Selecione um status válido para a ocorrência."},
            status=400,
        )

    atualizar_status_ocorrencia(ocorrencia, status, request.user)
    return JsonResponse(
        {
            "id": ocorrencia.pk,
            "status": ocorrencia.status,
            "status_display": ocorrencia.get_status_display(),
        }
    )


def _pode_gerenciar_usuarios(request: HttpRequest) -> bool:
    return request.user.is_staff and request.user.has_perm("auth.change_user")


@login_required(login_url="login")
@require_POST
def banir_usuario_view(request: HttpRequest, usuario_id: int) -> JsonResponse:
    """Desativa uma conta e guarda o motivo informado pelo administrador."""
    if not _pode_gerenciar_usuarios(request):
        return JsonResponse(
            {"detail": "Você não tem permissão para banir usuários."},
            status=403,
        )

    motivo = (request.POST.get("motivo") or "").strip()
    if len(motivo) < 5:
        return JsonResponse(
            {"detail": "Informe um motivo com pelo menos 5 caracteres."},
            status=400,
        )

    with transaction.atomic():
        superusuarios_ativos = list(
            User.objects.select_for_update()
            .filter(is_active=True, is_superuser=True)
            .order_by("pk")
            .values_list("pk", flat=True)
        )
        usuario = get_object_or_404(
            User.objects.select_for_update(),
            pk=usuario_id,
        )
        if usuario.pk == request.user.pk:
            return JsonResponse(
                {"detail": "Você não pode banir a própria conta."},
                status=400,
            )
        if not usuario.is_active:
            return JsonResponse(
                {"detail": "Esta conta já está inativa."},
                status=409,
            )
        if usuario.is_superuser and len(superusuarios_ativos) <= 1:
            return JsonResponse(
                {"detail": "Não é possível banir o último superusuário ativo."},
                status=400,
            )

        BanimentoUsuario.objects.update_or_create(
            usuario=usuario,
            defaults={"motivo": motivo, "aplicado_por": request.user},
        )
        usuario.is_active = False
        usuario.save(update_fields=["is_active"])

    return JsonResponse(
        {
            "id": usuario.pk,
            "is_active": usuario.is_active,
            "motivo": motivo,
            "detail": "Usuário banido.",
        }
    )


@login_required(login_url="login")
@require_POST
def desbanir_usuario_view(request: HttpRequest, usuario_id: int) -> JsonResponse:
    """Reativa uma conta inativa e remove o motivo do banimento atual."""
    if not _pode_gerenciar_usuarios(request):
        return JsonResponse(
            {"detail": "Você não tem permissão para reativar usuários."},
            status=403,
        )

    with transaction.atomic():
        usuario = get_object_or_404(
            User.objects.select_for_update(),
            pk=usuario_id,
        )
        if usuario.is_active:
            return JsonResponse(
                {"detail": "Esta conta já está ativa."},
                status=409,
            )

        usuario.is_active = True
        usuario.save(update_fields=["is_active"])
        BanimentoUsuario.objects.filter(usuario=usuario).delete()

    return JsonResponse(
        {
            "id": usuario.pk,
            "is_active": usuario.is_active,
            "detail": "Usuário reativado.",
        }
    )
