# ============================================================
# DATOS DE ENTRADA — PUENTE GRÚA 25 TON
# Norma: ANSI/AISC 360-10 (LRFD) | CMAA #70 Clase C
# ============================================================

CRANE = {
    "Q":          25000,    # kgf - Capacidad nominal de la grúa
    "W_carro":     3500,    # kgf - Peso del carro + polipasto (trolley)
    "W_puente":    5500,    # kgf - Peso del puente grúa (bridge)
    "S_grua":       7.0,    # m   - Luz del puente grúa (entre ejes de rieles)
    "e_min":        1.16,   # m   - Distancia mínima gancho a riel (dato fabricante)
    "a_rueda":      1.8,    # m   - Separación entre ruedas de TESTERA sobre riel carrilera
    "a_carro":      1.2,    # m   - Separación entre ruedas del CARRO sobre viga puente (wheelbase carro)
    "clase_CMAA":  "C",     # Clasificación CMAA
}

STRUCTURE = {
    "L_nave":      24.0,    # m   - Longitud total de la nave (recorrido longitudinal)
    "N_vanos":      5,      # Número de vanos entre columnas (por fila)
    "N_col":       10,      # Número total de columnas (2 filas × 5)
    "L_vano_tipo":  7.0,    # m   - Luz delvano tipo (diseño)
    "L_vano_ext":   5.0,    # m   - Luz de los vanos extremos
    "H_col":        8.0,    # m   - Altura de columnas (base a eje viga carrilera)
    "puntales":     True,   # True = puntales de rodilla activos
    "L_ef_con_puntales": 5.0,  # m - Luz efectiva con puntales de rodilla
}

RAIL = {
    "tipo":        "barra_maciza",  # Riel de sección rectangular maciza
    "h_riel":       7.5,    # cm  - Altura del riel (barra 75×75mm propuesta)
    "b_riel":       7.5,    # cm  - Ancho del riel
    "w_riel":      44.2,    # kgf/m - Peso del riel (7850 × 0.075 × 0.075 = 44.2 kgf/m)
    "N1":           5.0,    # cm  - Longitud de contacto rueda-riel (estimada)
    "w_acces":     55.0,    # kgf/m - Peso de accesorios (pasarelas, bandejas, etc.)
}
# Nota: si el riel es 50×50mm → h_riel=5.0, b_riel=5.0, w_riel=19.6 kgf/m

STEEL_A36 = {
    "Fy":         2530,     # kgf/cm² - Esfuerzo de fluencia (A36)
    "Fu":         4080,     # kgf/cm² - Esfuerzo último
    "E":       2100000,    # kgf/cm² - Módulo de elasticidad
    "rho":        7850,     # kgf/m³  - Densidad
}

CMAA_C = {
    "C_IV":       0.25,     # Factor de impacto vertical (25% cabina/remoto)
    "C_FLa":      0.20,     # Factor lateral (20% de Q+W_carro)
    "C_FLo":      0.10,     # Factor longitudinal (10% de cargas verticales)
    "flecha_v":   600,      # Denominador límite flecha vertical (L/600)
    "flecha_h":   400,      # Denominador límite flecha horizontal (L/400)
    "flecha_abs": 2.5,      # cm - Flecha absoluta máxima
    "N_ciclos":   500000,   # Ciclos totales vida útil (fatiga)
    "Cat_fatiga": "B",      # Categoría de fatiga AISC App.3
}

# Cargas por rueda (calculadas por estática de la grúa)
# Carro en posición más desfavorable (a e_min del riel cercano)
# R_cerca = (Q+W_carro)*(S-e_min)/S + W_puente/2  → por 2 ruedas → /2 = P_max
# R_lejos = (Q+W_carro)*e_min/S + W_puente/2      → por 2 ruedas → /2 = P_min
WHEEL_LOADS = {
    "P_max":     13263.57,  # kgf - Carga máxima por rueda (servicio) - riel cercano
    "P_min":      3736.43,  # kgf - Carga mínima por rueda (servicio) - riel lejano
    "P_sed":      1375.0,   # kgf - Carga por rueda sin carga izada
    # Verificación: P_max + P_min ≈ (Q+W_carro+W_puente)/4 = 34000/4 = 8500 → no cuadra
    # En realidad: 2*(P_max+P_min) = 2*(13263.57+3736.43) = 34000 kgf = Q+W_carro+W_puente ✓
}

# Puntales de rodilla (knee braces) — conectan columna con viga carrilera
PUNTAL = {
    "perfil":       "HEA 400",   # Perfil del puntal de rodilla
    "L_v":          2.0,         # m   - Longitud vertical del puntal (a lo largo de columna)
    "L_h":          2.0,         # m   - Longitud horizontal del puntal (a lo largo de viga)
    "tipo_union":   "soldada",   # Tipo de unión (soldada / atornillada)
    "activo":       True,        # True = puntales activos en el modelo
}
# El puntal forma un triángulo rígido: columna (vertical) + viga (horizontal) + diagonal (puntal)
# La diagonal tiene longitud = sqrt(L_v² + L_h²)
# Ángulo con la horizontal: θ = atan(L_v / L_h)
