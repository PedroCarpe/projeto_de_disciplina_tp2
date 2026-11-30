from django.conf import settings
from django.contrib.gis.db import models


class Ocorrencia(models.Model):
    class Tipo(models.TextChoices):
        BURACO = "buraco", "Buraco na via"
        CALCADA = "calcada", "Calçada danificada"
        ILUMINACAO = "iluminacao", "Iluminação pública"
        LIXO = "lixo", "Lixo ou entulho"
        SINALIZACAO = "sinalizacao", "Sinalização ou semáforo"
        ARVORE = "arvore", "Árvore (poda ou queda)"
        ESGOTO = "esgoto", "Esgoto ou vazamento"
        ALAGAMENTO = "alagamento", "Alagamento"
        VANDALISMO = "vandalismo", "Pichação ou vandalismo"
        FURTO = "furto", "Roubo ou furto"
        OUTROS = "outros", "Outros"

    class Status(models.TextChoices):
        ABERTO = "aberto", "Aberto"
        EM_ANDAMENTO = "em_andamento", "Em andamento"
        RESOLVIDO = "resolvido", "Resolvido"

    tipo = models.CharField(max_length=30, choices=Tipo.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ABERTO,
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ocorrencias",
    )
    regiao = models.ForeignKey(
        "regioes.Regiao",
        on_delete=models.PROTECT,
        related_name="ocorrencias",
        null=True,
        blank=True,
    )
    descricao = models.TextField(blank=True)
    localizacao = models.PointField(srid=4326, null=True, blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criada_em"]
        verbose_name = "ocorrência"
        verbose_name_plural = "ocorrências"

    def __str__(self) -> str:
        return f'{self.get_tipo_display()} — {self.criada_em:%Y-%m-%d %H:%M}'


class HistoricoStatusOcorrencia(models.Model):
    ocorrencia = models.ForeignKey(
        Ocorrencia,
        on_delete=models.CASCADE,
        related_name="mudancas_status",
    )
    status_anterior = models.CharField(
        max_length=20,
        choices=Ocorrencia.Status.choices,
    )
    status_novo = models.CharField(
        max_length=20,
        choices=Ocorrencia.Status.choices,
    )
    alterado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mudancas_status_ocorrencias",
    )
    alterado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["alterado_em", "pk"]
        verbose_name = "mudança de status de ocorrência"
        verbose_name_plural = "históricos de status de ocorrências"

    def __str__(self) -> str:
        return (
            f"{self.ocorrencia_id}: {self.get_status_anterior_display()} "
            f"→ {self.get_status_novo_display()}"
        )
