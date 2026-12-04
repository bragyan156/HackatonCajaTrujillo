"""Genera un fixture HTML de Folium para el frontend, sin servidor Python.

Las coordenadas ubican ciudades de referencia, no oficinas verificadas.
Regenerar solo si cambia src/lib/mock/ubicaciones-agencias.json.
"""
import json
from pathlib import Path

import folium
from branca.element import Element, MacroElement, Template

RAIZ = Path(__file__).resolve().parents[1]
UBICACIONES = json.loads((RAIZ / "src/lib/mock/ubicaciones-agencias.json").read_text(encoding="utf-8"))

mapa = folium.Map(
    location=[-7.6, -79.2],
    zoom_start=8,
    tiles="OpenStreetMap",
    control_scale=False,
    prefer_canvas=True,
    scroll_wheel_zoom="center",
)
mapa.fit_bounds([[-8.65, -80.1], [-6.5, -78.4]], padding=[36, 36])
mapa.get_root().header.add_child(Element("""
<style>
html, body { background: #161616; }
.leaflet-container { font-family: Inter, system-ui, sans-serif; background:#161616; }
.leaflet-tile-pane { filter: grayscale(1) invert(1) contrast(.9) brightness(.8); }
.leaflet-tooltip { background:#161616; color:#f2f2f2; border:1px solid #3a3a3a; border-radius:8px; padding:8px 12px; box-shadow:none; }
.leaflet-tooltip-top:before { border-top-color:#3a3a3a; }
.cauce-marker { display:flex; align-items:center; justify-content:center; width:32px; height:32px; border-radius:50%; border:2px solid #f2f2f2; color:white; transition: transform .15s ease; }
.cauce-marker:hover, .cauce-marker:focus-visible { transform: scale(1.14); }
.cauce-marker svg { width:17px; height:17px; }
.modo-calor .leaflet-tile-pane { filter: grayscale(.35) saturate(.85) contrast(.92) brightness(1.06); }
.modo-calor .leaflet-container { background:#d5e4e6; }
.modo-calor .cauce-marker { background:#1c1c1c !important; }
.modo-calor .leaflet-tooltip { background:#fff; color:#242424; border-color:#b9b9b9; }
.modo-calor .leaflet-tooltip-top:before { border-top-color:#b9b9b9; }
.leaflet-control-attribution { font-size:10px; }
.cauce-centrar a { display:flex; align-items:center; justify-content:center; color:#242424; }
.cauce-centrar svg { width:16px; height:16px; }
</style>
"""))

marcadores = []
for ubicacion in UBICACIONES:
    icono = folium.DivIcon(
        class_name="cauce-agencia",
        icon_size=(32, 32),
        icon_anchor=(16, 16),
        html=f"""<span class="cauce-marker" style="background:{ubicacion['color']}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">
        <path d="M3 21h18M6 21V7l6-4 6 4v14M9 10h1m4 0h1M9 14h1m4 0h1M10 21v-4h4v4"/></svg></span>""",
    )
    marcador = folium.Marker(
        [ubicacion["lat"], ubicacion["lon"]],
        tooltip=folium.Tooltip(ubicacion["nombre"]),
        icon=icono,
        title=f"Ver agencia {ubicacion['nombre']}",
    ).add_to(mapa)
    marcadores.append((ubicacion["id"], marcador.get_name()))

puente = MacroElement()
puente._template = Template("""
{% macro script(this, kwargs) %}
const agencias = {
""" + ",\n".join(json.dumps(id_) + ": " + nombre for id_, nombre in marcadores) + """
};
let capaCalor = null;
let capaZonas = null;

const RAMPA = [
  [0.00, [255, 248, 224]],
  [0.20, [255, 226, 140]],
  [0.35, [245, 196, 0]],
  [0.55, [255, 138, 31]],
  [0.75, [229, 56, 42]],
  [1.00, [150, 16, 8]]
];

function colorDe(valor) {
  const v = Math.max(0, Math.min(1, valor));
  for (let i = 1; i < RAMPA.length; i++) {
    if (v <= RAMPA[i][0]) {
      const [corteA, colorA] = RAMPA[i - 1];
      const [corteB, colorB] = RAMPA[i];
      const t = (v - corteA) / (corteB - corteA);
      return [
        Math.round(colorA[0] + (colorB[0] - colorA[0]) * t),
        Math.round(colorA[1] + (colorB[1] - colorA[1]) * t),
        Math.round(colorA[2] + (colorB[2] - colorA[2]) * t)
      ];
    }
  }
  return RAMPA[RAMPA.length - 1][1];
}

function rutaZonas(ctx, limites, coords, origen) {
  ctx.beginPath();
  limites.features.forEach((zona) => {
    const poligonos = zona.geometry.type === 'Polygon' ? [zona.geometry.coordinates] : zona.geometry.coordinates;
    poligonos.forEach((poligono) => {
      poligono.forEach((anillo) => {
        anillo.forEach(([lon, lat], i) => {
          const punto = mapa.project([lat, lon], coords.z).subtract(origen);
          if (i === 0) ctx.moveTo(punto.x, punto.y);
          else ctx.lineTo(punto.x, punto.y);
        });
        ctx.closePath();
      });
    });
  });
}

const CalorTerritorial = L.GridLayer.extend({
  initialize: function (limites, valores, opciones) {
    this._limites = limites;
    this._valores = valores;
    L.GridLayer.prototype.initialize.call(this, opciones);
  },
  createTile: function (coords) {
    const tam = this.getTileSize();
    const tile = L.DomUtil.create('canvas', 'cauce-calor-tile');
    tile.width = tam.x;
    tile.height = tam.y;
    const ctx = tile.getContext('2d');
    const origen = coords.scaleBy(tam);
    const sedes = Object.entries(agencias).map(([id, marcador]) => {
      const punto = mapa.project(marcador.getLatLng(), coords.z).subtract(origen);
      return {x: punto.x, y: punto.y, peso: this._valores[id] ?? 0};
    });
    const sigma = 55 * Math.pow(2, coords.z - 8);
    const fuera = document.createElement('canvas');
    fuera.width = tam.x;
    fuera.height = tam.y;
    const octx = fuera.getContext('2d');
    const imagen = octx.createImageData(tam.x, tam.y);
    for (let y = 0; y < tam.y; y += 2) {
      for (let x = 0; x < tam.x; x += 2) {
        let valor = 0.05;
        for (const sede of sedes) {
          const dx = x - sede.x;
          const dy = y - sede.y;
          const influencia = sede.peso * Math.exp(-(dx * dx + dy * dy) / (2 * sigma * sigma));
          if (influencia > valor) valor = influencia;
        }
        const [r, g, b] = colorDe(valor);
        for (let dy = 0; dy < 2; dy++) {
          for (let dx = 0; dx < 2; dx++) {
            const i = ((y + dy) * tam.x + (x + dx)) * 4;
            imagen.data[i] = r;
            imagen.data[i + 1] = g;
            imagen.data[i + 2] = b;
            imagen.data[i + 3] = 210;
          }
        }
      }
    }
    octx.putImageData(imagen, 0, 0);
    ctx.save();
    rutaZonas(ctx, this._limites, coords, origen);
    ctx.clip();
    ctx.drawImage(fuera, 0, 0);
    ctx.restore();
    ctx.save();
    rutaZonas(ctx, this._limites, coords, origen);
    ctx.strokeStyle = 'rgba(70, 70, 70, 0.55)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
    return tile;
  }
});

Object.entries(agencias).forEach(([id, marker]) => {
  const anunciar = () => window.parent.postMessage({type:'cauce:agencia', id}, window.location.origin);
  marker.on('click', anunciar);
  marker.on('mouseover', anunciar);
  const icono = marker.getElement();
  if (icono) icono.addEventListener('focus', anunciar);
});
window.addEventListener('message', (e) => {
  if (e.origin !== window.location.origin || e.source !== window.parent) return;
  if (e.data?.type === 'cauce:calor') {
    const valores = e.data.valores ?? {};
    document.body.classList.add('modo-calor');
    mapa.getPane('cauce-calor').dataset.agencias = String(Object.keys(valores).length);
    fetch('/mock/limites-zona-norte.geojson').then((respuesta) => {
      if (!respuesta.ok) throw new Error('Límites no disponibles');
      return respuesta.json();
    }).then((limites) => {
      if (capaCalor) mapa.removeLayer(capaCalor);
      if (capaZonas) mapa.removeLayer(capaZonas);
      capaCalor = new CalorTerritorial(limites, valores, {
        pane: 'cauce-calor',
        tileSize: 256,
        updateWhenZooming: false
      }).addTo(mapa);
      capaZonas = L.geoJSON(limites, {
        pane: 'cauce-zonas',
        interactive: false,
        style: {color:'#4a4a4a', weight:1, opacity:0.55, fill:false}
      }).addTo(mapa);
      mapa.getPane('cauce-zonas').dataset.zonas = String(limites.features.length);
    }).catch(() => { /* Los marcadores siguen disponibles sin los límites. */ });
    return;
  }
  if (e.data?.type !== 'cauce:seleccionar') return;
  const marker = agencias[e.data.id];
  if (marker) {
    mapa.flyTo(marker.getLatLng(), 11, {duration:0.6});
    marker.openTooltip();
  }
});
const VISTA_ZONA = [[-8.65, -80.1], [-6.5, -78.4]];
const VistaZona = L.Control.extend({
  options: {position: 'topleft'},
  onAdd: function () {
    const contenedor = L.DomUtil.create('div', 'leaflet-bar cauce-centrar');
    const enlace = L.DomUtil.create('a', '', contenedor);
    enlace.href = '#';
    enlace.title = 'Centrar la zona';
    enlace.setAttribute('aria-label', 'Centrar el mapa en la zona');
    enlace.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="3.5"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg>';
    L.DomEvent.disableClickPropagation(contenedor);
    L.DomEvent.on(enlace, 'click', function (e) {
      L.DomEvent.preventDefault(e);
      mapa.fitBounds(VISTA_ZONA, {padding: [36, 36]});
    });
    return contenedor;
  }
});
mapa.addControl(new VistaZona());
L.control.scale({position: 'bottomright'}).addTo(mapa);
window.cauceMapa = mapa;
mapa.createPane('cauce-calor');
mapa.getPane('cauce-calor').style.zIndex = 400;
mapa.getPane('cauce-calor').style.pointerEvents = 'none';
mapa.createPane('cauce-zonas');
mapa.getPane('cauce-zonas').style.zIndex = 410;
mapa.getPane('cauce-zonas').style.pointerEvents = 'none';
window.parent.postMessage({type:'cauce:mapa-listo'}, window.location.origin);
{% endmacro %}
""".replace("mapa.", mapa.get_name() + ".").replace("= mapa;", "= " + mapa.get_name() + ";"))
mapa.add_child(puente)
salida = RAIZ / "public/mock/agencias.html"
salida.parent.mkdir(parents=True, exist_ok=True)
mapa.save(str(salida))
print(f"Mapa de demostración generado: {salida}")
