from django.urls import path

from . import views

app_name = "administracao"

urlpatterns = [
    path("", views.painel_view, name="painel"),
    path(
        "ocorrencias/<int:ocorrencia_id>/status/",
        views.atualizar_status_ocorrencia_view,
        name="atualizar_status_ocorrencia",
    ),
]
