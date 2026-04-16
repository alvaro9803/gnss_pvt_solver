import os
import pandas as pd
import numpy as np
import folium
from src.parsers.rinex_obs import RinexObsParser
from src.parsers.rinex_nav import RinexNavParser
from src.algorithms.kepler import KeplerSolver
from src.algorithms.solver import PvtSolver
from src.utils.coordinates import ecef2geodetic
from src.utils.file_manager import automate_gnss_prep

def process_rinex_to_map(obs_file, nav_file):
    print(f"--- PROCESANDO: {obs_file} ---")
    
    # 1. Cargar datos
    obs_data = RinexObsParser(obs_file)
    obs_data.parse_header()
    obs_data.parse_epochs()
    df_obs = obs_data.get_data_as_dataframe()
    
    nav_data = RinexNavParser(nav_file)
    nav_data.parse()
    df_nav = nav_data.get_data_as_dataframe()
    
    results = []
    results_ecef = [] # Guardaremos las coordenadas XYZ puras para el cálculo de error
    unique_epochs = df_obs.index.get_level_values('epoch').unique()
    
    print(f"Detectadas {len(unique_epochs)} épocas. Calculando trayectoria...")

    # 2. Bucle principal: Procesar cada instante de tiempo
    for epoch in unique_epochs:
        try:
            epoch_obs = df_obs.loc[epoch]
            sat_positions = []
            pseudoranges = []
            
            for sat_id, row in epoch_obs.iterrows():
                if sat_id.startswith('G') and not pd.isna(row['C1C']):
                    # Buscar la efeméride más cercana
                    if (epoch, sat_id) in df_nav.index:
                        nav_row = df_nav.loc[(epoch, sat_id)]
                    else:
                        try:
                            nav_row = df_nav.xs(sat_id, level='sat_id').iloc[0]
                        except: continue

                    # Calcular posición del satélite
                    solver_kepler = KeplerSolver(nav_row)
                    
                    # --- LA CORRECCIÓN CRÍTICA DE TIEMPO GNSS (TOW) ---
                    # Python: Lunes=0, ..., Domingo=6. GPS: Domingo=0, Lunes=1...
                    gps_day = (epoch.weekday() + 1) % 7
                    # Tiempo de la semana (TOW): días en segundos + segundos del día actual
                    t_sec = (gps_day * 86400) + (epoch.hour * 3600) + (epoch.minute * 60) + epoch.second
                    
                    sat_x, sat_y, sat_z = solver_kepler.calculate_position(t_sec)
                    
                    # --- CORRECCIÓN FÍSICA: RELOJ DEL SATÉLITE ---
                    C = 299792458.0 # Velocidad de la luz en m/s
                    
                    # Extraemos el error del reloj del satélite y su deriva
                    t_k = t_sec - nav_row['Toe']
                    if t_k > 302400:  t_k -= 604800
                    elif t_k < -302400: t_k += 604800
                    
                    sat_clock_err = nav_row['clock_bias'] + (nav_row['clock_drift'] * t_k)
                    
                    # Corregimos la pseudodistancia bruta con la velocidad de la luz
                    corrected_pr = row['C1C'] + (C * sat_clock_err)
                    
                    sat_positions.append([sat_x, sat_y, sat_z])
                    pseudoranges.append(corrected_pr)

            # 3. Resolver posición del usuario (Mínimos Cuadrados)
            if len(sat_positions) >= 4:
                pvt = PvtSolver()
                ux, uy, uz, _ = pvt.solve(sat_positions, pseudoranges)
                
                # Guardamos ECEF para estadísticas y Lat/Lon para el mapa
                results_ecef.append([ux, uy, uz])
                lat, lon, alt = ecef2geodetic(ux, uy, uz)
                results.append([lat, lon])
                
        except Exception as e:
            continue

    # ---------------------------------------------------------
    # 4. ANÁLISIS DE ESTADÍSTICA Y ERROR
    # ---------------------------------------------------------
    if results_ecef:
        print("\n--- ANÁLISIS DE PRECISIÓN ---")
        
        # Calcular el centroide (la media)
        mean_x = np.mean([p[0] for p in results_ecef])
        mean_y = np.mean([p[1] for p in results_ecef])
        mean_z = np.mean([p[2] for p in results_ecef])
        
        # Posición real extraída de la cabecera del archivo de observaciones
        true_pos = obs_data.header_data.get('approx_pos', [0, 0, 0])
        
        if true_pos != [0, 0, 0]:
            error_x = mean_x - true_pos[0]
            error_y = mean_y - true_pos[1]
            error_z = mean_z - true_pos[2]
            
            # Error tridimensional (Euclidiano)
            error_3d = np.sqrt(error_x**2 + error_y**2 + error_z**2)
            
            print(f"Posición Media (Algoritmo): {mean_x:15.2f}, {mean_y:15.2f}, {mean_z:15.2f}")
            print(f"Posición Real (Oficial)   : {true_pos[0]:15.2f}, {true_pos[1]:15.2f}, {true_pos[2]:15.2f}")
            print(f">>> ERROR DE PRECISIÓN 3D : {error_3d:.2f} metros <<<\n")
            
            # Convertimos la posición real a geodésica para poner la chincheta en el mapa
            true_lat, true_lon, _ = ecef2geodetic(true_pos[0], true_pos[1], true_pos[2])

    # ---------------------------------------------------------
    # 5. GENERAR EL MAPA (CartoDB para evitar bloqueos)
    # ---------------------------------------------------------
    if results:
        print(f"¡Éxito! {len(results)} puntos calculados. Generando mapa...")
        m = folium.Map(location=results[0], zoom_start=18, tiles='CartoDB positron')
        
        # La trayectoria calculada (Random Walk)
        folium.PolyLine(results, color="blue", weight=2, opacity=0.8).add_to(m)
        
        # Chincheta roja en la POSICIÓN REAL
        if 'true_lat' in locals():
            folium.Marker(
                [true_lat, true_lon],
                popup="Posición Real de la Antena",
                icon=folium.Icon(color="red", icon="info-sign")
            ).add_to(m)
            
        m.save("resultado_tfg_mapa.html")
        print("Mapa guardado como 'resultado_tfg_mapa.html'. Ábrelo en tu navegador.")
    else:
        print("No se pudieron calcular suficientes puntos para el mapa.")

if __name__ == "__main__":
    DATA_DIR = "data"
    CONVERTER = os.path.join(DATA_DIR, "CRX2RNX.exe")
    
    automate_gnss_prep(DATA_DIR, CONVERTER)
    
    # Tus archivos del día 104
    obs_path = os.path.join(DATA_DIR, "BNEU00LAO_R_20261040000_01D_30S_MO.rnx") 
    nav_path = os.path.join(DATA_DIR, "BRDM00DLR_S_20261040000_01D_MN.rnx") 
    
    process_rinex_to_map(obs_path, nav_path)