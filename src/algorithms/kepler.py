import numpy as np

class KeplerSolver:
    """
    Motor matemático para calcular las coordenadas ECEF (X, Y, Z) 
    de un satélite GPS a partir de sus efemérides.
    """
    MU = 3.986005e14          # Constante gravitacional WGS84 (m^3/s^2)
    OMEGA_E = 7.2921151467e-5 # Velocidad angular de la Tierra (rad/s)

    def __init__(self, ephemeris_row):
        self.eph = ephemeris_row

    def solve_eccentric_anomaly(self, M_k, e, tol=1e-12, max_iter=15):
        """
        Resuelve la Ecuación de Kepler usando Newton-Raphson.
        """
        # Estimación inicial: Si la excentricidad es pequeña, E_k se parece mucho a M_k
        E = M_k 
        
        for i in range(max_iter):
            # Calculamos el valor de la función y su derivada
            f_E = E - e * np.sin(E) - M_k
            f_prime_E = 1.0 - e * np.cos(E)
            
            # Calculamos la corrección
            delta_E = f_E / f_prime_E
            
            # Actualizamos E
            E = E - delta_E
            
            # Condición de salida: Si la corrección es minúscula, hemos llegado
            if abs(delta_E) < tol:
                break
                
        return E

    def calculate_position(self, t):
        """
        Calcula las coordenadas X, Y, Z del satélite en el instante 't'.
        't' es el tiempo GPS en segundos de la semana (Time of Week).
        """
        # 1. Parámetros básicos extraídos de nuestro DataFrame
        A = self.eph['sqrtA'] ** 2
        e = self.eph['e']
        t_oe = self.eph['Toe']
        
        # 2. Cálculo del tiempo transcurrido desde la efeméride (t_k)
        t_k = t - t_oe
        # Corrección por si hay cambio de semana en el calendario GPS
        if t_k > 302400:  t_k -= 604800
        elif t_k < -302400: t_k += 604800
            
        # 3. Anomalía Media (M_k)
        n_0 = np.sqrt(self.MU / (A ** 3)) # Movimiento medio calculado
        n = n_0 + self.eph['delta_n']     # Movimiento medio corregido
        M_k = self.eph['M0'] + n * t_k    # Anomalía media en el instante t_k
        
        # 4. Anomalía Excéntrica (E_k) usando nuestro método de Newton-Raphson!
        E_k = self.solve_eccentric_anomaly(M_k, e)
        
        # 5. Anomalía Verdadera (nu_k)
        # Usamos arctan2 para mantener el cuadrante correcto (importante en geometría)
        y = np.sqrt(1 - e**2) * np.sin(E_k)
        x = np.cos(E_k) - e
        nu_k = np.arctan2(y, x)
        
        # 6. Argumento de Latitud (Phi_k)
        Phi_k = nu_k + self.eph['omega']
        
        # 7. Correcciones armónicas de segundo orden (perturbaciones por la forma de la Tierra)
        # C_us, C_uc, C_rs, etc., deberían extraerse del archivo NAV (añadiremos esto si no está)
        # Para mantener el código de este ejemplo funcionando asumo 0 si no los parseamos antes:
        C_us = self.eph.get('Cus', 0.0)
        C_uc = self.eph.get('Cuc', 0.0)
        C_rs = self.eph.get('Crs', 0.0)
        C_rc = self.eph.get('Crc', 0.0)
        C_is = self.eph.get('Cis', 0.0)
        C_ic = self.eph.get('Cic', 0.0)

        delta_u_k = C_us * np.sin(2 * Phi_k) + C_uc * np.cos(2 * Phi_k)
        delta_r_k = C_rs * np.sin(2 * Phi_k) + C_rc * np.cos(2 * Phi_k)
        delta_i_k = C_is * np.sin(2 * Phi_k) + C_ic * np.cos(2 * Phi_k)
        
        # 8. Parámetros corregidos
        u_k = Phi_k + delta_u_k               # Latitud corregida
        r_k = A * (1 - e * np.cos(E_k)) + delta_r_k # Radio corregido
        i_k = self.eph['i0'] + delta_i_k + self.eph.get('IDOT', 0.0) * t_k # Inclinación corregida
        
        # 9. Posición en el plano orbital 2D del satélite
        x_k_prime = r_k * np.cos(u_k)
        y_k_prime = r_k * np.sin(u_k)
        
        # 10. Longitud del nodo ascendente corregida (Omega_k)
        # Tene en cuenta la rotación de la Tierra durante el tiempo que la señal viaja
        Omega_k = self.eph['Omega0'] + (self.eph['Omega_dot'] - self.OMEGA_E) * t_k - self.OMEGA_E * t_oe
        
        # 11. Conversión final a coordenadas ECEF 3D (X, Y, Z)
        X_k = x_k_prime * np.cos(Omega_k) - y_k_prime * np.cos(i_k) * np.sin(Omega_k)
        Y_k = x_k_prime * np.sin(Omega_k) + y_k_prime * np.cos(i_k) * np.cos(Omega_k)
        Z_k = y_k_prime * np.sin(i_k)
        
        return X_k, Y_k, Z_k