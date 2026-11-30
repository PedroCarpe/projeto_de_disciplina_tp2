(function () {
  "use strict";

  function iniciarMapa(elemento) {
    const campo = document.getElementById(elemento.dataset.geometryField);
    if (!campo || typeof window.L === "undefined" || !window.L.PM) return;

    const mapa = window.L.map(elemento, {
      center: [Number(elemento.dataset.defaultLat), Number(elemento.dataset.defaultLon)],
      zoom: Number(elemento.dataset.defaultZoom) || 10,
      scrollWheelZoom: true,
    });

    window.L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
      {
        maxZoom: 19,
        attribution:
          "Sources: Esri, DeLorme, HERE, USGS, Intermap, increment P Corp., NRCAN, Esri Japan, METI, Esri China (Hong Kong), TomTom",
      }
    ).addTo(mapa);
    const limites = window.L.featureGroup().addTo(mapa);

    function adicionarGeometria(geojson) {
      limites.clearLayers();
      window.L.geoJSON(geojson, {
        style: {
          color: "#176b4d",
          weight: 3,
          opacity: 0.95,
          fillColor: "#59a77d",
          fillOpacity: 0.2,
        },
      }).eachLayer(function (camada) {
        limites.addLayer(camada);
      });
    }

    function salvarGeometria() {
      const poligonos = [];
      limites.eachLayer(function (camada) {
        const geometria = camada.toGeoJSON(6).geometry;
        if (geometria.type === "Polygon") {
          poligonos.push(geometria.coordinates);
        } else if (geometria.type === "MultiPolygon") {
          poligonos.push.apply(poligonos, geometria.coordinates);
        }
      });

      campo.value = poligonos.length
        ? JSON.stringify({ type: "MultiPolygon", coordinates: poligonos })
        : "";
      campo.dispatchEvent(new Event("change", { bubbles: true }));
    }

    limites.on("layeradd", function (evento) {
      evento.layer.on("pm:edit", salvarGeometria);
    });
    limites.on("layerremove", salvarGeometria);
    mapa.on("pm:create", function (evento) {
      limites.addLayer(evento.layer);
      salvarGeometria();
    });
    mapa.pm.addControls({
      position: "topright",
      drawMarker: false,
      drawCircle: false,
      drawCircleMarker: false,
      drawPolyline: false,
      drawRectangle: false,
      drawText: false,
      drawPolygon: true,
      editMode: true,
      dragMode: false,
      cutPolygon: false,
      removalMode: true,
      rotateMode: false,
    });

    if (campo.value.trim()) {
      try {
        adicionarGeometria(JSON.parse(campo.value));
        const bounds = limites.getBounds();
        if (bounds.isValid()) mapa.fitBounds(bounds, { padding: [24, 24] });
      } catch (erro) {
        console.error("Não foi possível carregar o limite da região.", erro);
      }
    }

    window.setTimeout(function () {
      mapa.invalidateSize();
    }, 0);
  }

  function iniciar() {
    document.querySelectorAll(".regioes-leaflet-map").forEach(iniciarMapa);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
