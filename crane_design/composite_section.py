# ============================================================
# SECCIONES COMPUESTAS PARA VIGAS CARRILERAS
# Opciones (b) y (c) según documentación del proyecto
# ============================================================

from profiles import get_profile_by_name


def composite_option_b(base, upn):
    """
    Opción (b): UPN completo acostado sobre ala superior.
    El UPN está con alma horizontal (arriba) y alas hacia abajo.
    El ala del perfil base entra dentro del canal del UPN.

    Restricción geométrica: luz_interior ≥ bf_base + 5mm

    Args:
        base: dict de perfil base (HEA, HEB, IPE)
        upn: dict de perfil UPN

    Returns:
        dict con propiedades de sección compuesta, o None si no encaja
    """
    # Verificar compatibilidad geométrica
    luz_int = upn['d'] - 2 * upn['tf']  # mm - luz interior del UPN acostado
    holgura = luz_int - base['bf']       # mm - holgura disponible
    if holgura < 5:
        return None  # no encaja - tolerancia de fabricación

    A_comp = base['A'] + upn['A']  # cm²

    # --- Iy compuesto (flexión horizontal) ---
    # El Ix del UPN (eje fuerte original) ahora es horizontal
    # Sección simétrica respecto al eje Y → suma directa
    Iy_comp = base['Iy'] + upn['Ix']

    # --- Ix compuesto (flexión vertical) ---
    # El UPN acostado tiene su Iy (eje débil) contribuyendo a Ix + A·d²
    # Centroide del UPN acostado está a ≈ d_base/20 + bf_upn/20 del CG base
    y_upn = base['d'] / 20 + upn['bf'] / 20 / 2   # cm desde CG base
    y_bar = upn['A'] * y_upn / A_comp              # cm desplazamiento del EN

    Ix_comp = (base['Ix'] + base['A'] * y_bar**2
               + upn['Iy'] + upn['A'] * (y_upn - y_bar)**2)

    # Módulos resistentes
    y_sup = base['d'] / 20 + upn['bf'] / 10 - y_bar   # cm al extremo superior
    y_inf = base['d'] / 20 + y_bar                      # cm al extremo inferior
    Sx_sup = Ix_comp / y_sup if y_sup > 0 else Ix_comp / (base['d'] / 20)
    Sx_inf = Ix_comp / y_inf
    Sx_comp = min(Sx_sup, Sx_inf)

    y_lat = max(base['bf'] / 20, upn['d'] / 20)
    Sy_comp = Iy_comp / y_lat

    w_comp = base['w'] + upn['w']

    return {
        'tipo': '(b) UPN completo acostado',
        'base': base['nombre'],
        'upn': upn['nombre'],
        'holgura_mm': holgura,
        'A': A_comp,
        'w': w_comp,
        'Ix': Ix_comp,
        'Sx': Sx_comp,
        'Sx_sup': Sx_sup,
        'Sx_inf': Sx_inf,
        'Iy': Iy_comp,
        'Sy': Sy_comp,
        # Para verificaciones de alma, usar perfil base
        'd': base['d'],
        'bf': base['bf'],
        'tw': base['tw'],
        'tf': base['tf'],
        'r': base['r'],
    }


def composite_option_c(base, upn, e_y_upn=None):
    """
    Opción (c): UPN cortado al medio, mitades soldadas a cada lado
    del ala superior. Cada media-U se suelda al borde exterior del
    ala superior del perfil base.

    SIN restricción geométrica.

    Args:
        base: dict de perfil base
        upn: dict de perfil UPN
        e_y_upn: distancia del centroide del UPN al dorso del alma (cm).
                 Si no se da, se estima.

    Returns:
        dict con propiedades de sección compuesta
    """
    if e_y_upn is None:
        e_y_upn = upn['bf'] / 30  # cm — estimación conservadora (bf en mm / 10 / 3)

    A_mitad = upn['A'] / 2          # cm² por media-U
    A_comp = base['A'] + upn['A']   # cm² total

    # --- Iy compuesto (flexión horizontal) — GANANCIA PRINCIPAL ---
    # Cada media-U está a una distancia del eje Y del perfil base:
    # d_lat = bf_base/2 + e_y_UPN
    d_lat = base['bf'] / 20 + e_y_upn   # cm

    # Iy propio de cada media-U ≈ Iy_UPN / 2
    Iy_mitad = upn['Iy'] / 2             # cm⁴ (aprox)

    # Iy total = Iy_base + 2 × (Iy_mitad + A_mitad × d²)
    Iy_comp = base['Iy'] + 2 * (Iy_mitad + A_mitad * d_lat**2)

    # --- Ix compuesto (flexión vertical) ---
    # Cada media-U está al nivel del ala superior
    y_mitad = base['d'] / 20             # cm (aprox, mitades en ala superior)
    y_bar = upn['A'] * y_mitad / A_comp  # cm desplazamiento del EN

    # Ix propio de cada media-U con alma vertical ≈ Ix_UPN/4 (conservador)
    Ix_mitad = upn['Ix'] / 4             # cm⁴

    Ix_comp = (base['Ix'] + base['A'] * y_bar**2
               + 2 * (Ix_mitad + A_mitad * (y_mitad - y_bar)**2))

    # Módulos resistentes
    y_sup = base['d'] / 20 - y_bar + upn['tw'] / 20   # cm (ala sup base)
    y_inf = base['d'] / 20 + y_bar                      # cm (ala inf base)

    Sx_sup = Ix_comp / y_sup if y_sup > 0 else Ix_comp / (base['d'] / 20)
    Sx_inf = Ix_comp / y_inf
    Sx_comp = min(Sx_sup, Sx_inf)

    # Sy: ancho total = bf_base + 2*bf_upn (alas de los medios-U hacia afuera)
    ancho_total = base['bf'] / 10 + 2 * upn['bf'] / 10  # cm
    Sy_comp = Iy_comp / (ancho_total / 2)

    w_comp = base['w'] + upn['w']

    return {
        'tipo': '(c) UPN cortado (2 mitades)',
        'base': base['nombre'],
        'upn': upn['nombre'],
        'holgura_mm': float('inf'),  # sin restricción
        'A': A_comp,
        'w': w_comp,
        'Ix': Ix_comp,
        'Sx': Sx_comp,
        'Sx_sup': Sx_sup,
        'Sx_inf': Sx_inf,
        'Iy': Iy_comp,
        'Sy': Sy_comp,
        'd_lat': d_lat,
        'ancho_total_cm': ancho_total,
        'd': base['d'],
        'bf': base['bf'],
        'tw': base['tw'],
        'tf': base['tf'],
        'r': base['r'],
    }


def iterate_all_sections(base_profiles, upn_profiles, e_y_values=None):
    """
    Genera TODAS las configuraciones posibles para vigas carrileras:
    1. Cada perfil base SOLO (sin UPN)
    2. Cada perfil base + cada UPN en opción (b) (si encaja geométricamente)
    3. Cada perfil base + cada UPN en opción (c) (siempre posible)

    Args:
        base_profiles: lista de perfiles base (HEA, HEB, IPE)
        upn_profiles: lista de perfiles UPN
        e_y_values: dict con {nombre_upn: e_y} en cm (datos tabulados)

    Returns:
        lista de dicts con propiedades, ordenada por peso ascendente
    """
    configs = []

    # Valores de e_y por defecto para UPN estándar (cm, dato de tabla)
    default_ey = {
        'UPN 200': 2.01,
        'UPN 220': 2.14,
        'UPN 240': 2.23,
        'UPN 260': 2.36,
        'UPN 280': 2.53,
        'UPN 300': 2.70,
    }
    if e_y_values:
        default_ey.update(e_y_values)

    for base in base_profiles:
        # Config 1: perfil solo
        configs.append({
            'tipo': 'Perfil simple',
            'base': base['nombre'],
            'upn': '—',
            'A': base['A'],
            'w': base['w'],
            'Ix': base['Ix'],
            'Sx': base['Sx'],
            'Iy': base['Iy'],
            'Sy': base['Sy'],
            'd': base['d'],
            'bf': base['bf'],
            'tw': base['tw'],
            'tf': base['tf'],
            'r': base['r'],
        })

        for upn in upn_profiles:
            ey = default_ey.get(upn['nombre'], upn['bf'] / 30)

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
