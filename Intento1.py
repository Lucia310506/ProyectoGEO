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
import plotly.express as px
import requests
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

hora = st.sidebar.selectbox(
    "Seleccionar hora",
    [f"H{i:02d}" for i in range(1, 25)],
    index=0
)

st.sidebar.subheader("Zona de estudio")
latitud = st.sidebar.number_input(
    "Latitud del centro", min_value=-90.0, max_value=90.0,
    value=39.0, step=0.001, format="%.6f"
)
longitud = st.sidebar.number_input(
    "Longitud del centro", min_value=-180.0, max_value=180.0,
    value=-0.3, step=0.001, format="%.6f"
)

st.sidebar.subheader("Índices espectrales")

indices_tierra = st.sidebar.multiselect(
    options=list(INDICES_TIERRA.keys())
)

indices_agua = st.sidebar.multiselect(
    options=list(INDICES_AGUA.keys())
)
# Localización: solo se pide si hay algún índice de agua seleccionado
localizacion = None
if indices_agua:
    localizacion = st.sidebar.selectbox(
        "Localización de la masa de agua",
        options=list(MASAS_DE_AGUA.keys()),)
    lat_loc, lon_loc = MASAS_DE_AGUA[localizacion]
    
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

def mapa_indice():
    pass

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
   