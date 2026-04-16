import os
import pandas as pd

class RinexObsParser:
    """
    Clase encargada de leer y parsear archivos RINEX de Observación (versión 3.x).
    """

    def __init__(self, filepath):
        self.filepath = filepath
        self.header_data = {}  # Aquí guardaremos metadatos (tipos de señales, aprox position)
        self.observations = [] # Aquí guardaremos los datos numéricos por época
        
        # Validar que el archivo existe al instanciar la clase
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"No se encontró el archivo: {filepath}")

    def parse_header(self):
        """
        Extrae metadatos críticos de la cabecera del archivo .obs
        """
        self.header_data['obs_codes'] = {}
        current_sys = None  # Variable para recordar en qué satélite estamos si hay múltiples líneas
        
        with open(self.filepath, 'r') as file:
            for line in file:
                # La etiqueta de la línea siempre empieza en la columna 60
                label = line[60:].strip()
                content = line[:60]

                if label == 'RINEX VERSION / TYPE':
                    self.header_data['version'] = float(content[:20].strip())
                    self.header_data['type'] = content[20:40].strip()
                    if self.header_data['version'] < 3.0:
                        print("Advertencia: Este parser está diseñado para RINEX 3.x")

                elif label == 'SYS / # / OBS TYPES':
                    sys_char = content[0].strip()
                    
                    # Si hay una letra (G, E, R), es un sistema nuevo
                    if sys_char: 
                        current_sys = sys_char
                        if current_sys not in self.header_data['obs_codes']:
                            self.header_data['obs_codes'][current_sys] = []
                            
                    # Los códigos de los datos siempre empiezan en la columna 6.
                    # Los extraemos y los añadimos a la lista del sistema actual.
                    types = content[6:].split()
                    if current_sys:
                        self.header_data['obs_codes'][current_sys].extend(types)

                elif label == 'APPROX POSITION XYZ':
                    # Estos son tus coordenadas iniciales (x, y, z) para el algoritmo
                    coords = [float(content[i:i+14].strip()) for i in range(0, 42, 14)]
                    self.header_data['approx_pos'] = coords

                elif label == 'END OF HEADER':
                    break
        
        return self.header_data

    def parse_epochs(self):
        """
        Lee el bloque de datos y extrae las observaciones por cada época.
        Requiere que parse_header() se haya ejecutado primero.
        """
        with open(self.filepath, 'r') as file:
            lines = file.readlines()

        # Buscamos dónde terminaba el header
        start_line = 0
        for i, line in enumerate(lines):
            if 'END OF HEADER' in line:
                start_line = i + 1
                break

        i = start_line
        while i < len(lines):
            line = lines[i]
            
            # 1. Detectar el inicio de una nueva época
            if line.startswith('>'):
                # Extraemos la fecha y hora (Año, Mes, Día, Hora, Min, Seg)
                year = int(line[2:6])
                month = int(line[6:9])
                day = int(line[9:12])
                hour = int(line[12:15])
                minute = int(line[15:18])
                second = float(line[18:29])
                
                # Número de satélites en esta época
                num_sats = int(line[32:35])
                
                # 2. Leer las siguientes 'num_sats' líneas (los satélites)
                for j in range(1, num_sats + 1):
                    sat_line = lines[i + j]
                    sys = sat_line[0] # G, E, R, etc.
                    sat_id = sat_line[0:3].strip()
                    
                    # Obtenemos los tipos de datos que dijimos que había en el header
                    # (ej. ['C1C', 'L1C', 'D1C'])
                    expected_obs = self.header_data['obs_codes'].get(sys, [])
                    
                    # Diccionario para este satélite en esta época
                    obs_data = {
                        'epoch': f"{year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:05.2f}",
                        'sat_id': sat_id
                    }
                    
                    # 3. Leer cada dato por ancho fijo (cada bloque es de 14 a 16 caracteres)
                    # El primer dato empieza en el índice 3.
                    char_idx = 3
                    for obs_code in expected_obs:
                        val_str = sat_line[char_idx : char_idx+14].strip()
                        if val_str: # Si no está vacío
                            obs_data[obs_code] = float(val_str)
                        else:
                            obs_data[obs_code] = None # Manejo de datos faltantes
                            
                        char_idx += 16 # Saltamos al siguiente bloque (14 de dato + 2 de flags)
                        
                    self.observations.append(obs_data)
                
                # Avanzamos el índice general hasta la siguiente época
                i += (num_sats + 1)
            else:
                i += 1

    def get_data_as_dataframe(self):
        """
        Convierte la lista de observaciones en un DataFrame de Pandas,
        formatea las fechas y organiza los datos para el motor matemático.
        """
        # Verificación de seguridad básica
        if not self.observations:
            print("Advertencia: No hay observaciones para convertir. ¿Ejecutaste parse_epochs()?")
            return pd.DataFrame()

        # 1. Crear el DataFrame a partir de la lista de diccionarios
        df = pd.DataFrame(self.observations)

        # 2. Convertir la columna 'epoch' a un objeto datetime de Pandas real
        # Esto es vital porque en GNSS calcularás diferencias de tiempo en milisegundos
        df['epoch'] = pd.to_datetime(df['epoch'])

        # 3. Ordenar lógicamente: primero por tiempo, y dentro de cada época, por satélite
        df = df.sort_values(by=['epoch', 'sat_id'])

        # 4. Establecer un índice múltiple (Opcional pero muy pro)
        # Esto te permitirá buscar rápidamente algo como: "Dame los datos del satélite G01 a las 12:00"
        df = df.set_index(['epoch', 'sat_id'])

        return df
    
    
