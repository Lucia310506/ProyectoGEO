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
    page_icon="",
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
st.caption("Datos de las estaciones de medición")
# =====================================================
# 2. OBTECCION Y CARGA DE DATOS EN TIEMPO REAL
# =====================================================
def cargar_datos(): 
    ee.Authenticate()
    ee.Initialize(project="proyecto-geo-518509") #Introducir el nombre del proyecto creado en GEE
    
    
    return df
    
df = cargar_datos()

def add_ee_layer (self, ee_imagen, parametros, nombre):
    map_id = ee.Image(ee_imagen).getMapId(parametros)
    folium.raster_layers.TileLayer(
        tiles=map_id['tile_fetcher'].url_format, 
        attr = 'Alumno: Tecnologías de la Información Geográfica',
        name = nombre,
        overlay = True, # Permite la superposición
        control = True # Permite que aparezca la capa o no en el layer control
        ).add_to(self)

# Con esto creamos un método propio llamado addLayer que llamara a la función add_ee_layer
folium.Map.addLayer = add_ee_layer

#==============================
# Variables diccionarios para desplegables
#==============================
# Diccionario: código numérico -> nombre visible para el usuario -> Unidades






