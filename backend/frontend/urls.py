from django.contrib.auth.views import LogoutView
from django.urls import include, path

from usuarios import views as usuarios_views

from . import views

urlpatterns = [
    path("", views.home_view, name="inicio"),
    path("notificacoes/", usuarios_views.notificacoes_view, name="notificacoes"),
    path(
        "notificacoes/preferencias/",
        usuarios_views.preferencias_view,
        name="preferencias_notificacao",
    ),
    path("favoritos/", usuarios_views.favoritos_view, name="favoritos"),
    path(
        "favoritos/<int:favorito_id>/",
        usuarios_views.favorito_remover_view,
        name="favorito_remover",
    ),
    path(
        "favoritos/<int:ocorrencia_id>/status/",
        usuarios_views.favorito_status_view,
        name="favorito_status",
    ),
    path("perfil/", usuarios_views.perfil_view, name="perfil"),
    path("mapa/", views.mapa_view, name="mapa"),
    path("sair/", LogoutView.as_view(next_page="inicio"), name="logout"),
    path("login/", views.login_view, name="login"),
    path("cadastro/", views.cadastro_view, name="cadastro"),
    path("estatisticas/", views.estatisticas_view, name="estatisticas"),
    path("", include("ocorrencias.urls")),
    path(
        "notificacoes/alertas/",
        usuarios_views.alertas_view,
        name="notificacoes_alertas",
    ),
    path(
        "notificacoes/alertas/<int:notificacao_id>/ler/",
        usuarios_views.marcar_notificacao_lida_view,
        name="notificacao_ler",
    ),
    path(
        "notificacoes/alertas/ler-todas/",
        usuarios_views.marcar_todas_lidas_view,
        name="notificacoes_ler_todas",
    ),
    path(
        "notificacoes/alertas/contagem/",
        usuarios_views.contagem_notificacoes_view,
        name="notificacoes_contagem",
    ),
]
