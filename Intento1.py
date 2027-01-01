# -*- coding: utf-8 -*-
"""
Created on Tue Dec 22 10:24:12 2026

@author: Lucia Diaz y Julia Valen
Enlace informacion satelites: https://developers.google.com/earth-engine/datasets?hl=es-419
"""

# =====================================================
# 0. IMPORTACIÓN DE LIBRERÍAS
# =====================================================
import streamlit as st                      # Interfaz web (widgets, pestañas, barra lateral)
import pandas as pd                         # Manejo de fechas
import folium                               # Creación de mapas interactivos (Leaflet)
from folium import plugins                  # Plugins adicionales de Folium (no se usan en este archivo)
import ee                                   # API de Google Earth Engine

from streamlit_folium import st_folium      # Muestra un mapa de Folium dentro de Streamlit
from branca.colormap import LinearColormap  # Crea la leyenda (escala de colores) de los mapas

# =====================================================
# 1. CONFIGURACIÓN PÁGINA DE STREAMLIT
# =====================================================
# Define el título de la pestaña del navegador, el icono y el diseño ancho.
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

# Título y descripción 
st.title("Analizador de indices espectrales")
st.caption("Cálculo y comparación de índices espectrales a partir de imágenes Sentinel-2 y Landsat mediante Google Earth Engine.")

# =====================================================
# 2. OBTENCIÓN Y CARGA DE DATOS EN TIEMPO REAL
# =====================================================


# Inicializa la conexión con GEE indicando el proyecto de Google Cloud asociado.
ee.Initialize(project="proyecto-geo-518509") #Introducir el nombre del proyecto creado en GEE

#==============================
# Variables diccionarios para desplegables
#==============================

# Nombres de las bandas de cada satélite para las bandas que necesitan los índices.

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

# Índices de tierra disponibles en el desplegable.
INDICES_TIERRA = {
    "EVI": "tierra",
    "NBR": "tierra",
    "SAVI": "tierra",

}

# Índices de agua disponibles en el desplegable.
INDICES_AGUA = {
    "NDCI": "agua",
    "PI": "agua",
    "FDI": "agua",
}

# Masas de agua predefinidas: nombre -> (latitud, longitud) del centro.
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
# Barra lateral con todos los controles que elige el usuario.

st.sidebar.image("logo_GTI.png")
st.sidebar.divider()
st.sidebar.header("Configuración")

# Fecha inicial del periodo de búsqueda de imágenes
fecha_inicio = st.sidebar.date_input(
    "Fecha inicial",
    value=pd.to_datetime("2023-06-01").date(),
    min_value=pd.to_datetime("2013-01-01").date(),
    max_value=pd.to_datetime("today").date(),
)

# Fecha final del periodo de búsqueda de imágenes
fecha_fin = st.sidebar.date_input(
    "Fecha final",
    value=pd.to_datetime("2023-08-31").date(),
    min_value=pd.to_datetime("2013-01-01").date(),
    max_value=pd.to_datetime("today").date(),
)

# Earth Engine necesita fechas como texto "YYYY-MM-DD"
f_ini = fecha_inicio.strftime("%Y-%m-%d")
f_fin = fecha_fin.strftime("%Y-%m-%d")

# Satélite cuyas imágenes se van a usar (Sentinel-2, Landsat 8 o Landsat 9)
satellite = st.sidebar.selectbox(
    "Seleccionar satélite",
    options=list(BANDAS_SATELITE.keys())
)

# Zona de estudio: o se elige un lago predefinido, o se escriben las coordenadas
st.sidebar.subheader("Zona de estudio")
zona = st.sidebar.selectbox(
    "Selecciona una zona",
    options=["Escribir coordenadas"] + list(MASAS_DE_AGUA.keys())
)

# Si se elige un lago, sus coordenadas se rellenan solas y no se pueden modificar
es_lago = zona in MASAS_DE_AGUA
# Coordenadas por defecto: las del lago elegido o, si no hay lago, (39.0, -0.3) (zona de Valencia)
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

# Selección de índices espectrales
st.sidebar.subheader("Índices espectrales")

# Índice de tierra a calcular
indices_tierra = st.sidebar.selectbox(
    "Índices de tierra",
    options=list(INDICES_TIERRA.keys()),
    index=None,
    placeholder="Elige un índice..."
)

# Índice de agua a calcular (todavía sin uso en el mapa)
indices_agua = st.sidebar.selectbox(
    "Índices de agua",
    options=list(INDICES_AGUA.keys()),
    index=None,
    placeholder="Elige un índice..."
)

st.sidebar.divider()
st.sidebar.image("Logo_Campus.png")

# =====================================================
# 4. FUNCIONES
# =====================================================

# Convierte el valor digital de una banda en reflectancia (valor entre 0 y 1 aprox.).
# Sentinel-2 (nivel L2A): reflectancia = valor * 0.0001.
# Landsat 8/9 (nivel L2): reflectancia = valor * 0.0000275 - 0.2.
def reflectancia(image, banda, satellite):

    if satellite == "Sentinel-2":
        banda_escalada = image.select(banda).multiply(0.0001)

    else:
        banda_escalada = image.select(banda).multiply(0.0000275).add(-0.2)

    return banda_escalada


# Cálculo del NBR 
def NBR(image, satellite):

    bandas = BANDAS_SATELITE[satellite]

    NBR = image.expression('float(NIR-SWIR2)/(NIR+SWIR2)', {
        'NIR': reflectancia(image, bandas["NIR"], satellite),
        'SWIR2': reflectancia(image, bandas["SWIR2"], satellite),
    })

    return NBR

# Cálculo del SAVI 
def SAVI(image, satellite):

    bandas = BANDAS_SATELITE[satellite]

    SAVI = image.expression('float((1 + L) * (NIR - RED) / (NIR + RED + L))', {
        'NIR': reflectancia(image, bandas["NIR"], satellite),
        'RED': reflectancia(image, bandas["RED"], satellite),
        'L': 0.5
    })

    return SAVI

# Cálculo del EVI 
def EVI(image, satellite):

    bandas = BANDAS_SATELITE[satellite]

    EVI = image.expression('float(2.5*(NIR-RED)/(NIR+(6.0*RED)-(7.5*BLUE)+1.0))', {
        'NIR': reflectancia(image, bandas["NIR"], satellite),
        'RED': reflectancia(image, bandas["RED"], satellite),
        'BLUE': reflectancia(image, bandas["BLUE"], satellite),
    })

    return EVI

# Función predefinida de EE para añadir capas de Earth Engine a un mapa de Folium (Práctica 10).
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

# Paleta de colores estándar de GEE (de blanco a verde oscuro).
PALETA_GEE = ['FFFFFF', 'CE7E45', 'DF923D', 'F1B555', 'FCD163', '99B718', '74A901', '66A000', '529400',
              '3E8601', '207401', '056201', '004C00', '023B01', '012E01', '011D01', '011301']

# Parámetros de visualización de cada índice:

VIS_INDICES = {
    "EVI": {
        'min': 0.1,
        'max': 1.0,
        'palette': PALETA_GEE
    },

    "NBR": {
        'min': -1.0,
        'max': 1.0,
        'palette': PALETA_GEE
    },

    "SAVI": {
        'min': -1.0,
        'max': 1.0,
        'palette': PALETA_GEE
    }
}

# Zona de estudio: cuadrado de 10 x 10 km centrado en el punto
def crear_region(lat, lon):
    punto = ee.Geometry.Point([lon, lat])   # En GEE primero la longitud y después la latitud
    return punto.buffer(5000).bounds()      # 5 km hacia cada lado

# Elimina los píxeles con nubes y sombras de la imagen.
def quitar_nubes(image, satellite):

    if satellite == "Sentinel-2":

        scl = image.select('SCL') # Sentinel-2: usa la banda SCL 

        # 3: sombra de nube, 8: nube probabilidad media, 9: nube probabilidad alta, 10: cirros
        sin_nubes = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)) 
        return image.updateMask(sin_nubes)

    else:

        # Landsat: usa la banda QA_PIXEL
        qa = image.select('QA_PIXEL')
        sin_nubes = qa.bitwiseAnd(63).eq(0)

    return image.updateMask(sin_nubes)



# Devuelve la colección de imágenes del satélite elegido que cubren la zona, están en el periodo seleccionado y tienen menos del 20% de nubes.
def coleccion_satelite(region, satellite):

    fecha_limite = ee.Date(f_fin).advance(1, 'day')   # filterDate no incluye el último día

    if satellite == "Sentinel-2":

        coleccion = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
        coleccion = coleccion.filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))

    elif satellite == "Landsat 8":

        coleccion = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
        coleccion = coleccion.filter(ee.Filter.lt('CLOUD_COVER', 20))

    elif satellite == "Landsat 9":

        coleccion = ee.ImageCollection('LANDSAT/LC09/C02/T1_L2')
        coleccion = coleccion.filter(ee.Filter.lt('CLOUD_COVER', 20))

    return (coleccion
            .filterBounds(region)
            .filterDate(f_ini, fecha_limite))


# =====================================================
# 6. VISUALIZACIÓN
# =====================================================

# Calcula el índice seleccionado sobre la imagen media y lo muestra en un mapa interactivo.
def mapa_indice():

    # Validaciones: hay que tener un índice seleccionado y fechas en orden correcto
    if not indices_tierra:
        st.info("Selecciona un índice de tierra o agua .")
        return

    if fecha_inicio > fecha_fin:
        st.error("La fecha inicial no puede ser posterior a la fecha final.")
        return

    # Región de estudio y colección de imágenes filtrada
    region = crear_region(latitud, longitud)
    coleccion = coleccion_satelite(region, satellite)

    # Si no hay imágenes que cumplan los filtros, avisar y terminar
    if coleccion.size().getInfo() == 0:
        st.warning("No hay imágenes con menos del 20% de nubes para esa zona y esas fechas. Prueba con un periodo más largo.")
        return

    # Media del periodo sin nubes y recorte a la zona de estudio
    imagen = coleccion.map(lambda image: quitar_nubes(image, satellite)).mean()

    st.subheader("Mapa de índices espectrales")

    # Mapa base centrado en la zona, sin capas por defecto
    mapa = folium.Map(location=[latitud, longitud], zoom_start=14, tiles=None)

    # Capa base: imagen satélite de ESRI
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri",
        name="ESRI Satélite",
        overlay=False,
        control=True
    ).add_to(mapa)

    # Capa base: mapa topográfico de ESRI
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri",
        name="ESRI Topográfico",
        overlay=False,
        control=True
    ).add_to(mapa)

    # Calcular y añadir los índices seleccionados al mapa
    for indice in [indices_tierra]:

        # Calcula el índice con la función correspondiente
        if indice == "EVI":
            imagen_indice = EVI(imagen, satellite)

        elif indice == "NBR":
            imagen_indice = NBR(imagen, satellite)

        elif indice == "SAVI":
            imagen_indice = SAVI(imagen, satellite)

        # Recorta el resultado a la zona de estudio
        imagen_indice = imagen_indice.clip(region)

        # Añade la capa del índice al mapa con su escala de visualización
        mapa.addLayer(imagen_indice, VIS_INDICES[indice], indice)

        # Escala de colores (leyenda) que se muestra en el mapa
        colores = LinearColormap(
            colors=["#" + color for color in PALETA_GEE],
            vmin=VIS_INDICES[indice]['min'],
            vmax=VIS_INDICES[indice]['max']
        )
        colores.caption = indice
        colores.add_to(mapa)

    # Control para activar o desactivar capas
    folium.LayerControl().add_to(mapa)

    st_folium(
        mapa,
        width=None,
        height=600,
        use_container_width=True
    )


# Pestaña de comparación de índices: todavía no implementada
def mapa_comparacion():
    pass

# =====================================================
# 7. PESTAÑAS
# =====================================================
# Crea las dos pestañas de la interfaz y muestra el contenido de cada una
tab_indice, tab_comparacion = st.tabs([
    "🗺️ Visualización del índice",
    "⚖️ Comparación de índices",
])

with tab_indice:
   mapa_indice()

with tab_comparacion:
   mapa_comparacion()