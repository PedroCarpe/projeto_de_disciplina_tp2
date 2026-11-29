from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import render

from ocorrencias.models import Ocorrencia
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
