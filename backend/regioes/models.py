from django.contrib.gis.db import models


class Regiao(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    nome = models.CharField(max_length=100, unique=True)
    limite = models.MultiPolygonField(srid=4326)
    fonte = models.URLField(blank=True)
    atualizada_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "região administrativa"
        verbose_name_plural = "regiões administrativas"

    def __str__(self) -> str:
        return self.nome

    @classmethod
    def regiao_inicial(cls):
        """Retorna a região configurada como cobertura inicial do sistema."""
        from django.conf import settings

        codigo = getattr(settings, "REGIAO_INICIAL_CODIGO", "")
        return cls.objects.filter(codigo=codigo).first()
