import os
import gzip
import shutil
import subprocess

def automate_gnss_prep(data_folder, converter_path):
    """
    Busca archivos .gz en la carpeta, los descomprime a .crx 
    y luego usa CRX2RNX.exe para obtener el .rnx final.
    """
    print("--- INICIANDO PREPARACIÓN AUTOMÁTICA DE ARCHIVOS ---")
    
    for filename in os.listdir(data_folder):
        if filename.endswith(".gz"):
            gz_path = os.path.join(data_folder, filename)
            crx_path = gz_path.replace(".gz", "")
            rnx_path = crx_path.replace(".crx", ".rnx")
            
            # 1. Descomprimir GZIP (.gz -> .crx)
            if not os.path.exists(crx_path):
                print(f"Descomprimiendo GZIP: {filename}...")
                with gzip.open(gz_path, 'rb') as f_in:
                    with open(crx_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
            
            # 2. Convertir Hatanaka (.crx -> .rnx) usando el ejecutable
            if filename.endswith(".crx.gz") and not os.path.exists(rnx_path):
                print(f"Convirtiendo Hatanaka a RINEX: {os.path.basename(crx_path)}...")
                try:
                    # Ejecutamos el .exe externamente
                    subprocess.run([converter_path, crx_path], check=True, capture_output=True)
                    print(f"¡Éxito! Creado: {os.path.basename(rnx_path)}")
                except subprocess.CalledProcessError as e:
                    print(f"Error al convertir {crx_path}: {e}")
                except FileNotFoundError:
                    print(f"Error: No se encontró el ejecutable en {converter_path}")

    print("--- PREPARACIÓN FINALIZADA ---\n")