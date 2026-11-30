import json

from django import forms
from django.conf import settings
from django.contrib.gis import forms as gis_forms
from django.contrib.gis.forms.widgets import BaseGeometryWidget
from django.contrib.gis.geos import GEOSGeometry, GEOSException, MultiPolygon
from django.core.exceptions import ValidationError

from .models import Regiao


class RegiaoGeometryWidget(BaseGeometryWidget):
    template_name = 'regioes/admin/leaflet_geometry_widget.html'
    map_srid = 4326

    def __init__(self, attrs=None):
        padrao = getattr(settings, 'MAPA_PADRAO', {})
        atributos = {
            'default_lat': padrao.get('lat', -15.7939),
            'default_lon': padrao.get('lng', -47.8828),
            'default_zoom': padrao.get('zoom', 11),
        }
        atributos.update(attrs or {})
        super().__init__(atributos)

    def serialize(self, value):
        return value.json if value else ''

    def deserialize(self, value):
        geometria = super().deserialize(value)
        if geometria and geometria.srid is None:
            geometria.srid = self.map_srid
        return geometria


class RegiaoAdminForm(forms.ModelForm):
    limite = gis_forms.MultiPolygonField(
        required=False,
        widget=RegiaoGeometryWidget(),
        label='Limite',
        help_text='Desenhe ou ajuste o polígono no mapa, ou envie um GeoJSON abaixo.',
    )
    geojson = forms.FileField(
        label='Arquivo GeoJSON',
        required=False,
        help_text=(
            'Envie um GeoJSON com uma única Feature Polygon ou MultiPolygon. '
            'Ao salvar, sua geometria atualizará o campo Limite.'
        ),
    )

    class Meta:
        model = Regiao
        fields = ('codigo', 'nome', 'limite', 'fonte')

    def clean(self):
        dados = super().clean()
        geometria_geojson = getattr(self, '_geojson_geometry', None)
        if geometria_geojson is not None:
            dados['limite'] = geometria_geojson
        elif dados.get('limite') is None:
            self.add_error('limite', 'Desenhe o limite no mapa ou envie um arquivo GeoJSON válido.')
        return dados

    def clean_geojson(self):
        arquivo = self.cleaned_data.get('geojson')
        if not arquivo:
            return None
        if arquivo.size > 10 * 1024 * 1024:
            raise ValidationError('O arquivo deve ter no máximo 10 MB.')

        try:
            dados = json.loads(arquivo.read().decode('utf-8'))
            if dados.get('type') == 'FeatureCollection':
                features = dados.get('features', [])
                if len(features) != 1:
                    raise ValueError('O GeoJSON deve conter exatamente uma Feature.')
                geometria_json = features[0]['geometry']
            elif dados.get('type') == 'Feature':
                geometria_json = dados['geometry']
            else:
                geometria_json = dados
            geometria = GEOSGeometry(json.dumps(geometria_json), srid=4326)
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError, GEOSException) as erro:
            raise ValidationError('Não foi possível ler uma geometria GeoJSON válida.') from erro

        if geometria.geom_type == 'Polygon':
            geometria = MultiPolygon(geometria, srid=4326)
        elif geometria.geom_type != 'MultiPolygon':
            raise ValidationError('A geometria deve ser Polygon ou MultiPolygon.')
        if not geometria.valid:
            raise ValidationError('O polígono do arquivo GeoJSON é inválido.')

        self._geojson_geometry = geometria
        return arquivo

    def save(self, commit=True):
        if getattr(self, '_geojson_geometry', None) is not None:
            self.instance.limite = self._geojson_geometry
        return super().save(commit=commit)
