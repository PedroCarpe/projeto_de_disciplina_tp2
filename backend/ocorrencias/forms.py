from decimal import Decimal

from django import forms
from django.contrib.auth.models import AbstractBaseUser
from django.contrib.gis.geos import Point

from regioes.models import Regiao

from .models import Ocorrencia


class OcorrenciaForm(forms.Form):
    tipo = forms.ChoiceField(choices=Ocorrencia.Tipo.choices)
    descricao = forms.CharField(required=False, widget=forms.Textarea)
    latitude = forms.DecimalField(
        max_digits=12,
        decimal_places=6,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
    )
    longitude = forms.DecimalField(
        max_digits=12,
        decimal_places=6,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
    )

    def clean(self):
        dados = super().clean()
        latitude = dados.get("latitude")
        longitude = dados.get("longitude")
        if latitude is None or longitude is None:
            return dados

        ponto = Point(float(longitude), float(latitude), srid=4326)
        regiao = Regiao.objects.filter(limite__covers=ponto).first()
        if regiao is None:
            self.add_error(
                None, "A localização informada está fora das regiões atendidas."
            )
        else:
            dados["regiao"] = regiao
        return dados

    def save(self, usuario: AbstractBaseUser) -> Ocorrencia:
        """Cria a ocorrência com as coordenadas informadas no formulário válido."""
        if not self.is_valid():
            raise ValueError("O formulário precisa ser válido para salvar.")

        dados = self.cleaned_data
        localizacao = Point(
            float(dados["longitude"]),
            float(dados["latitude"]),
            srid=4326,
        )
        return Ocorrencia.objects.create(
            usuario=usuario,
            tipo=dados["tipo"],
            descricao=dados["descricao"],
            localizacao=localizacao,
            regiao=dados["regiao"],
        )
