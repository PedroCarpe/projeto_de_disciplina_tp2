from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin

from .forms import RegiaoAdminForm, RegiaoGeometryWidget
from .models import Regiao


@admin.register(Regiao)
class RegiaoAdmin(GISModelAdmin):
    form = RegiaoAdminForm
    gis_widget = RegiaoGeometryWidget
    list_display = ('codigo', 'nome', 'atualizada_em')
    search_fields = ('codigo', 'nome')

    class Media:
        css = {
            'all': (
                'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
                'https://unpkg.com/@geoman-io/leaflet-geoman-free@2.18.0/dist/leaflet-geoman.css',
                'css/regioes_admin.css',
            )
        }
        js = (
            'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
            'https://unpkg.com/@geoman-io/leaflet-geoman-free@2.18.0/dist/leaflet-geoman.min.js',
            'js/regioes_admin_map.js',
        )
