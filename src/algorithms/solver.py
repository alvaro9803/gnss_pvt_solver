import numpy as np

class PvtSolver:
    """
    Motor matemático para resolver la posición del usuario usando
    el método iterativo de Mínimos Cuadrados Ordinarios (OLS).
    """

    def __init__(self):
        # Empezamos suponiendo que estamos en el centro de la Tierra (0,0,0)
        # y que nuestro reloj es perfecto (bias = 0)
        # Estado = [X, Y, Z, Clock_Bias_Meters]
        self.state = np.zeros(4) 

    def solve(self, sat_positions, pseudoranges, tol=1e-4, max_iter=10):
        """
        sat_positions: Array o lista de listas con [[X1,Y1,Z1], [X2,Y2,Z2], ...]
        pseudoranges: Array o lista con las pseudodistancias [P1, P2, ...]
        
        Retorna: Tu posición (X, Y, Z) y el error del reloj en metros.
        """
        # Verificación de seguridad
        if len(sat_positions) < 4 or len(pseudoranges) < 4:
            raise ValueError("¡Se necesitan al menos 4 satélites para calcular 3D + Tiempo!")

        sat_positions = np.array(sat_positions)
        pseudoranges = np.array(pseudoranges)
        
        for iteration in range(max_iter):
            num_sats = len(sat_positions)
            
            # G es la matriz de diseño (Geometría)
            # dP es el vector de residuales de pseudodistancia
            G = np.zeros((num_sats, 4))
            dP = np.zeros(num_sats)
            
            for i in range(num_sats):
                # Coordenadas del satélite
                Xs, Ys, Zs = sat_positions[i]
                P_obs = pseudoranges[i]
                
                # 1. Distancia geométrica desde nuestra posición estimada al satélite
                dx = Xs - self.state[0]
                dy = Ys - self.state[1]
                dz = Zs - self.state[2]
                dist = np.sqrt(dx**2 + dy**2 + dz**2)
                
                # 2. Pseudodistancia calculada (Distancia + el error de nuestro reloj)
                P_comp = dist + self.state[3]
                
                # 3. Residual (Lo que medimos de verdad - Lo que suponemos)
                dP[i] = P_obs - P_comp
                
                # 4. Derivadas parciales (Vectores unitarios invertidos) para llenar G
                G[i, 0] = -dx / dist
                G[i, 1] = -dy / dist
                G[i, 2] = -dz / dist
                G[i, 3] = 1.0  # La derivada respecto al error del reloj siempre es 1
                
            # 5. Ecuación mágica de Mínimos Cuadrados
            # Delta_X = (G^T * G)^-1 * G^T * dP
            G_T = G.T
            # np.linalg.inv calcula la matriz inversa
            delta_X = np.linalg.inv(G_T @ G) @ G_T @ dP
            
            # 6. Actualizamos nuestra posición estimada
            self.state = self.state + delta_X
            
            # 7. Condición de salida: Si la corrección es menor que la tolerancia (ej. 0.1 milímetros)
            if np.linalg.norm(delta_X[0:3]) < tol:
                print(f"PvtSolver: Convergencia alcanzada en {iteration + 1} iteraciones.")
                break
                
        return self.state[0], self.state[1], self.state[2], self.state[3]