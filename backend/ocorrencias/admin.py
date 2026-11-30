from django.contrib import admin
from django.db import transaction
from django.http import HttpRequest

from usuarios.services.notificacoes import notificar_alteracao_status

from .models import Ocorrencia


@admin.register(Ocorrencia)
class OcorrenciaAdmin(admin.ModelAdmin):
    change_form_template = "admin/ocorrencias/ocorrencia/change_form.html"
    fields = (
        "status",
        "tipo",
        "usuario",
        "regiao",
        "descricao",
        "localizacao",
        "criada_em",
    )
    readonly_fields = (
        "tipo",
        "usuario",
        "regiao",
        "descricao",
        "localizacao",
        "criada_em",
    )
    list_display = ("tipo", "status", "usuario", "criada_em")
    list_select_related = ("usuario",)
    list_filter = ("tipo", "status", "criada_em")
    search_fields = ("descricao", "usuario__username", "usuario__email")
    actions = None

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_delete_permission(
        self, request: HttpRequest, obj: Ocorrencia | None = None
    ) -> bool:
        return False

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            status_anterior = (
                Ocorrencia.objects.select_for_update().get(pk=obj.pk).status
            )

            super().save_model(request, obj, form, change)

            notificar_alteracao_status(obj, status_anterior)
