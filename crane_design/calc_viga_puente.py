# ============================================================
# CÁLCULO 1: VIGAS DEL PUENTE GRÚA (Bridge Girders)
# Viga simplemente apoyada, L = 7.0 m
# Flexión y cortante por carga móvil
# Norma: ANSI/AISC 360-10 (LRFD)
# ============================================================

from inputs import CRANE, STRUCTURE, STEEL_A36, CMAA_C, WHEEL_LOADS, RAIL
from profiles import get_profile_by_name, derived_props
from barre import max_moment_two_loads, max_reaction_two_loads, deflection_two_loads, deflection_distributed, moment_distributed


def calc_viga_puente(profile_name, L_m=7.0, verbose=True):
    """
    Verificación de viga del puente grúa (viga birriel).

    Args:
        profile_name: nombre del perfil (ej: "HEA 400")
        L_m: luz de la viga en metros (default 7.0 m)

    Returns:
        dict con resultados de todas las verificaciones
    """
    # --- Datos de entrada ---
    Q = CRANE["Q"]                     # 25000 kgf
    W_carro = CRANE["W_carro"]         # 3500 kgf
    W_puente = CRANE["W_puente"]        # 5500 kgf
    S = CRANE["S_grua"]                # 7.0 m
    e_min = CRANE["e_min"]             # 1.16 m
    Fy = STEEL_A36["Fy"]               # 2530 kgf/cm2
    E = STEEL_A36["E"]                 # 2100000 kgf/cm2
    C_IV = CMAA_C["C_IV"]              # 0.25
    N_ciclos = CMAA_C["N_ciclos"]      # 500000

    # --- Perfil ---
    p = get_profile_by_name(profile_name)
    if p is None:
        print(f"  WARNING: Perfil '{profile_name}' no encontrado.")
        return None

    dp = derived_props(p, Fy, E)

    # --- Cargas sobre la viga puente ---
    # La carga total del carro (Q + W_carro) se reparte entre las 2 vigas del puente
    # Cuando el carro está a e_min del riel cercano:
    carga_total = Q + W_carro           # 28500 kgf
    P_viga_cerca = carga_total * (S - e_min) / S  # kgf (reacción en viga cercana)
    P_por_rueda = P_viga_cerca / 2      # kgf (2 ruedas del carro sobre la viga más cargada)
    P_s = P_por_rueda                   # kgf - servicio sin impacto

    # Peso propio como carga distribuida
    w_pp = p['w'] / 100                  # kgf/cm (de kgf/m a kgf/cm)

    # --- Cargas últimas LRFD ---
    # Para la viga puente, la carga del carro se descompone en:
    #   - CP (carga permanente): fracción del W_carro sobre la viga
    #   - CV (carga variable): fracción de Q sobre la viga
    # La misma proporción Q/W_carro aplica a P_por_rueda
    P_pg = P_s * W_carro / (Q + W_carro)   # kgf - componente permanente (W_carro)
    P_gc = P_s * Q / (Q + W_carro)          # kgf - componente variable (Q)
    P_vu = (1 + C_IV) * (1.2 * P_pg + 1.6 * P_gc)   # kgf - última con impacto  # AISC 2.3.2

    # Carga distribuida última (peso propio viga)
    q_u = 1.2 * w_pp                     # kgf/cm

    # --- Geometría ---
    L_cm = L_m * 100                     # cm
    # Separación entre ruedas del CARRO sobre la viga puente (wheelbase del trolley)
    # Parámetro independiente de a_rueda (que es wheelbase de testera sobre riel carrilera)
    a_carro_m = CRANE.get("a_carro", CRANE["e_min"])  # m - wheelbase del carro
    a_cm = a_carro_m * 100               # cm

    # --- Momentos de diseño (Barré) ---
    # Momento por cargas puntuales
    M_puntuales = max_moment_two_loads(P_vu, L_cm, a_cm)  # kgf*cm
    # Momento por peso propio
    M_pp = moment_distributed(q_u, L_cm)                  # kgf*cm
    M_u = M_puntuales + M_pp                               # kgf*cm total

    # --- Cortante de diseño ---
    R_max = max_reaction_two_loads(P_vu, L_cm, a_cm)      # kgf
    V_u = R_max + q_u * L_cm / 2                           # kgf (aprox)

    # --- Flexión: LTB (AISC F2) ---
    Lb = L_cm                       # cm - longitud sin arriostramiento
    Cb = 1.0                        # conservador
    Mp = dp['Zx'] * Fy              # kgf*cm - momento plástico
    Mr = 0.7 * p['Sx'] * Fy        # kgf*cm - momento residual
    Lp = dp['Lp']                   # cm
    Lr = dp['Lr']                   # cm

    if Lb <= Lp:
        Mnx = Mp
    elif Lb <= Lr:
        Mnx = Cb * (Mp - (Mp - Mr) * (Lb - Lp) / (Lr - Lp))
        Mnx = min(Mnx, Mp)
    else:
        Fcr = Cb * (3.1416**2 * E / (Lb / dp['rts'])**2 *
                    (1 + 0.078 * dp['J'] * dp['c'] / (p['Sx'] * dp['ho'] / 10) * (Lb / dp['rts'])**2))
        Mnx = min(p['Sx'] * Fcr, Mp)

    phi_Mnx = 0.90 * Mnx            # kgf*cm - capacidad diseño

    # Ratio flexión
    ratio_flex = M_u / phi_Mnx if phi_Mnx > 0 else 999

    # --- Corte (AISC G2.1) ---
    Aw = p['d'] / 10 * p['tw'] / 10  # cm2 - área del alma
    Kv = 5.0
    h_tw = dp['h'] / p['tw']          # relación esbeltez del alma
    lambda_v = 1.10 * (Kv * E / Fy)**0.5

    if h_tw <= lambda_v:
        Cv1 = 1.0
    else:
        Cv1 = 1.10 * lambda_v / h_tw

    Vn = 0.6 * Fy * Aw * Cv1         # kgf
    phi_Vn = 1.00 * Vn               # kgf - phiv = 1.00 para corte

    ratio_corte = V_u / phi_Vn if phi_Vn > 0 else 999

    # --- Flecha (ELS) ---
    # Deflexión por cargas de servicio (sin mayorar)
    P_s_kgf = P_por_rueda            # kgf por rueda
    delta_puntual = deflection_two_loads(P_s_kgf, L_cm, a_cm, E, p['Ix'])
    delta_pp = deflection_distributed(w_pp, L_cm, E, p['Ix'])
    delta_total = delta_puntual + delta_pp  # cm

    delta_lim_cm = L_cm / CMAA_C["flecha_v"]  # L/600
    delta_abs_lim = CMAA_C["flecha_abs"]       # 2.5 cm

    ratio_flecha = delta_total / delta_lim_cm if delta_lim_cm > 0 else 999
    ratio_flecha_abs = delta_total / delta_abs_lim if delta_abs_lim > 0 else 999

    # --- Fatiga (AISC App. 3, Categoría B) ---
    # Cf en ksi³ → convertir a (kgf/cm²)³: 1 ksi = 70.307 kgf/cm²
    Cf_ksi3 = 120e8                   # ksi³ para Cat. B (AISC Table A-3.1)
    ksi_to_kgf = 70.307               # factor de conversión
    Cf = Cf_ksi3 * ksi_to_kgf**3      # (kgf/cm²)³
    Fth = 1125                         # kgf/cm² - umbral fatiga (16 ksi)
    Fsr = max((Cf / N_ciclos)**(1/3), Fth)  # kgf/cm² - AISC Eq. A-3-1

    # Rango de esfuerzos por fatiga
    M_smax = max_moment_two_loads(P_s_kgf, L_cm, a_cm) + moment_distributed(w_pp, L_cm)
    M_smin = moment_distributed(w_pp, L_cm)  # grúa en otro tramo
    Delta_M = M_smax - M_smin
    Delta_F = Delta_M / p['Sx']      # kgf/cm2

    ratio_fatiga = Delta_F / Fsr if Fsr > 0 else 999

    # --- Resumen ---
    results = {
        'perfil': profile_name,
        'L_m': L_m,
        'L_cm': L_cm,
        # Cargas
        'P_s_rueda': P_s_kgf,
        'P_vu': P_vu,
        'w_pp_kgf_cm': w_pp,
        'q_u_kgf_cm': q_u,
        # Momentos
        'M_puntuales': M_puntuales,
        'M_pp': M_pp,
        'M_u': M_u,
        'Mp': Mp,
        'phi_Mnx': phi_Mnx,
        # Cortante
        'V_u': V_u,
        'phi_Vn': phi_Vn,
        # Flecha
        'delta_total': delta_total,
        'delta_lim_cm': delta_lim_cm,
        'delta_abs_lim': delta_abs_lim,
        # Fatiga
        'Delta_F': Delta_F,
        'Fsr': Fsr,
        # Ratios
        'ratio_flex': ratio_flex,
        'ratio_corte': ratio_corte,
        'ratio_flecha': ratio_flecha,
        'ratio_flecha_abs': ratio_flecha_abs,
        'ratio_fatiga': ratio_fatiga,
        'ratio_max': max(ratio_flex, ratio_corte, ratio_flecha, ratio_flecha_abs, ratio_fatiga),
        # Estados
        'cumple_flex': ratio_flex <= 1.0,
        'cumple_corte': ratio_corte <= 1.0,
        'cumple_flecha': ratio_flecha <= 1.0 and ratio_flecha_abs <= 1.0,
        'cumple_fatiga': ratio_fatiga <= 1.0,
    }

    if verbose:
        print(f"\n  VIGA PUENTE: {profile_name} | L = {L_m} m")
        print(f"  ---------------------------------------------------------")
        print(f"  Carga por rueda (servicio):     {P_s_kgf:>10.2f} kgf")
        print(f"  Carga última con impacto:       {P_vu:>10.2f} kgf")
        print(f"  Momento por cargas:            {M_puntuales:>10.2f} kgf*cm")
        print(f"  Momento peso propio:            {M_pp:>10.2f} kgf*cm")
        print(f"  Momento solicitante total:      {M_u:>10.2f} kgf*cm")
        print(f"  Capacidad phiMnx:                {phi_Mnx:>10.2f} kgf*cm")
        print(f"  Ratio flexión:                  {ratio_flex:>10.3f}  {'[OK] CUMPLE' if results['cumple_flex'] else '[NO] NO CUMPLE'}")
        print(f"  Cortante solicitante:           {V_u:>10.2f} kgf")
        print(f"  Capacidad phiVn:                 {phi_Vn:>10.2f} kgf")
        print(f"  Ratio corte:                    {ratio_corte:>10.3f}  {'[OK] CUMPLE' if results['cumple_corte'] else '[NO] NO CUMPLE'}")
        print(f"  Deflexión total:               {delta_total:>10.3f} cm")
        print(f"  Límite (L/600):                {delta_lim_cm:>10.3f} cm")
        print(f"  Límite absoluto:               {delta_abs_lim:>10.3f} cm")
        print(f"  Ratio flecha:                   {max(ratio_flecha, ratio_flecha_abs):>10.3f}  {'[OK] CUMPLE' if results['cumple_flecha'] else '[NO] NO CUMPLE'}")
        print(f"  DeltaF fatiga:                    {Delta_F:>10.2f} kgf/cm2")
        print(f"  Fsr (Cat.B):                  {Fsr:>10.2f} kgf/cm2")
        print(f"  Ratio fatiga:                  {ratio_fatiga:>10.3f}  {'[OK] CUMPLE' if results['cumple_fatiga'] else '[NO] NO CUMPLE'}")

    return results


def run_all_viga_puente():
    """Ejecuta verificaciones para todos los perfiles candidatos."""
    candidatos = ["HEA 400", "HEB 400", "HEA 450", "HEB 360"]
    print("\n" + "=" * 64)
    print("CÁLCULO 1: VIGAS DEL PUENTE GRÚA")
    print("=" * 64)

    resultados = []
    for perfil in candidatos:
        r = calc_viga_puente(perfil, L_m=7.0, verbose=True)
        if r:
            resultados.append(r)

    # Tabla comparativa
    print("\n" + "-" * 64)
    print("RESUMEN COMPARATIVO - VIGAS PUENTE")
    print("-" * 64)
    print(f"{'Perfil':<10} {'Ratio Flex':>12} {'Ratio Corte':>13} {'Ratio Flecha':>13} {'Ratio Fat':>11} {'Estado':>10}")
    print("-" * 64)
    for r in resultados:
        estado = "[OK] CUMPLE" if (r['cumple_flex'] and r['cumple_corte'] and
                               r['cumple_flecha'] and r['cumple_fatiga']) else "[NO] NO CUMPLE"
        print(f"{r['perfil']:<10} {r['ratio_flex']:>12.3f} {r['ratio_corte']:>13.3f} "
              f"{max(r['ratio_flecha'], r['ratio_flecha_abs']):>13.3f} "
              f"{r['ratio_fatiga']:>11.3f} {estado:>10}")

    # Seleccionar el de menor peso que cumple
    cumplen = [r for r in resultados if r['cumple_flex'] and r['cumple_corte'] and
               r['cumple_flecha'] and r['cumple_fatiga']]
    if cumplen:
        seleccionada = min(cumplen, key=lambda x: x['perfil'])
        print(f"\n  -> Perfil seleccionado: {seleccionada['perfil']} (peso: {get_profile_by_name(seleccionada['perfil'])['w']} kgf/m)")
    else:
        print("\n  WARNING: Ningún perfil candidato cumple todas las verificaciones.")

    return resultados


if __name__ == "__main__":
    run_all_viga_puente()
