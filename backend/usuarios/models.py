
from django.conf import settings
from django.db import models


class FavoritoOcorrencia(models.Model):
    """Representa uma ocorrência acompanhada por um usuário."""

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favoritos_ocorrencias",
    )

    ocorrencia = models.ForeignKey(
        "ocorrencias.Ocorrencia",
        on_delete=models.CASCADE,
        related_name="favoritado_por",
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "favorito de ocorrência"
        verbose_name_plural = "favoritos de ocorrências"
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "ocorrencia"],
                name="unique_favorito_usuario_ocorrencia",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.usuario} acompanha "
            f"a ocorrência #{self.ocorrencia_id}"
        )

class TipoPreferencia(models.Model):
    codigo = models.CharField(
        max_length=30,
        unique=True,
    )

    nome = models.CharField(
        max_length=100,
    )

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

class PreferenciaNotificacao(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="preferencia_notificacao",
    )

    tipos = models.ManyToManyField(
        TipoPreferencia,
        blank=True,
        related_name="preferencias",
    )

    regioes = models.ManyToManyField(
        "regioes.Regiao",
        blank=True,
        related_name="preferencias_notificacao",
    )

    todas_regioes = models.BooleanField(
        default=False,
    )

    notificar_status = models.BooleanField(
        default=True,
    )

    notificar_tipos = models.BooleanField(
        default=True,
    )

    notificar_regioes = models.BooleanField(
        default=True,
    )

    def __str__(self):
        return f"Preferências de {self.usuario.username}"