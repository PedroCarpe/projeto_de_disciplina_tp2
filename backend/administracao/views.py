from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from ocorrencias.models import Ocorrencia
from ocorrencias.services import atualizar_status_ocorrencia
from regioes.models import Regiao


@login_required(login_url="login")
def painel_view(request: HttpRequest) -> HttpResponse:
    """Painel administrativo com os dados já disponíveis no banco."""
    if not request.user.is_staff:
        return HttpResponseForbidden("Acesso restrito aos administradores.")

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
            "usuarios": User.objects.order_by("username"),
            "relatorio": {
                "ocorrencias": Ocorrencia.objects.count(),
                "usuarios_ativos": User.objects.filter(is_active=True).count(),
            },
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
