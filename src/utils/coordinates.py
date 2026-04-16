import numpy as np

# Constantes del Elipsoide WGS84
A = 6378137.0           # Semieje mayor (metros)
E2 = 0.00669437999014   # Primera excentricidad al cuadrado

def ecef2geodetic(x, y, z):
    """
    Convierte coordenadas ECEF (X, Y, Z) en metros a 
    coordenadas geodésicas (Latitud, Longitud, Altitud).
    """
    # 1. Cálculo de la Longitud (Exacta)
    lon = np.arctan2(y, x)
    
    # 2. Distancia desde el eje Z (p)
    p = np.sqrt(x**2 + y**2)
    
    # Si estamos exactamente en los polos (p=0), evitamos división por cero
    if p == 0:
        lat = np.sign(z) * np.pi / 2
        h = abs(z) - A * np.sqrt(1 - E2)
        return np.degrees(lat), np.degrees(lon), h

    # 3. Cálculo iterativo de la Latitud y Altitud
    # Estimación inicial
    lat = np.arctan2(z, p * (1 - E2))
    h = 0.0
    
    # Bucle iterativo (normalmente converge en 3 o 4 pasos)
    for _ in range(10):
        # N es el radio de curvatura en la vertical principal
        N = A / np.sqrt(1 - E2 * np.sin(lat)**2)
        
        # Nueva altitud
        h = (p / np.cos(lat)) - N
        
        # Nueva latitud
        lat = np.arctan2(z, p * (1 - E2 * (N / (N + h))))
        
    # 4. Convertir radianes a grados para que sea legible
    lat_deg = np.degrees(lat)
    lon_deg = np.degrees(lon)
    
    return lat_deg, lon_deg, h