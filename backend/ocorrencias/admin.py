from django.contrib import admin
from django.http import HttpRequest

from .models import Ocorrencia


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

    def has_delete_permission(
        self, request: HttpRequest, obj: Ocorrencia | None = None
    ) -> bool:
        return False
