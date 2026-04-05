# ============================================================
# POSICIÓN CRÍTICA BARRÉ Y ENVOLVENTES ISOSTÁTICAS
# Viga biapoyada con 2 cargas puntuales móviles
# ============================================================


def barre_position(L, a):
    """
    Posición crítica de Barré para momento máximo.
    2 cargas puntuales P separadas 'a', en viga biapoyada de luz L.

    Args:
        L: luz de la viga (cm)
        a: separación entre cargas (cm)

    Returns:
        x_crit: posición de la rueda más cercana al centro (cm)
    """
    x = L / 2 - a / 4
    return x


def max_moment_two_loads(P, L, a):
    """
    Momento máximo por 2 cargas puntuales iguales P separadas 'a'
    en viga isostática de luz L. Fórmula de Barré.

    M_max = P/(2L) * (L - a/2)²

    Args:
        P: carga puntual por rueda (kgf)
        L: luz de la viga (cm)
        a: separación entre cargas (cm)

    Returns:
        M_max: momento máximo (kgf*cm)
    """
    M = P / (2 * L) * (L - a / 2)**2
    return M


def max_reaction_two_loads(P, L, a):
    """
    Reacción máxima en apoyo por 2 cargas P separadas 'a'.
    R_max = P * (2 - a/L)  [las 2 cargas están sobre la viga]

    Args:
        P: carga puntual por rueda (kgf)
        L: luz de la viga (cm)
        a: separación entre cargas (cm)

    Returns:
        R_max: reacción máxima (kgf)
    """
    R = P * (2 - a / L)
    return R


def deflection_two_loads(P, L, a, E, I):
    """
    Deflexión máxima en viga isostática por 2 cargas P separadas 'a'.
    Con las cargas simétricas al centro:
    X = (L - a) / 2
    delta = P*X/(24*E*I) * (3*L² - 4*X²)

    Args:
        P: carga puntual por rueda (kgf)
        L: luz de la viga (cm)
        a: separación entre cargas (cm)
        E: módulo de elasticidad (kgf/cm²)
        I: momento de inercia (cm⁴)

    Returns:
        delta: deflexión máxima (cm)
    """
    X = (L - a) / 2
    delta = P * X / (24 * E * I) * (3 * L**2 - 4 * X**2)
    return delta


def deflection_distributed(w, L, E, I):
    """
    Deflexión máxima por carga distribuida w en viga isostática.
    delta = 5*w*L⁴ / (384*E*I)

    Args:
        w: carga distribuida (kgf/cm)
        L: luz de la viga (cm)
        E: módulo de elasticidad (kgf/cm²)
        I: momento de inercia (cm⁴)

    Returns:
        delta: deflexión máxima (cm)
    """
    delta = 5 * w * L**4 / (384 * E * I)
    return delta


def moment_distributed(w, L):
    """
    Momento máximo por carga distribuida uniforme.
    M_max = w*L²/8

    Args:
        w: carga distribuida (kgf/cm)
        L: luz de la viga (cm)

    Returns:
        M_max: momento máximo (kgf*cm)
    """
    return w * L**2 / 8


def shear_envelope_two_loads(P, L, a):
    """
    Envolvente de cortante para 2 cargas puntuales.
    Retorna valores de cortante en extremos y bajo cada carga.

    Returns:
        dict con V_izq, V_der, V_bajo_P1, V_bajo_P2
    """
    # Reacciones para posición crítica (carga 1 en x = L/2 - a/4)
    x1 = L / 2 - a / 4  # posición carga 1
    R1 = P * (1 - x1 / L) * 2  # aprox
    R2 = P * 2 - R1

    return {
        'R1': R1, 'R2': R2,
        'V_izq_max': max(R1, R2),
        'x_crit': x1,
    }
