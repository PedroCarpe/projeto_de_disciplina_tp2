from django.contrib import admin
from django.http import HttpRequest

from .models import Ocorrencia
from .services import atualizar_status_ocorrencia


@admin.register(Ocorrencia)
class OcorrenciaAdmin(admin.ModelAdmin):
    change_form_template = 'admin/ocorrencias/ocorrencia/change_form.html'
    fields = (
        'status',
        'tipo',
        'usuario',
        'regiao',
        'descricao',
        'localizacao',
        'criada_em',
    )
    readonly_fields = (
        'tipo',
        'usuario',
        'regiao',
        'descricao',
        'localizacao',
        'criada_em',
    )
    list_display = ('tipo', 'status', 'usuario', 'criada_em')
    list_select_related = ('usuario',)
    list_filter = ('tipo', 'status', 'criada_em')
    search_fields = ('descricao', 'usuario__username', 'usuario__email')
    actions = None

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def save_model(self, request, obj, form, change) -> None:
        if change:
            ocorrencia_atual = Ocorrencia.objects.get(pk=obj.pk)
            atualizar_status_ocorrencia(
                ocorrencia_atual,
                obj.status,
                request.user,
            )
            return

        super().save_model(request, obj, form, change)

    def has_delete_permission(
        self, request: HttpRequest, obj: Ocorrencia | None = None
    ) -> bool:
        return False
