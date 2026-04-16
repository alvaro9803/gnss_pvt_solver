import os
import pandas as pd

class RinexNavParser:
    """
    Clase para leer archivos RINEX de Navegación (versión 3.x).
    Extrae las efemérides (leyes de Kepler) de cada satélite.
    """
    def __init__(self, filepath):
        self.filepath = filepath
        self.nav_data = [] 
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"No se encontró el archivo: {filepath}")

    def parse(self):
        """
        Lee el archivo saltando la cabecera y procesando bloques de 8 líneas.
        """
        with open(self.filepath, 'r') as file:
            lines = file.readlines()
            
        start_line = 0
        for i, line in enumerate(lines):
            if 'END OF HEADER' in line:
                start_line = i + 1
                break
                
        i = start_line
        while i < len(lines):
            # En RINEX 3, un bloque de navegación GPS (G) ocupa 8 líneas.
            # Verificamos que queden suficientes líneas por leer
            if i + 8 <= len(lines):
                # Para este TFG, nos centraremos en satélites GPS (Empiezan por G)
                if lines[i].startswith('G'):
                    entry = self._parse_nav_block(lines[i : i+8])
                    self.nav_data.append(entry)
                i += 8
            else:
                break
                
        return self.nav_data

    def _parse_nav_block(self, lines):
        """
        Extrae los parámetros de Kepler convirtiendo el formato Fortran 'D' a 'E'.
        Mapeo exacto según el estándar RINEX 3.04 para satélites GPS.
        """
        def str2float(string):
            if not string or string.isspace(): 
                return 0.0
            return float(string.replace('D', 'E').replace('d', 'E'))

        # Línea 0: ID del satélite y época (Año, Mes, Día, Hora, Min, Seg)
        sat_id = lines[0][0:3].strip()
        year = int(lines[0][4:8])
        month = int(lines[0][9:11])
        day = int(lines[0][12:14])
        hour = int(lines[0][15:17])
        minute = int(lines[0][18:20])
        second = int(lines[0][21:23])
        
        data = {
            'sat_id': sat_id,
            'epoch': f"{year}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}",
            
            # Línea 0
            'clock_bias': str2float(lines[0][23:42]),
            'clock_drift': str2float(lines[0][42:61]),
            'clock_drift_rate': str2float(lines[0][61:80]),
            
            # Línea 1
            'Crs': str2float(lines[1][23:42]),
            'delta_n': str2float(lines[1][42:61]),
            'M0': str2float(lines[1][61:80]),
            
            # Línea 2 (Añadidos Cuc y Cus)
            'Cuc': str2float(lines[2][4:23]),
            'e': str2float(lines[2][23:42]),
            'Cus': str2float(lines[2][42:61]),
            'sqrtA': str2float(lines[2][61:80]),
            
            # Línea 3 (Añadidos Cic y Cis)
            'Toe': str2float(lines[3][4:23]),
            'Cic': str2float(lines[3][23:42]),
            'Omega0': str2float(lines[3][42:61]),
            'Cis': str2float(lines[3][61:80]),
            
            # Línea 4 (Corregido Omega_dot y añadido Crc)
            'i0': str2float(lines[4][4:23]),
            'Crc': str2float(lines[4][23:42]),
            'omega': str2float(lines[4][42:61]),
            'Omega_dot': str2float(lines[4][61:80]), # <--- ¡Aquí estaba el bug!
            
            # Línea 5 (Añadido IDOT)
            'IDOT': str2float(lines[5][4:23])
        }
        return data

    def get_data_as_dataframe(self):
        """
        Convierte la lista a DataFrame y ajusta los índices igual que en el obs_parser.
        """
        if not self.nav_data:
            print("Advertencia: No hay datos de navegación.")
            return pd.DataFrame()
            
        df = pd.DataFrame(self.nav_data)
        df['epoch'] = pd.to_datetime(df['epoch'])
        df = df.sort_values(by=['epoch', 'sat_id'])
        df = df.set_index(['epoch', 'sat_id'])
        return df