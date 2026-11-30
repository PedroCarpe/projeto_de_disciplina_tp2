from django.conf import settings
from django.db import models


class BanimentoUsuario(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="banimento",
    )
    motivo = models.TextField()
    aplicado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="banimentos_aplicados",
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "banimento de usuário"
        verbose_name_plural = "banimentos de usuários"

    def __str__(self) -> str:
        return f"Banimento de {self.usuario}"
