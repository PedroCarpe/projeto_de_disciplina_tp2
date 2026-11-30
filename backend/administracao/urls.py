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
    path(
        "usuarios/<int:usuario_id>/banir/",
        views.banir_usuario_view,
        name="banir_usuario",
    ),
    path(
        "usuarios/<int:usuario_id>/desbanir/",
        views.desbanir_usuario_view,
        name="desbanir_usuario",
    ),
]
