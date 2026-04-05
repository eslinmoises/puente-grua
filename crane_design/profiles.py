# ============================================================
# BASE DE DATOS DE PERFILES DE ACERO EUROPEOS
# Series: HEA, HEB, IPE
# Unidades: mm para dimensiones, cm² para A, cm⁴ para I, cm³ para S y Z
# ============================================================

# Perfiles HEA
HEA_PROFILES = [
    {
        "nombre": "HEA 300", "serie": "HEA",
        "d": 290, "bf": 300, "tw": 8.5, "tf": 14, "r": 27,
        "A": 112.5, "w": 88.3,
        "Ix": 18260, "Sx": 1260, "Zx": 1411,
        "Iy": 6310, "Sy": 421, "Zy": 631,
    },
    {
        "nombre": "HEA 320", "serie": "HEA",
        "d": 310, "bf": 300, "tw": 9, "tf": 15.5, "r": 27,
        "A": 124, "w": 97.6,
        "Ix": 22930, "Sx": 1480, "Zx": 1658,
        "Iy": 6990, "Sy": 466, "Zy": 699,
    },
    {
        "nombre": "HEA 340", "serie": "HEA",
        "d": 330, "bf": 300, "tw": 9.5, "tf": 16.5, "r": 27,
        "A": 133, "w": 105,
        "Ix": 27690, "Sx": 1680, "Zx": 1882,
        "Iy": 7440, "Sy": 496, "Zy": 744,
    },
    {
        "nombre": "HEA 360", "serie": "HEA",
        "d": 350, "bf": 300, "tw": 10, "tf": 17.5, "r": 27,
        "A": 143, "w": 112,
        "Ix": 33090, "Sx": 1890, "Zx": 2125,
        "Iy": 7890, "Sy": 526, "Zy": 789,
    },
    {
        "nombre": "HEA 400", "serie": "HEA",
        "d": 390, "bf": 300, "tw": 11, "tf": 19, "r": 27,
        "A": 159, "w": 125,
        "Ix": 45070, "Sx": 2311, "Zx": 2590,
        "Iy": 8560, "Sy": 571, "Zy": 856,
    },
    {
        "nombre": "HEA 450", "serie": "HEA",
        "d": 440, "bf": 300, "tw": 11.5, "tf": 21, "r": 27,
        "A": 178, "w": 140,
        "Ix": 63720, "Sx": 2900, "Zx": 3248,
        "Iy": 9470, "Sy": 631, "Zy": 947,
    },
    {
        "nombre": "HEA 500", "serie": "HEA",
        "d": 490, "bf": 300, "tw": 12, "tf": 23, "r": 27,
        "A": 198, "w": 155,
        "Ix": 86970, "Sx": 3550, "Zx": 3976,
        "Iy": 10370, "Sy": 691, "Zy": 1037,
    },
]

# Perfiles HEB
HEB_PROFILES = [
    {
        "nombre": "HEB 300", "serie": "HEB",
        "d": 300, "bf": 300, "tw": 11, "tf": 19, "r": 27,
        "A": 149.1, "w": 117,
        "Ix": 25170, "Sx": 1678, "Zx": 1880,
        "Iy": 8563, "Sy": 571, "Zy": 856,
    },
    {
        "nombre": "HEB 320", "serie": "HEB",
        "d": 320, "bf": 300, "tw": 11.5, "tf": 20.5, "r": 27,
        "A": 161.3, "w": 126,
        "Ix": 30820, "Sx": 1926, "Zx": 2165,
        "Iy": 9239, "Sy": 616, "Zy": 924,
    },
    {
        "nombre": "HEB 340", "serie": "HEB",
        "d": 340, "bf": 300, "tw": 12, "tf": 21.5, "r": 27,
        "A": 170.9, "w": 134,
        "Ix": 36660, "Sx": 2156, "Zx": 2420,
        "Iy": 9690, "Sy": 646, "Zy": 969,
    },
    {
        "nombre": "HEB 360", "serie": "HEB",
        "d": 360, "bf": 300, "tw": 12.5, "tf": 22.5, "r": 27,
        "A": 180.6, "w": 142,
        "Ix": 43190, "Sx": 2400, "Zx": 2700,
        "Iy": 10140, "Sy": 676, "Zy": 1014,
    },
    {
        "nombre": "HEB 400", "serie": "HEB",
        "d": 400, "bf": 300, "tw": 13.5, "tf": 24, "r": 27,
        "A": 197.8, "w": 155,
        "Ix": 57680, "Sx": 2884, "Zx": 3246,
        "Iy": 10820, "Sy": 721, "Zy": 1082,
    },
    {
        "nombre": "HEB 450", "serie": "HEB",
        "d": 450, "bf": 300, "tw": 14, "tf": 26, "r": 27,
        "A": 218, "w": 171,
        "Ix": 79890, "Sx": 3551, "Zx": 3990,
        "Iy": 11720, "Sy": 781, "Zy": 1172,
    },
    {
        "nombre": "HEB 500", "serie": "HEB",
        "d": 500, "bf": 300, "tw": 14.5, "tf": 28, "r": 27,
        "A": 238.6, "w": 187,
        "Ix": 107200, "Sx": 4287, "Zx": 4820,
        "Iy": 12620, "Sy": 842, "Zy": 1262,
    },
]

# Perfiles IPE
IPE_PROFILES = [
    {
        "nombre": "IPE 300", "serie": "IPE",
        "d": 300, "bf": 150, "tw": 7.1, "tf": 10.7, "r": 15,
        "A": 53.8, "w": 42.2,
        "Ix": 8356, "Sx": 557, "Zx": 628,
        "Iy": 604, "Sy": 80.5, "Zy": 121,
    },
    {
        "nombre": "IPE 330", "serie": "IPE",
        "d": 330, "bf": 160, "tw": 7.5, "tf": 11.5, "r": 18,
        "A": 62.6, "w": 49.1,
        "Ix": 11770, "Sx": 713, "Zx": 804,
        "Iy": 788, "Sy": 98.5, "Zy": 148,
    },
    {
        "nombre": "IPE 360", "serie": "IPE",
        "d": 360, "bf": 170, "tw": 8, "tf": 12.7, "r": 18,
        "A": 72.7, "w": 57.1,
        "Ix": 16270, "Sx": 904, "Zx": 1019,
        "Iy": 1040, "Sy": 122, "Zy": 184,
    },
    {
        "nombre": "IPE 400", "serie": "IPE",
        "d": 400, "bf": 180, "tw": 8.6, "tf": 13.5, "r": 21,
        "A": 84.5, "w": 66.3,
        "Ix": 23130, "Sx": 1156, "Zx": 1307,
        "Iy": 1318, "Sy": 146, "Zy": 219,
    },
    {
        "nombre": "IPE 450", "serie": "IPE",
        "d": 450, "bf": 190, "tw": 9.4, "tf": 14.6, "r": 21,
        "A": 98.8, "w": 77.6,
        "Ix": 33740, "Sx": 1500, "Zx": 1694,
        "Iy": 1676, "Sy": 176, "Zy": 264,
    },
    {
        "nombre": "IPE 500", "serie": "IPE",
        "d": 500, "bf": 200, "tw": 10.2, "tf": 16, "r": 21,
        "A": 116, "w": 91,
        "Ix": 48200, "Sx": 1928, "Zx": 2198,
        "Iy": 2142, "Sy": 214, "Zy": 321,
    },
]

# Perfiles UPN (para secciones compuestas)
UPN_PROFILES = [
    {
        "nombre": "UPN 200", "serie": "UPN",
        "d": 200, "bf": 75, "tw": 8.5, "tf": 11.5, "r": 11,
        "A": 27.5, "w": 21.6,
        "Ix": 604, "Sx": 60.4, "Zx": 76.4,
        "Iy": 173, "Sy": 31.4, "Zy": 55.9,
    },
    {
        "nombre": "UPN 220", "serie": "UPN",
        "d": 220, "bf": 80, "tw": 9, "tf": 12.5, "r": 12,
        "A": 31.4, "w": 24.6,
        "Ix": 934, "Sx": 84.9, "Zx": 108.0,
        "Iy": 246, "Sy": 42.2, "Zy": 72.8,
    },
    {
        "nombre": "UPN 240", "serie": "UPN",
        "d": 240, "bf": 85, "tw": 9.5, "tf": 13.0, "r": 13,
        "A": 34.8, "w": 27.3,
        "Ix": 1350, "Sx": 112.5, "Zx": 144.0,
        "Iy": 329, "Sy": 53.4, "Zy": 91.0,
    },
    {
        "nombre": "UPN 260", "serie": "UPN",
        "d": 260, "bf": 90, "tw": 10, "tf": 14.0, "r": 14,
        "A": 37.9, "w": 29.7,
        "Ix": 1900, "Sx": 146.0, "Zx": 188.0,
        "Iy": 427, "Sy": 66.2, "Zy": 112.0,
    },
    {
        "nombre": "UPN 280", "serie": "UPN",
        "d": 280, "bf": 95, "tw": 10.5, "tf": 15.0, "r": 15,
        "A": 41.8, "w": 32.8,
        "Ix": 2620, "Sx": 187.0, "Zx": 242.0,
        "Iy": 547, "Sy": 81.7, "Zy": 137.0,
    },
    {
        "nombre": "UPN 300", "serie": "UPN",
        "d": 300, "bf": 100, "tw": 11, "tf": 16.0, "r": 16,
        "A": 45.8, "w": 36.0,
        "Ix": 3490, "Sx": 232.0, "Zx": 304.0,
        "Iy": 684, "Sy": 98.0, "Zy": 161.0,
    },
]

# Catálogo completo
ALL_PROFILES = HEA_PROFILES + HEB_PROFILES + IPE_PROFILES + UPN_PROFILES

# ============================================================
# PROPIEDADES DERIVADAS
# ============================================================

def derived_props(p, Fy, E):
    """
    Calcula propiedades derivadas de un perfil p.

    Args:
        p: dict con d, bf, tw, tf, r, A, Ix, Iy, Sx, Sy (mm y cm según corresponda)
        Fy: esfuerzo de fluencia en kgf/cm²
        E: módulo de elasticidad en kgf/cm²

    Returns:
        dict con propiedades derivadas
    """
    d, bf, tw, tf, r = p['d'], p['bf'], p['tw'], p['tf'], p['r']  # todo en mm

    # Convertir a cm para cálculos
    d_cm = d / 10
    bf_cm = bf / 10
    tw_cm = tw / 10
    tf_cm = tf / 10
    r_cm = r / 10

    k = tf + r                          # mm - distancia del extremo del ala al alma
    h = d - 2 * k                        # mm - altura libre del alma
    ho = d - tf                          # mm - distancia entre centroides de alas

    # Radios de giro
    rx = (p['Ix'] / p['A'])**0.5        # cm
    ry = (p['Iy'] / p['A'])**0.5        # cm

    # Módulos plásticos (si no están en tabla, estimar)
    Zx = p.get('Zx', 1.12 * p['Sx'])    # cm³
    Zy = p.get('Zy', bf_cm * tf_cm**2 / 4 * 2)  # cm³ - Zy = bf²·tf/4 por ala

    # J - constante de torsión de St. Venant (cm⁴)
    # J ≈ (2·bf·tf³ + (d-2tf)·tw³) / 3   — todo en cm
    J = (2 * bf_cm * tf_cm**3 + (d_cm - 2 * tf_cm) * tw_cm**3) / 3

    # Cw - constante de alabeo (cm⁶)
    ho_cm = ho / 10
    Cw = tf_cm * ho_cm**2 * bf_cm**3 / 24

    # Parámetros de pandeo lateral (AISC F2)
    Sx = p['Sx']  # cm³
    # rts = √(√(Iy·Cw)/Sx)  — AISC F2
    rts = ((p['Iy'] * Cw)**0.5 / Sx)**0.5  # cm

    c = 1.0  # factor de modo de pandeo, 1.0 para perfiles doblemente simétricos

    # Longitudes de pandeo lateral (cm) — AISC F2-5 y F2-6
    Lp = 1.76 * ry * (E / Fy)**0.5  # cm — AISC F2-5

    # AISC F2-6
    term1 = J * c / (Sx * ho_cm)
    Lr = 1.95 * rts * (E / (0.7 * Fy)) * (
        term1 + (term1**2 + 6.76 * (0.7 * Fy / E)**2)**0.5)**0.5  # cm

    return {
        'k': k, 'h': h, 'ho': ho,    # mm
        'rx': rx, 'ry': ry,          # cm
        'Zx': Zx, 'Zy': Zy,          # cm³
        'J': J, 'Cw': Cw,            # cm⁴, cm⁶
        'rts': rts, 'c': c,          # cm, —
        'Lp': Lp, 'Lr': Lr,          # cm
    }


# ============================================================
# FUNCIONES DE BÚSQUEDA
# ============================================================

def get_profile_by_name(name):
    """Busca un perfil por nombre en el catálogo completo."""
    for p in ALL_PROFILES:
        if p['nombre'] == name:
            return p
    return None


def get_profiles_by_series(series):
    """Retorna todos los perfiles de una serie (HEA, HEB, IPE, UPN)."""
    return [p for p in ALL_PROFILES if p['serie'] == series]


def filter_profiles(profiles, min_Sx=None, min_Ix=None, max_w=None):
    """Filtra perfiles por criterios mínimos."""
    result = profiles[:]
    if min_Sx is not None:
        result = [p for p in result if p['Sx'] >= min_Sx]
    if min_Ix is not None:
        result = [p for p in result if p['Ix'] >= min_Ix]
    if max_w is not None:
        result = [p for p in result if p['w'] <= max_w]
    return result
