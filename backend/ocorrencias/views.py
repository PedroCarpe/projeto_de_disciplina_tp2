from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from usuarios.services.notificacoes import notificar_nova_ocorrencia

from .forms import OcorrenciaForm


@login_required
def registrar_ocorrencia_view(request: HttpRequest) -> HttpResponse:
    """Exibe o formulário ou salva uma ocorrência enviada por POST."""

    if request.method == "POST":
        formulario = OcorrenciaForm(request.POST)

        if formulario.is_valid():
            with transaction.atomic():
                ocorrencia = formulario.save(request.user)
                notificar_nova_ocorrencia(ocorrencia)

            messages.success(request, "Ocorrência registrada com sucesso.")
            return redirect("registrar_ocorrencia")
    else:
        formulario = OcorrenciaForm()

    return render(
        request,
        "ocorrencias/registrar_ocorrencia.html",
        {
            "formulario": formulario,
            "tipos": formulario.fields["tipo"].choices,
        },
    )
