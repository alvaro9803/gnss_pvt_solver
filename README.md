# GNSS PVT Solver 🛰️🌍

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Pandas-Data_Processing-150458.svg)](https://pandas.pydata.org/)
[![Numpy](https://img.shields.io/badge/Numpy-Matrix_Math-013243.svg)](https://numpy.org/)

Este proyecto es un **Motor de Posicionamiento, Velocidad y Tiempo (PVT)** desarrollado desde cero en Python. Es capaz de procesar archivos científicos espaciales (RINEX 3.x), calcular las órbitas de los satélites GPS y resolver la posición exacta de una antena en la Tierra utilizando algoritmos iterativos.

![Trayectoria calculada vs Posición Real (Random Walk)](assets\mapa_resultado.PNG)

*En la imagen: Trayectoria calculada iterativamente (línea azul, Random Walk con un error aproximado de ~300m) frente a la coordenada oficial milimétrica de la antena receptora (chincheta roja).*

## 🚀 Características Principales

1. **Pipeline de Datos Automatizado:** Descompresión en lote de archivos `.gz` y conversión nativa del estándar compacto Hatanaka (`.crx`) a RINEX estándar.
2. **Parsers Robustos:** Extracción y limpieza de datos estructurados complejos desde archivos de observación (`.obs`) y navegación (`.nav`) utilizando DataFrames de Pandas.
3. **Propagación Orbital (Leyes de Kepler):** Implementación del algoritmo de *Newton-Raphson* para resolver anomalías excéntricas y calcular coordenadas ECEF de la constelación GPS.
4. **Motor PVT (Mínimos Cuadrados Ordinarios):** Resolución del sistema de ecuaciones no lineales mediante álgebra matricial para encontrar coordenadas (X, Y, Z) y el error del reloj del receptor (bias).
5. **Correcciones Físicas:** Compensación por el error relativista y de reloj del satélite considerando el tiempo de vuelo de la señal ($c$).
6. **Visualización GIS:** Transformación de coordenadas ECEF a WGS84 (Lat, Lon, Alt) y generación de mapas web de trayectoria.

## 📁 Estructura del Proyecto

```text
gnss_pvt_solver/
│
├── data/                   # Archivos RINEX reales (.gz, .crx, .rnx)
├── src/                    
│   ├── algorithms/         # Lógica matemática (Kepler, OLS PVT)
│   ├── parsers/            # Lectores de archivos RINEX 3.x
│   └── utils/              # Transformaciones geodésicas y file manager
├── main.py                 # Orquestador y generador de mapas
└── README.md