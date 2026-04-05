# PROMPT PARA CLAUDE CODE: Programa de Cálculo Estructural — Puente Grúa 25 ton

## CONTEXTO

Soy ingeniero estructural diseñando la estructura de soporte de un puente grúa birriel de 25 toneladas. Necesito un programa en Python que realice TODOS los cálculos analíticos según ANSI/AISC 360-10 (LRFD) y exporte los resultados a un Excel formateado como memoria de cálculo.

El programa debe cubrir DOS cálculos independientes:
1. **Vigas del puente grúa** (las 2 vigas birriel que forman el puente, L=7m)
2. **Vigas carrileras** de la estructura de soporte (L_ef variable: 5m con puntales, 7m sin puntales)
3. **Columnas** del pórtico de soporte independiente

## ESTRUCTURA DEL PROYECTO

```
crane_design/
├── main.py                    # Ejecutor principal
├── inputs.py                  # Datos de entrada centralizados
├── profiles.py                # Base de datos de perfiles + funciones de búsqueda
├── barre.py                   # Posición crítica Barré y envolventes isostáticas
├── calc_viga_puente.py        # Cálculo 1: vigas del puente grúa
├── calc_viga_carrilera.py     # Cálculo 2: vigas carrileras
├── calc_columna.py            # Cálculo 3: columnas del pórtico
├── export_excel.py            # Exporta a Excel formateado
└── README.md                  # Documentación del programa
```

---

## ARCHIVO: inputs.py

Todos los datos de entrada en un solo diccionario. Unidades: kgf, cm, m según contexto (indicar siempre).

```python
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
    "a_rueda":      1.8,    # m   - Separación entre ruedas (wheelbase)
    "clase_CMAA":  "C",     # Clasificación CMAA
}

STRUCTURE = {
    "L_nave":      24.0,    # m   - Longitud total de la nave (recorrido longitudinal)
    "N_vanos":      5,      # Número de vanos entre columnas (por fila)
    "N_col":       10,      # Número total de columnas (2 filas × 5)
    "L_vano_tipo":  7.0,    # m   - Luz del vano tipo (diseño)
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
    "E":       2100000,     # kgf/cm² - Módulo de elasticidad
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
```

---

## ARCHIVO: profiles.py

Base de datos de perfiles europeos. Incluir al menos estos perfiles con TODAS las propiedades:

### Propiedades requeridas por perfil (unidades: mm para dimensiones, cm² para A, cm⁴ para I, cm³ para S y Z):
- `nombre`, `serie` (HEA/HEB/IPE)
- `d` (peralte total, mm)
- `bf` (ancho ala, mm)
- `tw` (espesor alma, mm)
- `tf` (espesor ala, mm)
- `r` (radio acuerdo, mm)
- `A` (área, cm²)
- `w` (peso, kgf/m)
- `Ix`, `Sx`, `Zx` (inercia, módulo elástico, módulo plástico — eje fuerte, cm⁴/cm³)
- `Iy`, `Sy`, `Zy` (eje débil, cm⁴/cm³)
- `J` (constante torsión St. Venant, cm⁴) — CALCULAR si no está en tabla: J ≈ (2·bf·tf³ + (d-2tf)·tw³) / 3
- `Cw` (constante alabeo, cm⁶) — CALCULAR: Cw = tf·(d-tf)²·bf³ / 24

### Perfiles a incluir (datos exactos de la tabla del usuario):

```
HEA 300: d=290, bf=300, tw=8.5, tf=14, r=27, A=112.5, w=88.3, Ix=18260, Sx=1260, Iy=6310, Sy=421
HEA 320: d=310, bf=300, tw=9, tf=15.5, r=27, A=124, w=97.6, Ix=22930, Sx=1480, Iy=6990, Sy=466
HEA 340: d=330, bf=300, tw=9.5, tf=16.5, r=27, A=133, w=105, Ix=27690, Sx=1680, Iy=7440, Sy=496
HEA 360: d=350, bf=300, tw=10, tf=17.5, r=27, A=143, w=112, Ix=33090, Sx=1890, Iy=7890, Sy=526
HEA 400: d=390, bf=300, tw=11, tf=19, r=27, A=159, w=125, Ix=45070, Sx=2311, Iy=8560, Sy=571
HEA 450: d=440, bf=300, tw=11.5, tf=21, r=27, A=178, w=140, Ix=63720, Sx=2900, Iy=9470, Sy=631
HEA 500: d=490, bf=300, tw=12, tf=23, r=27, A=198, w=155, Ix=86970, Sx=3550, Iy=10370, Sy=691

HEB 300: d=300, bf=300, tw=11, tf=19, r=27, A=149.1, w=117, Ix=25170, Sx=1678, Iy=8563, Sy=571
HEB 320: d=320, bf=300, tw=11.5, tf=20.5, r=27, A=161.3, w=126, Ix=30820, Sx=1926, Iy=9239, Sy=616
HEB 340: d=340, bf=300, tw=12, tf=21.5, r=27, A=170.9, w=134, Ix=36660, Sx=2156, Iy=9690, Sy=646
HEB 360: d=360, bf=300, tw=12.5, tf=22.5, r=27, A=180.6, w=142, Ix=43190, Sx=2400, Iy=10140, Sy=676
HEB 400: d=400, bf=300, tw=13.5, tf=24, r=27, A=197.8, w=155, Ix=57680, Sx=2880, Iy=10820, Sy=721
HEB 450: d=450, bf=300, tw=14, tf=26, r=27, A=218, w=171, Ix=79890, Sx=3551, Iy=11720, Sy=781
HEB 500: d=500, bf=300, tw=14.5, tf=28, r=27, A=238.6, w=187, Ix=107200, Sx=4287, Iy=12620, Sy=842

IPE 300: d=300, bf=150, tw=7.1, tf=10.7, r=15, A=53.8, w=42.2, Ix=8356, Sx=557, Iy=604, Sy=80.5
IPE 330: d=330, bf=160, tw=7.5, tf=11.5, r=18, A=62.6, w=49.1, Ix=11770, Sx=713, Iy=788, Sy=98.5
IPE 360: d=360, bf=170, tw=8, tf=12.7, r=18, A=72.7, w=57.1, Ix=16270, Sx=904, Iy=1040, Sy=122
IPE 400: d=400, bf=180, tw=8.6, tf=13.5, r=21, A=84.5, w=66.3, Ix=23130, Sx=1156, Iy=1318, Sy=146
IPE 450: d=450, bf=190, tw=9.4, tf=14.6, r=21, A=98.8, w=77.6, Ix=33740, Sx=1500, Iy=1676, Sy=176
IPE 500: d=500, bf=200, tw=10.2, tf=16, r=21, A=116, w=91, Ix=48200, Sx=1928, Iy=2142, Sy=214
```

### Función de propiedades derivadas:
```python
def derived_props(p, Fy, E):
    """Calcula propiedades derivadas de un perfil p (dict con d, bf, tw, tf, r, A, Ix, Iy, Sx, Sy)"""
    d, bf, tw, tf, r = p['d'], p['bf'], p['tw'], p['tf'], p['r']  # todo en mm
    k = tf + r                          # mm
    h = d - 2*k                         # mm - altura libre del alma
    ho = d - tf                          # mm - dist. entre centroides de alas
    rx = (p['Ix'] / p['A'])**0.5        # cm - radio de giro X (Ix y A en cm⁴ y cm²)
    ry = (p['Iy'] / p['A'])**0.5        # cm - radio de giro Y
    
    # Zx estimado si no está en tabla: Zx ≈ 1.12 * Sx (para perfiles I/H típicos)
    Zx = p.get('Zx', 1.12 * p['Sx'])   # cm³
    Zy = p.get('Zy', bf/10 * bf/10 * tf/10 / 4 * 2)  # cm³ - Zy = bf²·tf/4 (por ala)
    
    # J - constante de torsión de St. Venant (cm⁴)
    # J ≈ (2·bf·tf³ + (d-2tf)·tw³) / 3   — todo en cm
    bf_cm, tf_cm, tw_cm, d_cm = bf/10, tf/10, tw/10, d/10
    J = (2 * bf_cm * tf_cm**3 + (d_cm - 2*tf_cm) * tw_cm**3) / 3
    
    # Cw - constante de alabeo (cm⁶)
    ho_cm = ho / 10
    Cw = tf_cm * ho_cm**2 * bf_cm**3 / 24
    
    # Parámetros de pandeo lateral
    Sx = p['Sx']  # cm³
    rts = ((p['Iy'] * ho_cm / (2 * Sx))**0.5)**0.5  # cm — AISC F2
    # Corrección: rts = √(√(Iy·ho/(2·Sx)))  → esto parece mal
    # AISC: rts² = √(Iy·Cw)/Sx  → rts = (√(Iy·Cw)/Sx)^0.5
    rts = ((p['Iy'] * Cw)**0.5 / Sx)**0.5  # cm
    
    c = 1.0  # perfiles doblemente simétricos
    
    # Longitudes de pandeo lateral (cm)
    Lp = 1.76 * ry * (E/Fy)**0.5                    # cm — AISC F2-5
    
    # Lr — AISC F2-6
    term1 = J * c / (Sx * ho_cm)
    Lr = 1.95 * rts * (E / (0.7*Fy)) * (term1 + (term1**2 + 6.76*(0.7*Fy/E)**2)**0.5)**0.5  # cm
    
    return {
        'k': k, 'h': h, 'ho': ho,  # mm
        'rx': rx, 'ry': ry,         # cm
        'Zx': Zx, 'Zy': Zy,        # cm³
        'J': J, 'Cw': Cw,          # cm⁴, cm⁶
        'rts': rts, 'c': c,        # cm, —
        'Lp': Lp, 'Lr': Lr,        # cm
    }
```

---

## ARCHIVO: barre.py — Posición crítica y envolventes

```python
def barre_position(L, a):
    """
    Posición crítica de Barré para momento máximo.
    2 cargas puntuales P separadas 'a', en viga biapoyada de luz L.
    Retorna x_crit (posición de la rueda más cercana al centro).
    """
    x = L/2 - a/4
    return x

def max_moment_two_loads(P, L, a):
    """
    Momento máximo por 2 cargas puntuales iguales P separadas 'a' 
    en viga isostática de luz L. Fórmula de Barré.
    M_max = P/(2L) · (L - a/2)²
    """
    M = P / (2*L) * (L - a/2)**2
    return M

def max_reaction_two_loads(P, L, a):
    """
    Reacción máxima en apoyo por 2 cargas P separadas 'a'.
    R_max = P · (2 - a/L)  [las 2 cargas están sobre la viga]
    """
    R = P * (2 - a/L)
    return R

def deflection_two_loads(P, L, a, E, I):
    """
    Deflexión máxima en viga isostática por 2 cargas P separadas 'a'.
    Con las cargas simétricas al centro:
    X = (L - a) / 2
    δ = P·X/(24·E·I) · (3·L² - 4·X²)
    Unidades: P en kgf, L/a en cm, E en kgf/cm², I en cm⁴ → δ en cm
    """
    X = (L - a) / 2
    delta = P * X / (24 * E * I) * (3 * L**2 - 4 * X**2)
    return delta

def deflection_distributed(w, L, E, I):
    """
    Deflexión máxima por carga distribuida w en viga isostática.
    δ = 5·w·L⁴ / (384·E·I)
    Unidades: w en kgf/cm, L en cm, E en kgf/cm², I en cm⁴ → δ en cm
    """
    delta = 5 * w * L**4 / (384 * E * I)
    return delta

def moment_distributed(w, L):
    """M_max = w·L²/8. Unidades: w en kgf/cm, L en cm → M en kgf·cm"""
    return w * L**2 / 8
```

---

## ARCHIVO: calc_viga_puente.py — Cálculo 1

### Modelo
- Viga simplemente apoyada, L = 7.0 m
- 2 cargas puntuales móviles (ruedas del carro/trolley sobre la viga puente)
- Separación entre ruedas del carro: usar track_gauge ≈ e_min = 1.16 m (distancia entre ruedas del carro sobre cada viga del puente, NO confundir con a_rueda=1.8m que es la separación entre ruedas de la testera sobre la viga carrilera)
  
**IMPORTANTE**: Las cargas sobre la viga puente NO son P_max/P_min. Esos son datos por RIEL (carrilera). La carga sobre cada viga puente se calcula así:
```
Carga total a repartir en el puente = Q + W_carro = 25000 + 3500 = 28500 kgf
Cada viga puente recibe la reacción de las 2 ruedas del carro:
  - Si carro en el centro: P_por_viga = 28500 / 2 = 14250 kgf (simétrico, 2 ruedas)
  - Si carro excéntrico (a e_min=1.16m del riel cercano):
    P_viga_cerca = 28500 * (S - e_min) / S = 28500 * 5.84/7 = 23777 kgf (2 ruedas) → 11889 kgf/rueda
    P_viga_lejos = 28500 * e_min / S = 28500 * 1.16/7 = 4723 kgf (2 ruedas) → 2361 kgf/rueda
```
Usar P_viga_cerca/2 = 11889 kgf como carga por rueda del carro sobre la viga más cargada.

### Cargas
```
P_s = 11889 kgf                              (servicio, 1 rueda carro sobre VP)
P_s_imp = P_s * (1 + C_IV) = 14861 kgf       (con impacto 25%)
P_u = 1.2*(W_puente/4) + 1.6*P_s_imp         (LRFD — separar CP y CV)
     CP_rueda = W_puente / 4 = 1375 kgf      (peso puente / 4 ruedas por viga... revisar)
```
Nota: el peso del puente (5500 kgf) se reparte en 4 apoyos (2 vigas × 2 testeras). Cada viga puente tiene peso propio como carga distribuida, y las cargas del carro son puntuales.

### Verificaciones
1. **Flexión eje fuerte** — M_u vs φMnx (con LTB si L_b = L)
2. **Corte** — V_u vs φVn (AISC G2.1)
3. **Flecha** — δ_max vs L/600 (CMAA Clase C)
4. **Fatiga** — ΔF vs F_sr (AISC App. 3, Cat. B, N=500000 ciclos)

### Iteración de perfiles
Probar: HEA 400, HEB 400, HEA 450, HEB 360. Presentar tabla comparativa.

---

## ARCHIVO: calc_viga_carrilera.py — Cálculo 2 (EL MÁS IMPORTANTE)

### Modelo
- Viga simplemente apoyada
- Dos escenarios de luz: L = 7.0 m (sin puntales) y L_ef = 5.0 m (con puntales de rodilla)
- 2 cargas puntuales verticales + 2 cargas puntuales horizontales, separadas a = 1.8 m
- Flexión biaxial: eje fuerte (vertical) + eje débil (lateral)

### Cargas de servicio (por rueda)
```python
P_max = 13263.57  # kgf - vertical, 1 rueda (dato fabricante/cálculo)
P_min = 3736.43   # kgf - vertical, 1 rueda

# Fuerza lateral por rueda (ASCE 7 / CMAA)
P_ts = C_FLa * (Q + W_carro) / 4   # = 0.20 * 28500 / 4 = 1425 kgf/rueda

# Fuerza longitudinal por rueda
P_ls = C_FLo * (P_max + P_min) * 2 / 4  # = 0.10 * 34000 / 4 = 850 kgf/rueda
# Alternativa más conservadora: C_FLo * (Q + W_carro + W_puente) / 4 = 0.10 * 34000 / 4 = 850

# Carga distribuida
w_D = w_perfil + w_riel + w_acces  # kgf/m (peso propio + riel + accesorios)
```

### Cargas últimas (LRFD)
```python
# Separar peso del puente grúa (CP de grúa) y carga izada (CV)
P_pg = W_puente / 4                           # kgf - peso puente por rueda (carga permanente de grúa)
P_gc = P_max - P_pg                            # kgf - componente variable por rueda

P_vu = (1 + C_IV) * (1.2 * P_pg + 1.6 * P_gc) # kgf - vertical última con impacto
P_tu = 1.6 * P_ts                              # kgf - lateral última
q_u  = 1.2 * w_D / 100                         # kgf/cm (convertir de kgf/m a kgf/cm)
```

### Momentos de diseño (Barré)
```python
# Posición crítica
x_crit = L/2 - a/4   # m

# Momento máximo por cargas puntuales (usar fórmula de Barré)
M_maxv = P_vu / (2*L_cm) * (L_cm - a_cm/2)**2     # kgf·cm — vertical
M_uy   = P_tu / (2*L_cm) * (L_cm - a_cm/2)**2     # kgf·cm — lateral

# Momento total
M_ux = M_maxv + q_u * L_cm**2 / 8                  # kgf·cm — total vertical
```

### VERIFICACIONES (TODAS requeridas, en este orden):

#### V1. Clasificación de sección (AISC B4)
```python
# Ala: λ_f = bf / (2·tf)  ≤  λ_pf = 0.38·√(E/Fy)  → Compacta
# Alma: λ_w = h / tw      ≤  λ_pw = 3.76·√(E/Fy)  → Compacta
# h = d - 2·(tf + r)  en mm
```

#### V2. Resistencia a flexión eje fuerte — LTB (AISC F2)
```python
# Lb = L (longitud no arriostrada, en cm)
# Lp = 1.76 · ry · √(E/Fy)                                      # AISC F2-5
# Lr = 1.95·rts·(E/(0.7Fy))·√(J·c/(Sx·ho) + √((J·c/(Sx·ho))² + 6.76·(0.7Fy/E)²))  # F2-6

# Mp = Zx · Fy                                                    # kgf·cm
# Mr = 0.7 · Sx · Fy                                             # kgf·cm

# Si Lb ≤ Lp:  Mnx = Mp
# Si Lp < Lb ≤ Lr:  Mnx = Cb·(Mp - (Mp-Mr)·(Lb-Lp)/(Lr-Lp))  ≤ Mp   # F2-2
# Si Lb > Lr:  Fcr = Cb·π²·E/(Lb/rts)²·√(1+0.078·J·c/(Sx·ho)·(Lb/rts)²)
#              Mnx = Sx·Fcr ≤ Mp                                  # F2-3, F2-4

# Cb = 1.0 (conservador)
# φ = 0.90
# φMnx = 0.90 · Mnx
```

#### V3. Resistencia a flexión eje débil (AISC F6)
```python
# La carga lateral se aplica en el ala superior.
# Usar módulo plástico del ala superior:
# Zt = bf² · tf / 4   (cm³, convertir bf y tf a cm)
# Mny = Zt · Fy       (kgf·cm)
# φMny = 0.90 · Mny
```

#### V4. Verificación flexión biaxial (AISC H1-1b)
```python
# ratio = M_ux / (φ·Mnx) + M_uy / (φ·Mny)  ≤  1.0
```

#### V5. Corte (AISC G2.1)
```python
# Aw = d · tw  (cm² — d y tw en cm)
# Kv = 5.0 (sin rigidizadores)
# Si h/tw ≤ 1.10·√(Kv·E/Fy):  Cv1 = 1.0
# Vn = 0.6 · Fy · Aw · Cv1
# φv = 1.00
# R_u = q_u·L/2 + P_vu·(2 - a/L)   (cortante de diseño, kgf)
# ratio_corte = R_u / (φv · Vn)  ≤  1.0
```

#### V6. Pandeo lateral del alma — Sidesway Web Buckling (AISC J10.4)
```python
# Solo aplica si el ala comprimida NO está arriostrada lateralmente
# λ1 = (h/tw)  — h y tw en mm
# λ2 = (Lb/bf) — Lb y bf en mm
# Si λ1/λ2 ≤ 1.7:
#   Cr = 6.62e6  kgf/cm²  (si M_ux < Sx·Fy)
#   Rn = Cr · tw³ · tf / h² · (0.4·(λ1/λ2)³)  — tw, tf, h en cm
# φ = 0.85 (AISC J10.4)
# Condición: φ·Rn ≥ P_vu
```

#### V7. Cedencia del alma bajo carga concentrada (AISC J10.2)
```python
# N = N1 + 2.5 · h_riel   (cm — longitud de apoyo de la carga)
# k = (tf + r) / 10        (cm)
# Rn1 = Fy · (tw/10) · (2.5·k + N)   (kgf)
# φ1 = 1.00
# Condición: P_vu / (φ1·Rn1) ≤ 1.0
```

#### V8. Aplastamiento del alma (AISC J10.3)
```python
# Si N/d ≤ 0.2:
#   Rn2 = 0.4 · tw² · (1 + 3·(N/d)·(tw/tf)^1.5) · √(E·Fy·tf/tw)
#   — tw, tf en cm;  E, Fy en kgf/cm²
# φ2 = 0.75
# Condición: P_vu / (φ2·Rn2) ≤ 1.0
```

#### V9. Deflexión vertical (ELS)
```python
# δv1 = deflection_two_loads(P_max, L_cm, a_cm, E, Ix)   # cargas de SERVICIO
# δv2 = deflection_distributed(w_D/100, L_cm, E, Ix)      # w en kgf/cm
# δv = δv1 + δv2
# δv_lim = L_cm / 600   (CMAA Clase C)
# ratio = δv / δv_lim  ≤  1.0
# También verificar δv ≤ 2.5 cm (absoluto)
```

#### V10. Deflexión horizontal (ELS)
```python
# δh = deflection_two_loads(P_ts, L_cm, a_cm, E, Iy)  # solo cargas laterales
# δh_lim = L_cm / 400
# ratio = δh / δh_lim  ≤  1.0
```

#### V11. Fatiga (AISC Appendix 3, Tabla A-3.1)
```python
# M_smax = max_moment_two_loads(P_max, L_cm, a_cm) + moment_distributed(w_D/100, L_cm)
# M_smin = moment_distributed(w_D/100, L_cm)   # grúa en otro tramo
# ΔM = M_smax - M_smin
# ΔF = ΔM / Sx                                  # kgf/cm²

# Categoría B: Cf = 120e8, Fth = 1125 kgf/cm² (110 MPa)
# Fsr = (Cf * 329 / N_ciclos) ** (1/3)           # kgf/cm²
# Si Fsr ≥ Fth → fatiga no gobierna
# ratio = ΔF / Fsr  ≤  1.0
```

### Iteración de perfiles
Ejecutar todas las verificaciones para: HEA 400, HEB 400, HEA 450, HEB 360.
Presentar tabla comparativa con todos los ratios.
Indicar cuál perfil cumple todo con menor peso.

---

## ARCHIVO: calc_columna.py — Cálculo 3

### Modelo
- Columna empotrada en base, articulada en cabeza (K = 2.0 para voladizo, o K = 1.2 si hay pórtico rígido con viga carrilera)
- Usar K = 1.2 inicialmente (con viga carrilera continua dando algo de restricción)

### Cargas
```python
# Axial: peso de 2 tramos tributarios de viga carrilera + reacciones grúa
# P_D = w_vc · (L1 + L2)/2 + w_riel · (L1+L2)/2 + w_acces · (L1+L2)/2 + w_col · H_col
# P_L = R_grua_max (reacción de viga carrilera bajo grúa, 2 ruedas por apoyo)

# Momento en cabeza: fuerza lateral × brazo
# Para dirección transversal:
# M_u_trans = P_tu * H_col  (la fuerza lateral de la grúa va directamente a flexión de columna)
# NOTA: si hay puntales de rodilla que conectan viga carrilera con columna,
#        el momento se redistribuye parcialmente. Sin análisis riguroso, usar M = F × H como conservador.

# Para dirección longitudinal:
# M_u_long = P_lu * H_col  (frenado longitudinal — absorbido por arriostramientos si existen)
```

### Verificaciones
1. **Pandeo por flexión AISC E3** — Fcr, Pn, φPn
2. **Flexión AISC F2** — Mnx, φMnx
3. **Interacción H1-1** — si Pu/(φPn) ≥ 0.2 usar H1-1a, sino H1-1b
4. **Deriva lateral** — δ = F·H³/(3EI) vs H/400

### Iteración
Probar: HEA 300, HEA 400, HEB 300, HEB 360, HEB 400.

---

## ARCHIVO: export_excel.py

Generar un archivo Excel con openpyxl que contenga las siguientes hojas:

### Hoja "INPUTS"
- Tabla formateada con todos los datos de entrada
- Encabezado: "MEMORIA DE CÁLCULO — PUENTE GRÚA 25 TON"
- Subtítulo: "Norma: ANSI/AISC 360-10 (LRFD) | CMAA #70 Clase C"
- Secciones: Datos de grúa, Estructura, Material, Factores CMAA

### Hoja "CALC_1_VP"
- Título: "CÁLCULO 1: VIGAS DEL PUENTE GRÚA"
- Todas las cargas intermedias con fórmula escrita en columna adjunta
- Tabla de verificaciones con columnas: Verificación | Demanda | Capacidad | Ratio | Estado

### Hoja "CALC_2_VC"
- Título: "CÁLCULO 2: VIGAS CARRILERAS"
- Ídem estructura: cargas → momentos → cada verificación con fórmula
- Tabla resumen al final

### Hoja "CALC_3_COL"
- Título: "CÁLCULO 3: COLUMNAS DEL PÓRTICO"
- Pandeo, flexión, interacción, deriva

### Hoja "RESUMEN"
- Tabla final con TODOS los ratios de los 3 cálculos
- Estado global: ✓ CUMPLE / ✗ NO CUMPLE
- Perfiles seleccionados finales

### Hoja "CARGAS_ROBOT"
- Tabla de cargas para introducir en modelo Robot
- Separadas en CP y CV
- Formato: caso | tipo | valor | unidad | punto_aplicación

### Formato Excel
- Fuente Arial 10pt
- Encabezados: negrita, fondo azul oscuro, texto blanco
- Datos de entrada: texto azul (inputs modificables)
- Resultados: texto negro
- NO CUMPLE: fondo rojo claro
- CUMPLE: fondo verde claro
- Bordes finos en tablas
- Ancho de columnas ajustado al contenido
- Congelar primera fila en cada hoja

---

## ARCHIVO: main.py

```python
# Ejecutor principal
# 1. Cargar inputs
# 2. Ejecutar calc_viga_puente para lista de perfiles candidatos
# 3. Ejecutar calc_viga_carrilera para lista de perfiles candidatos
#    - Con puntales (L=5m) y sin puntales (L=7m)
# 4. Ejecutar calc_columna para lista de perfiles candidatos
# 5. Imprimir resumen en consola (tabla formateada)
# 6. Exportar a Excel

# La salida en consola debe verse así:
"""
╔══════════════════════════════════════════════════════════════╗
║  PUENTE GRÚA 25 TON — RESUMEN DE VERIFICACIONES            ║
║  Norma: AISC 360-10 (LRFD) | CMAA Clase C | Acero A36      ║
╠══════════════════════════════════════════════════════════════╣

  CÁLCULO 1: VIGAS DEL PUENTE GRÚA
  ─────────────────────────────────
  Perfil: HEA 400 | L = 7.0 m
  
  Verificación                    Demanda    Capacidad   Ratio   Estado
  Flexión Mx (AISC F2)           XXXXX      XXXXX       0.XX    ✓/✗
  Cortante (AISC G2)             XXXXX      XXXXX       0.XX    ✓/✗
  Flecha L/600                   X.XX cm    X.XX cm     0.XX    ✓/✗
  Fatiga Cat.B                   XXX        XXX         0.XX    ✓/✗

  CÁLCULO 2: VIGAS CARRILERAS (con puntales, L_ef=5.0m)
  ─────────────────────────────────────────────────────
  Perfil: HEA 400 | L_ef = 5.0 m
  
  Verificación                    Demanda    Capacidad   Ratio   Estado
  Clasif. sección (B4)           X.XX       XX.XX       —       Compacta
  Flexión biaxial H1-1b          —          —           0.XX    ✓/✗
  LTB (F2)                       XXXXX      XXXXX       0.XX    ✓/✗
  Cortante (G2)                  XXXXX      XXXXX       0.XX    ✓/✗
  Sidesway buckling (J10.4)      XXXXX      XXXXX       0.XX    ✓/✗
  Cedencia alma (J10.2)          XXXXX      XXXXX       0.XX    ✓/✗
  Aplastamiento alma (J10.3)     XXXXX      XXXXX       0.XX    ✓/✗
  Flecha vertical L/600          X.XX       X.XX        0.XX    ✓/✗
  Flecha horizontal L/400        X.XX       X.XX        0.XX    ✓/✗
  Fatiga Cat.B                   XXX        XXX         0.XX    ✓/✗
  
  [Repetir para cada perfil candidato]

  CÁLCULO 3: COLUMNAS
  ────────────────────
  [Similar]

  TABLA COMPARATIVA DE PERFILES
  ─────────────────────────────
  Elemento     Perfil      Peso    Ratio_max   Estado
  VP           HEA 400     125     1.24        ✗
  VP           HEB 400     155     0.89        ✓  ← SELECCIONADO
  VC           HEA 400     125     0.87        ✓  ← SELECCIONADO
  COL          HEA 300      88     1.48        ✗
  COL          HEB 400     155     0.72        ✓  ← SELECCIONADO

  REACCIONES PARA MODELO ROBOT
  ────────────────────────────
  [Tabla de cargas CP/CV separadas]
"""
```

---

## REQUISITOS TÉCNICOS

1. **UNIDADES**: Todo el cálculo interno en kgf y cm. Convertir a m o mm solo para presentación.
2. **SIN DEPENDENCIAS EXTERNAS** excepto `openpyxl` para el Excel. Solo Python estándar + math.
3. **CADA FÓRMULA** debe tener un comentario con la referencia AISC (ej: `# AISC F2-2`).
4. **VALIDACIÓN CRUZADA**: Al final, verificar que P_max + P_min ≈ (Q+W_carro+W_puente)/4 (equilibrio global).
5. **ERRORES**: Si alguna verificación no se puede calcular (ej: perfil no soporta), imprimir WARNING, no crashear.
6. **RESULTADOS INTERMEDIOS**: Imprimir TODOS los valores intermedios (no solo el ratio final) para poder auditar.

## EJECUCIÓN

```bash
cd crane_design
python main.py
# Debe generar: crane_design_25ton.xlsx en el mismo directorio
```

---

## ADICIÓN CRÍTICA: DOS TIPOS DE SECCIÓN COMPUESTA

El programa debe evaluar AMBAS opciones de sección compuesta y compararlas:

### Opción (b): UPN completo acostado sobre ala superior
```
     ┌──────── d_UPN (horizontal) ────────┐
     │        alma UPN = superficie riel   │
     └──┐                              ┌──┘
   tf_U │ ← luz_int = d_UPN-2·tf_U → │ tf_U
        │   bf_UPN (profundidad vert.) │
        │  ┌─── bf_base ────┐          │
        └──┤  ala sup base  ├──────────┘
           ═══════════════════
```
- **Restricción**: luz_interior ≥ bf_base + 5mm (tolerancia fabricación)
- **Iy_comp** = Iy_base + Ix_UPN (el eje fuerte del UPN acostado se suma directo)
- **Superficie riel**: alma del UPN

### Opción (c): UPN cortado al medio, mitades soldadas a los lados del ala superior
```
        ala medio-U          ala medio-U
        ┌─────┐              ┌─────┐
   alma │     │ ala sup HEA  │     │ alma
   medio│     ├══════════════┤     │medio
   U    │     │              │     │U
        └─────┘              └─────┘
              │   alma HEA   │
              ═══════════════
              │ ala inf HEA  │
```
- **Sin restricción geométrica** — cualquier UPN con cualquier perfil base
- **Iy_comp** = Iy_base + 2 × (Iy_mitad + A_mitad × d²)
  donde d = bf_base/2 + e_y_UPN (distancia centroide media-U al eje Y)
- **Superficie riel**: ala superior del perfil base directamente

### Implementación en composite_section.py:

```python
def composite_option_b(base, upn):
    """
    Opción (b): UPN completo acostado sobre ala superior.
    El UPN está con alma horizontal (arriba) y alas hacia abajo.
    El ala del perfil base entra dentro del canal del UPN.
    """
    # Verificar compatibilidad
    luz_int = upn['d'] - 2 * upn['tf']  # mm
    holgura = luz_int - base['bf']       # mm
    if holgura < 5:
        return None  # no encaja
    
    A_comp = base['A'] + upn['A']
    
    # --- Iy compuesto (flexión horizontal) ---
    # El Ix del UPN (eje fuerte original) ahora es horizontal
    # Sección simétrica respecto al eje Y → suma directa
    Iy_comp = base['Iy'] + upn['Ix']
    
    # --- Ix compuesto (flexión vertical) ---
    # El UPN acostado tiene su Iy (eje débil) contribuyendo a Ix + A·d²
    # Centroide del UPN acostado está a ≈ d_base/2 + bf_upn/2 del CG base
    y_upn = base['d']/20 + upn['bf']/20/2   # cm desde CG base
    y_bar = upn['A'] * y_upn / A_comp         # cm desplazamiento del EN
    
    Ix_comp = (base['Ix'] + base['A'] * y_bar**2 
               + upn['Iy'] + upn['A'] * (y_upn - y_bar)**2)
    
    # Módulos resistentes
    y_sup = base['d']/20 + upn['bf']/10 - y_bar   # cm al extremo superior
    y_inf = base['d']/20 + y_bar                    # cm al extremo inferior
    Sx_sup = Ix_comp / y_sup
    Sx_inf = Ix_comp / y_inf
    Sx_comp = min(Sx_sup, Sx_inf)
    
    y_lat = max(base['bf']/20, upn['d']/20)
    Sy_comp = Iy_comp / y_lat
    
    w_comp = base['w'] + upn['w']
    
    return dict(
        tipo='(b) UPN completo acostado',
        base=base['name'], upn=upn['name'],
        holgura_mm=holgura,
        A=A_comp, w=w_comp,
        Ix=Ix_comp, Sx=Sx_comp, Sx_sup=Sx_sup, Sx_inf=Sx_inf,
        Iy=Iy_comp, Sy=Sy_comp,
        # Para verificaciones de alma, usar perfil base
        d=base['d'], bf=base['bf'], tw=base['tw'], tf=base['tf'], r=base['r'],
    )


def composite_option_c(base, upn, e_y_upn=None):
    """
    Opción (c): UPN cortado al medio, mitades soldadas a cada lado del ala superior.
    Cada media-U se suelda al borde exterior del ala superior del perfil base.
    Alma del medio-U vertical, ala del medio-U horizontal (hacia afuera).
    
    SIN restricción geométrica.
    
    Parámetros:
        e_y_upn: distancia del centroide del UPN al dorso del alma (cm).
                 Si no se da, se estima como bf_upn/3 (aprox para UPN).
    """
    if e_y_upn is None:
        e_y_upn = upn['bf'] / 30  # cm — estimación conservadora (bf en mm / 10 / 3)
    
    A_mitad = upn['A'] / 2          # cm² por media-U
    A_comp = base['A'] + upn['A']   # cm² total
    
    # --- Iy compuesto (flexión horizontal) — LA GANANCIA PRINCIPAL ---
    # Cada media-U está a una distancia del eje Y del HEA:
    # d_lat = bf_base/2 + e_y_UPN
    d_lat = base['bf'] / 20 + e_y_upn   # cm
    
    # Iy propio de cada media-U ≈ Iy_UPN / 2
    Iy_mitad = upn['Iy'] / 2             # cm⁴ (aprox)
    
    # Iy total = Iy_base + 2 × (Iy_mitad + A_mitad × d²)
    Iy_comp = base['Iy'] + 2 * (Iy_mitad + A_mitad * d_lat**2)
    
    # --- Ix compuesto (flexión vertical) ---
    # Cada media-U está al nivel del ala superior, a ≈ d_base/2 del CG base
    y_mitad = base['d'] / 20             # cm (aprox, mitades en ala superior)
    y_bar = upn['A'] * y_mitad / A_comp  # cm desplazamiento del EN
    
    # Ix propio de cada media-U con alma vertical ≈ Ix_UPN/4 (conservador)
    Ix_mitad = upn['Ix'] / 4             # cm⁴
    
    Ix_comp = (base['Ix'] + base['A'] * y_bar**2
               + 2 * (Ix_mitad + A_mitad * (y_mitad - y_bar)**2))
    
    # Módulos resistentes
    y_sup = base['d']/20 + y_bar          # cm — ala sup base (donde va el riel)
    y_inf = base['d']/20 + y_bar          # cm — ala inferior base
    # NOTA: en opción (c) el peralte total ≈ d_base (las mitades no sobresalen mucho arriba)
    # El extremo superior es el ala del HEA + algo del medio-U → ≈ d_base/2 + algo
    # Conservador: usar d_base/2 + tw_upn/2 como extremo superior
    y_sup = base['d']/20 - y_bar + upn['tw']/20  # cm (aprox)
    y_inf = base['d']/20 + y_bar                   # cm
    
    Sx_sup = Ix_comp / y_sup if y_sup > 0 else Ix_comp / (base['d']/20)
    Sx_inf = Ix_comp / y_inf
    Sx_comp = min(Sx_sup, Sx_inf)
    
    # Sy: el ancho total = bf_base + 2*bf_upn (las alas de los medios-U hacia afuera)
    ancho_total = base['bf']/10 + 2 * upn['bf']/10  # cm
    Sy_comp = Iy_comp / (ancho_total / 2)
    
    w_comp = base['w'] + upn['w']
    
    return dict(
        tipo='(c) UPN cortado (2 mitades)',
        base=base['name'], upn=upn['name'],
        holgura_mm=float('inf'),  # sin restricción
        A=A_comp, w=w_comp,
        Ix=Ix_comp, Sx=Sx_comp, Sx_sup=Sx_sup, Sx_inf=Sx_inf,
        Iy=Iy_comp, Sy=Sy_comp,
        d_lat=d_lat, ancho_total_cm=ancho_total,
        d=base['d'], bf=base['bf'], tw=base['tw'], tf=base['tf'], r=base['r'],
    )
```

### Iterador de secciones compuestas:
```python
def iterate_all_sections(base_profiles, upn_profiles, e_y_values=None):
    """
    Genera TODAS las configuraciones posibles:
    1. Cada perfil base SOLO (sin UPN)
    2. Cada perfil base + cada UPN en opción (b) (si encaja)
    3. Cada perfil base + cada UPN en opción (c) (siempre encaja)
    
    Retorna lista de dicts con propiedades, ordenada por peso ascendente.
    """
    configs = []
    
    # Valores de e_y por defecto para UPN estándar (cm, dato de tabla)
    default_ey = {'UPN 200': 2.01, 'UPN 220': 2.14, 'UPN 240': 2.23,
                  'UPN 260': 2.36, 'UPN 280': 2.53, 'UPN 300': 2.70}
    
    for base in base_profiles:
        # Config 1: perfil solo
        configs.append(dict(
            tipo='Perfil simple',
            base=base['name'], upn='—',
            A=base['A'], w=base['w'],
            Ix=base['Ix'], Sx=base['Sx'],
            Iy=base['Iy'], Sy=base['Sy'],
            d=base['d'], bf=base['bf'], tw=base['tw'], tf=base['tf'], r=base['r'],
        ))
        
        for upn in upn_profiles:
            ey = (e_y_values or default_ey).get(upn['name'], upn['bf']/30)
            
            # Config 2: opción (b)
            result_b = composite_option_b(base, upn)
            if result_b:
                configs.append(result_b)
            
            # Config 3: opción (c) — siempre posible
            result_c = composite_option_c(base, upn, ey)
            configs.append(result_c)
    
    # Ordenar por peso
    configs.sort(key=lambda c: c['w'])
    return configs
```

### Nota sobre e_y (excentricidad del centroide del UPN):

Los valores de e_y (distancia del centroide del UPN al dorso del alma, en cm) 
son datos tabulados. Para UPN europeos típicos:
```
UPN 200: e_y = 2.01 cm
UPN 220: e_y = 2.14 cm  
UPN 240: e_y = 2.23 cm
UPN 260: e_y = 2.36 cm
UPN 280: e_y = 2.53 cm
UPN 300: e_y = 2.70 cm
```
Si no se tiene el dato exacto, usar e_y ≈ bf_UPN / 3.7 como aproximación.

---

## RESUMEN DE CAMBIOS AL PROMPT ORIGINAL

El programa ahora debe:

1. **Evaluar 3 tipos de sección** para vigas carrileras:
   - Perfil simple (HEA, HEB, IPE)
   - Opción (b): perfil + UPN entero acostado (con verificación geométrica)
   - Opción (c): perfil + UPN cortado al medio (sin restricción geométrica)

2. **Resolver viga continua de 2 vanos** (5m + 7m = 12m comercial):
   - Método de los tres momentos con cargas móviles
   - Envolvente de momentos positivos y negativos
   - Verificar LTB en zona de momento negativo (ala inferior comprimida)

3. **Iterar orientación de columnas**: eje fuerte transversal vs longitudinal

4. **Generar tabla comparativa** de TODAS las configuraciones evaluadas,
   ordenadas por peso, mostrando todos los ratios de verificación.

