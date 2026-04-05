# ============================================================
# CARGAS PARA ROBOT STRUCTURAL ANALYSIS
# Cargas móviles por rueda en cada dirección (Fz, Fy, Fx)
# para introducir en modelos de Robot y comparar con cálculo manual
#
# Convención de signos (Sistema Global Robot):
#   X: dirección longitudinal del puente (dirección de avance del carro)
#   Y: dirección lateral (transversal al puente)
#   Z: vertical ascendente
#
# Cargas de SERVICIO (sin mayorar) — usar en Robot con combinaciones propias
# Cargas MAYORADAS LRFD — usar para comparación directa con cálculo AISC
# ============================================================

import math
from inputs import CRANE, STRUCTURE, STEEL_A36, CMAA_C, WHEEL_LOADS, RAIL


def calc_cargas_robot(paso_m=0.25):
    """
    Calcula cargas móviles para Robot Structural Analysis.

    Genera tablas de posición-carga para:
    - Viga carrilera (runway beam): puente grúa avanzando vano a vano
    - Viga puente (bridge girder): carro (trolley) recorriendo el puente

    Args:
        paso_m: incremento de posición en metros (default 0.25m)

    Returns:
        dict con cargas de servicio, mayoradas y tablas de movimiento
    """
    Q       = CRANE["Q"]          # 25000 kgf
    W_carro = CRANE["W_carro"]    # 3500 kgf
    W_puente= CRANE["W_puente"]   # 5500 kgf
    S       = CRANE["S_grua"]     # 7.0 m
    e_min   = CRANE["e_min"]      # 1.16 m
    a_rueda = CRANE["a_rueda"]    # 1.8 m  — wheelbase testera sobre riel carrilera
    a_carro = CRANE.get("a_carro", 1.2)  # m — wheelbase carro sobre viga puente

    C_IV  = CMAA_C["C_IV"]    # 0.25
    C_FLa = CMAA_C["C_FLa"]  # 0.20
    C_FLo = CMAA_C["C_FLo"]  # 0.10

    L_vano = STRUCTURE["L_vano_tipo"]   # 7.0 m

    P_max = WHEEL_LOADS["P_max"]   # 13263.57 kgf — riel cercano, servicio
    P_min = WHEEL_LOADS["P_min"]   #  3736.43 kgf — riel lejano, servicio
    P_sed = WHEEL_LOADS.get("P_sed", W_puente / 4)   # puente sin carga izada

    # ================================================================
    # 1. CARGAS DE SERVICIO POR RUEDA (sin majorar, para Robot)
    # ================================================================

    # --- Vertical (Fz) — Viga Carrilera ---
    # Riel cercano: P_max / rueda (carro a e_min del riel)
    # Riel lejano:  P_min / rueda
    # Puente vacío: P_sed / rueda = W_puente/4

    # --- Lateral (Fy) — CMAA §3.2 ---
    # Fuerza lateral = C_FLa × (Q + W_carro), distribuida a 4 ruedas
    P_ts = C_FLa * (Q + W_carro) / 4   # kgf/rueda

    # --- Longitudinal / frenado (Fx) — CMAA §3.3 ---
    # Fuerza de frenado total = C_FLo × (Q + W_carro + W_puente) ≈ C_FLo × carga total
    # Se aplica al camión conductor (truck activo, 2 ruedas: una por riel)
    # Total frenado = C_FLo × (P_max + P_min) × 2 ruedas del truck activo
    # Por rueda del truck activo:
    F_frenado_total = C_FLo * (P_max + P_min) * 2   # kgf — total en 2 ruedas
    P_lon = F_frenado_total / 2                       # kgf/rueda (truck activo)

    # ================================================================
    # 2. CARGAS MAYORADAS LRFD POR RUEDA (para verificación)
    # ================================================================

    # Viga Carrilera — separar CP (bridge weight) de CV (crane load)
    P_pg = W_puente / 4                    # kgf — componente permanente/rueda
    P_gc_near = P_max - P_pg              # kgf — componente variable riel cercano
    P_gc_far  = max(P_min - P_pg, 0)     # kgf — componente variable riel lejano

    P_vu_near  = (1 + C_IV) * (1.2 * P_pg + 1.6 * P_gc_near)  # kgf — LRFD cercano
    P_vu_far   = (1 + C_IV) * (1.2 * P_pg + 1.6 * P_gc_far)   # kgf — LRFD lejano
    P_vu_empty = 1.2 * P_sed                                    # kgf — puente vacío
    P_tu       = 1.6 * P_ts                                     # kgf — lateral LRFD
    P_xu       = 1.6 * P_lon                                    # kgf — frenado LRFD

    # Viga Puente — carga del carro (toda variable, separada por peso/útil)
    P_vp_near = (Q + W_carro) * (S - e_min) / (S * 2)   # kgf/rueda — viga cercana
    P_vp_far  = (Q + W_carro) * e_min       / (S * 2)   # kgf/rueda — viga lejana
    P_vp_ts   = C_FLa * (Q + W_carro) / 4               # kgf/rueda — lateral VP

    # LRFD VP: descomponer W_carro (muerto) y Q (vivo) proporcionalmente
    frac_dead = W_carro / (Q + W_carro)
    frac_live = Q       / (Q + W_carro)
    P_vp_vu_near = (1 + C_IV) * (1.2 * P_vp_near * frac_dead + 1.6 * P_vp_near * frac_live)
    P_vp_vu_far  = (1 + C_IV) * (1.2 * P_vp_far  * frac_dead + 1.6 * P_vp_far  * frac_live)
    P_vp_tu      = 1.6 * P_vp_ts

    # ================================================================
    # 3. TABLAS DE CARGAS MÓVILES
    # ================================================================
    vc_table  = _tabla_vc(P_max, P_min, P_ts, P_lon,
                           P_vu_near, P_vu_far, P_tu, P_xu,
                           L_vano, a_rueda, paso_m)

    vp_table  = _tabla_vp(P_vp_near, P_vp_far, P_vp_ts,
                           P_vp_vu_near, P_vp_vu_far, P_vp_tu,
                           S, a_carro, paso_m)

    vc_envelope = _envolvente_reacciones_vc(P_max, P_min, L_vano, a_rueda, paso_m)
    vp_envelope = _envolvente_reacciones_vp(P_vp_near, P_vp_far, S, a_carro, paso_m)

    return {
        # ---- Parámetros ----
        'a_rueda_m':   a_rueda,
        'a_carro_m':   a_carro,
        'L_vano_m':    L_vano,
        'S_m':         S,
        'paso_m':      paso_m,

        # ---- Servicio por rueda — Viga Carrilera ----
        'vc_Fz_near':    P_max,   # kgf — vertical riel cercano
        'vc_Fz_far':     P_min,   # kgf — vertical riel lejano
        'vc_Fz_empty':   P_sed,   # kgf — puente vacío
        'vc_Fy':         P_ts,    # kgf — lateral
        'vc_Fx':         P_lon,   # kgf — frenado (truck activo)

        # ---- LRFD por rueda — Viga Carrilera ----
        'vc_Fzu_near':   P_vu_near,
        'vc_Fzu_far':    P_vu_far,
        'vc_Fzu_empty':  P_vu_empty,
        'vc_Fyu':        P_tu,
        'vc_Fxu':        P_xu,

        # ---- Servicio por rueda — Viga Puente ----
        'vp_Fz_near':    P_vp_near,  # kgf — viga cercana
        'vp_Fz_far':     P_vp_far,   # kgf — viga lejana
        'vp_Fy':         P_vp_ts,    # kgf — lateral sobre viga puente

        # ---- LRFD por rueda — Viga Puente ----
        'vp_Fzu_near':   P_vp_vu_near,
        'vp_Fzu_far':    P_vp_vu_far,
        'vp_Fyu':        P_vp_tu,

        # ---- Tablas posición × carga ----
        'vc_table':      vc_table,     # Viga Carrilera: posición carro
        'vp_table':      vp_table,     # Viga Puente:    posición trolley
        'vc_envelope':   vc_envelope,  # Envolvente reacciones VC
        'vp_envelope':   vp_envelope,  # Envolvente reacciones VP
    }


# ----------------------------------------------------------------
# TABLA DE CARGAS MÓVILES — VIGA CARRILERA
# ----------------------------------------------------------------
def _tabla_vc(P_near, P_far, P_ts, P_lon,
              P_vu_near, P_vu_far, P_tu, P_xu,
              L, a, paso):
    """
    Genera tabla posición × carga para la viga carrilera.

    Convención de posición:
      x_r1 = posición de la RUEDA DELANTERA (wheel 1) contada desde el apoyo izquierdo
      x_r2 = x_r1 - a_rueda  (rueda trasera, a metros detrás)

    Las ruedas están en el vano cuando x ∈ [0, L].
    La tabla cubre desde que la rueda trasera entra hasta que la delantera sale.

    Fuerzas:
      Fz_near: vertical riel cercano (servicio, positiva = hacia abajo en estructura)
      Fz_far:  vertical riel lejano  (servicio)
      Fy:      lateral (servicio, dirección horizontal perpendicular al puente)
      Fx:      frenado (servicio, longitudinal, solo truck activo = ruedas de un truck)
      *u:      equivalente mayorado LRFD
    """
    rows = []
    x = round(-a, 6)   # empieza antes de que la rueda trasera entre
    while x <= L + paso / 2:
        x1 = x          # rueda delantera
        x2 = x - a      # rueda trasera (a metros detrás de x1)

        # Bug fix: en realidad queremos que x1 sea el que entra primero
        # Redefinir: x1 es la rueda que entra primero (menor x cuando x > 0)
        # La rueda delantera entra primero al vano → x_del = x, x_tras = x - a
        # Pero convenio físico: cuando x=0 la delantera está en el apoyo izq,
        # la trasera en x = -a (fuera del vano).
        # Cuando x=a: delantera en x=a, trasera en 0 → ambas en el vano.
        # El máximo es cuando x=L (delantera en apoyo der), trasera en L-a.

        w1_in = 0 <= x1 <= L
        w2_in = 0 <= x2 <= L

        if w1_in or w2_in:
            # Frenado: solo el truck activo (aquí asumimos que es el truck de la rueda 1)
            Fx_r1 = P_lon if w1_in else 0
            Fx_r2 = 0     # truck trasero no activo para frenado

            rows.append({
                'x_paso_m':   round(x, 3),
                # Posiciones en el vano (None = fuera del vano)
                'x_r1_m':     round(x1, 3) if w1_in else None,
                'x_r2_m':     round(x2, 3) if w2_in else None,
                # -- Servicio --
                'Fz_near_r1': round(P_near, 1) if w1_in else 0,
                'Fz_near_r2': round(P_near, 1) if w2_in else 0,
                'Fz_far_r1':  round(P_far,  1) if w1_in else 0,
                'Fz_far_r2':  round(P_far,  1) if w2_in else 0,
                'Fy_r1':      round(P_ts,   1) if w1_in else 0,
                'Fy_r2':      round(P_ts,   1) if w2_in else 0,
                'Fx_r1':      round(Fx_r1,  1),
                'Fx_r2':      round(Fx_r2,  1),
                # -- LRFD mayorado --
                'Fzu_near_r1': round(P_vu_near, 1) if w1_in else 0,
                'Fzu_near_r2': round(P_vu_near, 1) if w2_in else 0,
                'Fzu_far_r1':  round(P_vu_far,  1) if w1_in else 0,
                'Fzu_far_r2':  round(P_vu_far,  1) if w2_in else 0,
                'Fyu_r1':      round(P_tu, 1) if w1_in else 0,
                'Fyu_r2':      round(P_tu, 1) if w2_in else 0,
                'Fxu_r1':      round(1.6 * Fx_r1, 1),
                'Fxu_r2':      0,
            })
        x = round(x + paso, 6)
    return rows


# ----------------------------------------------------------------
# TABLA DE CARGAS MÓVILES — VIGA PUENTE
# ----------------------------------------------------------------
def _tabla_vp(P_near, P_far, P_ts,
              P_vu_near, P_vu_far, P_tu,
              S, a, paso):
    """
    Genera tabla posición × carga para la viga puente (bridge girder).

    El carro (trolley) se mueve de y=0 a y=S (span del puente).
    Dos ruedas del carro sobre la viga cercana, separadas por 'a_carro'.
    La viga lejana recibe la otra mitad del par.

    Fuerzas en viga cercana (near girder):
      Fz_near: vertical sobre viga cercana
      Fy:      lateral (carro empuja horizontalmente sobre la viga)
    """
    rows = []
    y = round(-a, 6)
    while y <= S + paso / 2:
        y1 = y        # rueda delantera del carro
        y2 = y - a    # rueda trasera del carro

        w1_in = 0 <= y1 <= S
        w2_in = 0 <= y2 <= S

        if w1_in or w2_in:
            rows.append({
                'y_paso_m':   round(y, 3),
                'y_r1_m':     round(y1, 3) if w1_in else None,
                'y_r2_m':     round(y2, 3) if w2_in else None,
                # -- Servicio --
                'Fz_near_r1': round(P_near, 1) if w1_in else 0,
                'Fz_near_r2': round(P_near, 1) if w2_in else 0,
                'Fz_far_r1':  round(P_far,  1) if w1_in else 0,
                'Fz_far_r2':  round(P_far,  1) if w2_in else 0,
                'Fy_r1':      round(P_ts,   1) if w1_in else 0,
                'Fy_r2':      round(P_ts,   1) if w2_in else 0,
                # -- LRFD --
                'Fzu_near_r1': round(P_vu_near, 1) if w1_in else 0,
                'Fzu_near_r2': round(P_vu_near, 1) if w2_in else 0,
                'Fzu_far_r1':  round(P_vu_far,  1) if w1_in else 0,
                'Fzu_far_r2':  round(P_vu_far,  1) if w2_in else 0,
                'Fyu_r1':      round(P_tu, 1) if w1_in else 0,
                'Fyu_r2':      round(P_tu, 1) if w2_in else 0,
            })
        y = round(y + paso, 6)
    return rows


# ----------------------------------------------------------------
# ENVOLVENTE DE REACCIONES — VIGA CARRILERA
# ----------------------------------------------------------------
def _envolvente_reacciones_vc(P_near, P_far, L, a, paso):
    """
    Reacciones en apoyos A (izq) y B (der) para cada posición del puente.
    Viga isostática simplemente apoyada, dos cargas móviles.
    Se incluyen posiciones críticas analíticas (x=0, x=a, x=L-a, x=L).
    """
    # Posiciones de la rejilla regular + posiciones críticas de Barré
    posiciones = set()
    x = round(-a, 6)
    while x <= L + a + paso / 2:
        posiciones.add(round(x, 6))
        x = round(x + paso, 6)
    # Agregar posiciones críticas exactas (para capturar máximos analíticos)
    for xc in [0.0, a, L - a, L]:
        posiciones.add(round(xc, 6))

    rows = []
    for x in sorted(posiciones):
        if x < -a - paso or x > L + a + paso:
            continue
        x1 = x
        x2 = x - a

        RA_n = RA_f = RB_n = RB_f = 0.0

        if 0 <= x1 <= L:
            RA_n += P_near * (L - x1) / L
            RB_n += P_near * x1 / L
            RA_f += P_far  * (L - x1) / L
            RB_f += P_far  * x1 / L

        if 0 <= x2 <= L:
            RA_n += P_near * (L - x2) / L
            RB_n += P_near * x2 / L
            RA_f += P_far  * (L - x2) / L
            RB_f += P_far  * x2 / L

        if RA_n > 0 or RB_n > 0:
            rows.append({
                'x_paso_m':  round(x, 3),
                'RA_near':   round(RA_n, 1),
                'RB_near':   round(RB_n, 1),
                'RA_far':    round(RA_f, 1),
                'RB_far':    round(RB_f, 1),
            })
    return rows


# ----------------------------------------------------------------
# ENVOLVENTE DE REACCIONES — VIGA PUENTE
# ----------------------------------------------------------------
def _envolvente_reacciones_vp(P_near, P_far, S, a, paso):
    """Reacciones en extremos del puente para cada posición del carro."""
    rows = []
    y = round(-a, 6)
    while y <= S + paso / 2:
        y1 = y
        y2 = y - a

        RA_n = RA_f = RB_n = RB_f = 0.0

        if 0 <= y1 <= S:
            RA_n += P_near * (S - y1) / S
            RB_n += P_near * y1 / S
            RA_f += P_far  * (S - y1) / S
            RB_f += P_far  * y1 / S

        if 0 <= y2 <= S:
            RA_n += P_near * (S - y2) / S
            RB_n += P_near * y2 / S
            RA_f += P_far  * (S - y2) / S
            RB_f += P_far  * y2 / S

        if RA_n > 0 or RB_n > 0:
            rows.append({
                'y_paso_m': round(y, 3),
                'RA_near':  round(RA_n, 1),
                'RB_near':  round(RB_n, 1),
                'RA_far':   round(RA_f, 1),
                'RB_far':   round(RB_f, 1),
            })
        y = round(y + paso, 6)
    return rows


# ----------------------------------------------------------------
# RESUMEN DE MÁXIMOS (para verificación rápida)
# ----------------------------------------------------------------
def resumen_maximos(data):
    """
    Extrae los máximos de la tabla de envolvente VC para verificación.
    Incluye tanto el máximo de la tabla como el valor analítico de Barré.
    """
    env = data['vc_envelope']
    if not env:
        return {}

    RA_near_max = max(r['RA_near'] for r in env)
    RB_near_max = max(r['RB_near'] for r in env)
    RA_far_max  = max(r['RA_far']  for r in env)
    RB_far_max  = max(r['RB_far']  for r in env)

    # Valor analítico de Barré (máximo exacto, posición x1=a → wheel 2 at support)
    P_near = data['vc_Fz_near']
    P_far  = data['vc_Fz_far']
    a = data['a_rueda_m']
    L = data['L_vano_m']
    R_barre_near = P_near * (2 - a / L)   # kgf — CMAA formula
    R_barre_far  = P_far  * (2 - a / L)

    return {
        'RA_near_max':    RA_near_max,
        'RB_near_max':    RB_near_max,
        'RA_far_max':     RA_far_max,
        'RB_far_max':     RB_far_max,
        'R_near_max':     max(RA_near_max, RB_near_max),
        'R_far_max':      max(RA_far_max,  RB_far_max),
        'R_barre_near':   R_barre_near,    # analítico exacto (Barré)
        'R_barre_far':    R_barre_far,
    }
