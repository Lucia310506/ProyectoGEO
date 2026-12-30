# -*- coding: utf-8 -*-
"""
Created on Tue Dec 22 10:24:12 2026

@author: Lucia Diaz y Julia Valen
"""
# =====================================================
# 0. IMPORTACIÓN DE LIBRERÍAS
# =====================================================
import streamlit as st
import pandas as pd
import folium
from folium import plugins
import ee

from streamlit_folium import st_folium
from branca.colormap import LinearColormap

# =====================================================
# 1. CONFIGURACIÓN PÁGINA DE STREAMLIT
# =====================================================
st.set_page_config(
    page_title="Analisis de indices espectrales",
    page_icon="Logo_GTI.ico",
    layout="wide"
)

st.markdown("""
<style>
.block-container{padding-top:1.4rem}

[data-testid="stMetric"]{
    background:#f3f7fb;
    border:1px solid #e3eaf2;
    padding:12px;
    border-radius:12px;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)

st.title("Analizador de indices espectrales")
st.caption("Cálculo y comparación de índices espectrales a partir de imágenes Sentinel-2 y Landsat mediante Google Earth Engine.")
# =====================================================
# 2. OBTECCION Y CARGA DE DATOS EN TIEMPO REAL
# =====================================================

#ee.Authenticate()
ee.Initialize(project="proyecto-geo-518509") #Introducir el nombre del proyecto creado en GEE
    

#==============================
# Variables diccionarios para desplegables
#==============================

BANDAS_SATELITE = {

    "Sentinel-2": {
        "RED": "B4",
        "BLUE": "B2",
        "NIR": "B8",
        "SWIR1": "B11",
        "SWIR2": "B12"
    },

    "Landsat 8": {
        "RED": "SR_B4",
        "BLUE": "SR_B2",
        "NIR": "SR_B5",
        "SWIR1": "SR_B6",
        "SWIR2": "SR_B7"
    },

    "Landsat 9": {
        "RED": "SR_B4",
        "BLUE": "SR_B2",
        "NIR": "SR_B5",
        "SWIR1": "SR_B6",
        "SWIR2": "SR_B7"
    }
}
INDICES_TIERRA = {
    "EVI": "tierra",
    "NBR": "tierra", 
    "SAVI": "tierra",

}
INDICES_AGUA = {
    "NDCI": "agua", 
    "PI": "agua", 
    "FDI": "agua",
}

MASAS_DE_AGUA = {
    "Lake Chapala, Jalisco, Mexico": (20.251540622089635, -103.05971900922856),
    "Lake Rukwa, Tanzania": (-7.945833085707807, 32.23314999064862),
    "Presa de Tous, España": (39.14612080153348, -0.6600429659089577),
    "Lake Biwa, Shiga, Japan": (35.29159198746198, 136.11964365547271),
    "Lago Trasimeno, Province of Perugia, Italy": (43.1418579025055, 12.105739259779478),
    "Bizerte Lake, Tunisia": (37.19005660731773, 9.859299118831085),
    "Lake Argyle, WA 6743, Australia": (-16.31275238360247, 128.79754594935943),
    "Uvs Lake, Uvs, Mongolia": (50.32469750308568, 92.74956533595581),
    "Laguna de Mar Chiquita, Argentina": (-30.532695899193282, -62.60027386355012),
}
# =====================================================
# 4. DISEÑO SIDEBAR CON FILTROS
# =====================================================
st.sidebar.image("logo_GTI.png")
st.sidebar.divider()
st.sidebar.header("Configuración")

fecha_inicio = st.sidebar.date_input(
    "Fecha inicial",
    value=pd.to_datetime("2023-06-01").date(),
    min_value=pd.to_datetime("2013-01-01").date(),
    max_value=pd.to_datetime("today").date(),
)

fecha_fin = st.sidebar.date_input(
    "Fecha final",
    value=pd.to_datetime("2023-08-31").date(),
    min_value=pd.to_datetime("2013-01-01").date(),
    max_value=pd.to_datetime("today").date(),
)

# Earth Engine necesita fechas como texto "YYYY-MM-DD"
f_ini = fecha_inicio.strftime("%Y-%m-%d")
f_fin = fecha_fin.strftime("%Y-%m-%d")

satellite = st.sidebar.selectbox(
    "Seleccionar satélite",
    options=list(BANDAS_SATELITE.keys())
)

st.sidebar.subheader("Zona de estudio")
zona = st.sidebar.selectbox(
    "Selecciona una zona",
    options=["Escribir coordenadas"] + list(MASAS_DE_AGUA.keys())
)

# Si se elige un lago, sus coordenadas se rellenan solas y no se pueden modificar
es_lago = zona in MASAS_DE_AGUA
lat_inicial, lon_inicial = MASAS_DE_AGUA.get(zona, (39.0, -0.3))

# La key cambia con la zona para que las casillas se actualicen al cambiar de lago
latitud = st.sidebar.number_input(
    "Latitud del centro", min_value=-90.0, max_value=90.0,
    value=lat_inicial, step=0.001, format="%.6f",
    disabled=es_lago, key=f"lat_{zona}"
)
longitud = st.sidebar.number_input(
    "Longitud del centro", min_value=-180.0, max_value=180.0,
    value=lon_inicial, step=0.001, format="%.6f",
    disabled=es_lago, key=f"lon_{zona}"
)

st.sidebar.subheader("Índices espectrales")

indices_tierra = st.sidebar.multiselect(
    "Índices de tierra",
    options=list(INDICES_TIERRA.keys())
)

indices_agua = st.sidebar.multiselect(
    "Índices de agua",
    options=list(INDICES_AGUA.keys())
)

st.sidebar.divider()
st.sidebar.image("Logo_Campus.png")
# =====================================================
# 4. FUNCIONES
# =====================================================

# Funciones de calculo NBR
def NBR(image):
    NBR = image.expression('float(NIR-SWIR2)/(NIR+SWIR2)',{
        'NIR' : image.select("B8").multiply(0.0001),     
        'SWIR2' : image.select("B12").multiply(0.0001),
    })
    return NBR

# Función de cálculo SAVI 
def SAVI(image):
    SAVI = image.expression('float((1 + L) * (NIR - RED) / (NIR + RED + L))', {
        'NIR': image.select("B8").multiply(0.0001),   
        'RED': image.select("B4").multiply(0.0001),   
        'L': 0.5                                     
    })
    return SAVI

# Función de cálculo EVI
def EVI(image):
    EVI = image.expression('float(2.5*(NIR-RED)/(NIR+(6.0*RED)-(7.5*BLUE)+1.0))',{
        'NIR' : image.select("B8").multiply(0.0001),   # Infrarrojo cercano
        'RED' : image.select("B4").multiply(0.0001),   # Rojo
        'BLUE' : image.select("B2").multiply(0.0001),  # Azul
    })
    return EVI

# Función de EE predefinida para añadir capas con Folium (Práctica 10)
def add_ee_layer(self, ee_imagen, parametros, nombre):
    map_id = ee.Image(ee_imagen).getMapId(parametros)
    folium.raster_layers.TileLayer(
        tiles=map_id['tile_fetcher'].url_format,
        attr='Tecnologías de la Información Geográfica',
        name=nombre,
        overlay=True,   # Permite la superposición
        control=True    # Permite que aparezca la capa en el control de capas
    ).add_to(self)

folium.Map.addLayer = add_ee_layer

# Paleta de colores estándar de GEE
PALETA_GEE = ['FFFFFF', 'CE7E45', 'DF923D', 'F1B555', 'FCD163', '99B718', '74A901', '66A000', '529400',
              '3E8601', '207401', '056201', '004C00', '023B01', '012E01', '011D01', '011301']

# Parámetros de visualización del EVI
vis_EVI = {
    'min': 0.1,
    'max': 1.0,
    'palette': PALETA_GEE
}

# Zona de estudio: cuadrado de 10 x 10 km centrado en el punto
def crear_region(lat, lon):
    punto = ee.Geometry.Point([lon, lat])   # En GEE primero la longitud y después la latitud
    return punto.buffer(5000).bounds()      # 5 km hacia cada lado

# Quitar los píxeles con nubes y sombras usando la banda SCL de Sentinel-2
def quitar_nubes(image):
    scl = image.select('SCL')
    # 3: sombra de nube, 8: nube probabilidad media, 9: nube probabilidad alta, 10: cirros
    sin_nubes = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10))
    return image.updateMask(sin_nubes)

# Imágenes de Sentinel-2 de la zona y las fechas elegidas, con menos del 20% de nubes
def coleccion_sentinel(region):
    fecha_limite = ee.Date(f_fin).advance(1, 'day')   # filterDate no incluye el último día
    return (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
            .filterBounds(region)
            .filterDate(f_ini, fecha_limite)
            .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20)))

def mapa_indice():
    # De momento solo está hecho el EVI con Sentinel-2
    if "EVI" not in indices_tierra or satellite != "Sentinel-2":
        return

    if fecha_inicio > fecha_fin:
        st.error("La fecha inicial no puede ser posterior a la fecha final.")
        return

    region = crear_region(latitud, longitud)
    coleccion = coleccion_sentinel(region)

    if coleccion.size().getInfo() == 0:
        st.warning("No hay imágenes con menos del 20% de nubes para esa zona y esas fechas. Prueba con un periodo más largo.")
        return

    # Media del periodo sin nubes, cálculo del índice y recorte a la zona de estudio
    imagen = coleccion.map(quitar_nubes).mean()
    imagen_EVI = EVI(imagen).clip(region)

    st.subheader("Mapa del índice EVI")

    mapa = folium.Map(location=[latitud, longitud], zoom_start=14, tiles=None)

    # ESRI - Satélite
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri",
        name="ESRI Satélite",
        overlay=False,
        control=True
    ).add_to(mapa)

    # ESRI - Topográfico
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri",
        name="ESRI Topográfico",
        overlay=False,
        control=True
    ).add_to(mapa)

    mapa.addLayer(imagen_EVI, vis_EVI, "EVI")
    folium.LayerControl().add_to(mapa)

    # Escala de colores
    colores = LinearColormap(
        colors=["#" + color for color in PALETA_GEE],
        vmin=vis_EVI['min'],
        vmax=vis_EVI['max']
    )
    colores.caption = "EVI"
    colores.add_to(mapa)

    st_folium(
        mapa,
        width=None,
        height=550,
        use_container_width=True
    )

def mapa_comparacion():
    pass

# =====================================================
# 5. PESTAÑAS
# =====================================================
tab_indice, tab_comparacion = st.tabs([
    "🗺️ Visualización del índice",
    "⚖️ Comparación de índices",
])

with tab_indice:
   mapa_indice()

with tab_comparacion:
   mapa_comparacion()
   