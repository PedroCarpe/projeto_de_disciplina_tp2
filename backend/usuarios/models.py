from django.conf import settings
from django.db import models
from django.utils import timezone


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

        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "ocorrencia"],
                name="unique_favorito_usuario_ocorrencia",
            )
        ]

    def __str__(self) -> str:
        return f"{self.usuario} acompanha a ocorrência #{self.ocorrencia_id}"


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


class Notificacao(models.Model):
    class Tipo(models.TextChoices):
        STATUS = "status", "Alteração de status"
        NOVA_OCORRENCIA = "nova_ocorrencia", "Nova ocorrência"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notificacoes",
    )

    ocorrencia = models.ForeignKey(
        "ocorrencias.Ocorrencia",
        on_delete=models.CASCADE,
        related_name="notificacoes",
    )

    tipo = models.CharField(
        max_length=30,
        choices=Tipo.choices,
    )

    mensagem = models.TextField()

    lida = models.BooleanField(
        default=False,
    )

    criada_em = models.DateTimeField(
        auto_now_add=True,
    )

    lida_em = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-criada_em", "-pk"]

        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "ocorrencia"],
                condition=models.Q(tipo="nova_ocorrencia"),
                name="unique_notificacao_nova_ocorrencia",
            )
        ]

    def __str__(self):
        return f"{self.usuario.username} - {self.get_tipo_display()}"

    def marcar_como_lida(self):
        Notificacao.objects.filter(
            pk=self.pk,
            lida=False,
        ).update(
            lida=True,
            lida_em=timezone.now(),
        )

        self.refresh_from_db(
            fields=["lida", "lida_em"],
        )
