# ============================================================
# CÁLCULO 3: COLUMNAS DEL PÓRTICO DE SOPORTE
# Modelo con/sin puntales de rodilla (knee braces)
# Pandeo por flexión, flexión, interacción H1-1, deriva lateral
# + Verificación del puntal de rodilla
# Norma: ANSI/AISC 360-10 (LRFD)
# ============================================================

import math
from inputs import CRANE, STRUCTURE, STEEL_A36, CMAA_C, WHEEL_LOADS, RAIL, PUNTAL
from profiles import get_profile_by_name, derived_props, HEA_PROFILES, HEB_PROFILES
from barre import max_moment_two_loads, max_reaction_two_loads


def calc_columna(profile_name, L_col_m=8.0, verbose=True):
    """
    Verificación de columna del pórtico de soporte.
    Incluye modelo con puntales de rodilla si están activos.

    Args:
        profile_name: nombre del perfil (ej: "HEA 400")
        L_col_m: altura de la columna en metros (default 8.0 m)

    Returns:
        dict con resultados de todas las verificaciones
    """
    # --- Datos de entrada ---
    Fy = STEEL_A36["Fy"]               # 2530 kgf/cm2
    E = STEEL_A36["E"]                 # 2100000 kgf/cm2
    H_col = STRUCTURE["H_col"]          # 8.0 m
    L_vano = STRUCTURE["L_vano_tipo"]   # 7.0 m
    Q = CRANE["Q"]                      # 25000 kgf
    W_carro = CRANE["W_carro"]          # 3500 kgf
    W_puente = CRANE["W_puente"]        # 5500 kgf
    P_max = WHEEL_LOADS["P_max"]        # 13263.57 kgf
    P_min = WHEEL_LOADS["P_min"]        # 3736.43 kgf
    C_IV = CMAA_C["C_IV"]               # 0.25
    C_FLa = CMAA_C["C_FLa"]             # 0.20
    usar_puntal = PUNTAL.get("activo", False)

    # --- Perfil columna ---
    p = get_profile_by_name(profile_name)
    if p is None:
        print(f"  WARNING: Perfil '{profile_name}' no encontrado.")
        return None

    dp = derived_props(p, Fy, E)

    # --- Geometría ---
    L_col_cm = L_col_m * 100            # cm

    # ================================================================
    # MODELO CON PUNTALES DE RODILLA
    # ================================================================
    # El puntal forma un triángulo rígido:
    #   - Segmento vertical: L_v (a lo largo de la columna, desde cabeza)
    #   - Segmento horizontal: L_h (a lo largo de la viga carrilera)
    #   - Diagonal: L_diag = sqrt(L_v² + L_h²)
    #   - Ángulo θ = atan(L_v / L_h)
    #
    # Con el puntal, la columna tiene un punto de restricción lateral
    # a la cota: H_col - L_v (medida desde la base)
    # La longitud libre de pandeo es desde la base hasta este punto.
    # K se reduce de 1.2 (sin puntal) a ~0.80 (con puntal + empotramiento base)
    # ================================================================

    puntal_info = {}
    if usar_puntal:
        L_v = PUNTAL["L_v"]              # m - segmento vertical
        L_h = PUNTAL["L_h"]              # m - segmento horizontal
        L_diag = math.sqrt(L_v**2 + L_h**2)  # m - longitud diagonal
        theta = math.atan2(L_v, L_h)    # rad - ángulo con horizontal
        theta_deg = math.degrees(theta)

        # Punto de restricción lateral: a H_col - L_v desde la base
        H_libre = L_col_m - L_v          # m - altura libre bajo el puntal

        # K factor: empotrado en base + restricción lateral por puntal
        # Con unión soldada rígida: K ≈ 0.80 (empotrado-arriostrado)
        K = 0.80
        L_e = K * H_libre * 100          # cm - longitud efectiva de pandeo

        # Perfil del puntal
        p_punt = get_profile_by_name(PUNTAL["perfil"])
        if p_punt is None:
            print(f"  WARNING: Perfil puntal '{PUNTAL['perfil']}' no encontrado.")
            return None

        puntal_info = {
            'perfil_puntal': PUNTAL["perfil"],
            'L_v': L_v, 'L_h': L_h,
            'L_diag': L_diag,
            'theta_deg': theta_deg,
            'H_libre': H_libre,
            'p_punt': p_punt,
        }
    else:
        K = 1.2                          # sin puntal, con viga carrilera continua
        H_libre = L_col_m
        L_e = K * L_col_cm              # cm

    # --- Cargas axiles ---
    w_col = p['w']                      # kgf/m
    P_pp_col = w_col * L_col_m          # kgf - peso propio de columna

    # Peso viga carrilera + riel + accesorios
    w_vc_total = 125 + RAIL['w_riel'] + RAIL['w_acces']  # kgf/m
    P_viga = w_vc_total * L_vano        # kgf por columna

    # Reacción de la grúa (Barré, 2 ruedas sobre viga carrilera)
    a_cm = CRANE['a_rueda'] * 100       # cm
    L_vano_cm = L_vano * 100            # cm
    P_grua_total = max_reaction_two_loads(P_max, L_vano_cm, a_cm)  # kgf

    # Axial total
    P_D = P_pp_col + P_viga              # kgf - carga permanente
    P_L = P_grua_total                   # kgf - carga variable
    P_u = 1.2 * P_D + 1.6 * P_L         # kgf - LRFD

    # --- Momentos ---
    P_ts = C_FLa * (Q + W_carro) / 4    # kgf - fuerza lateral por rueda
    F_lateral_total = 2 * P_ts           # kgf - fuerza lateral total (2 ruedas)
    P_tu = 1.6 * F_lateral_total         # kgf - lateral última

    if usar_puntal:
        # Con puntal: la fuerza lateral se absorbe parcialmente.
        # Modelo de pórtico arriostrado:
        # La fuerza F en cabeza crea un cortante en la columna
        # que se transmite al puntal como axial.
        # M_max en columna ocurre en la base o en el nodo del puntal.
        # M_base ≈ F × H_libre (la columna es voladizo hasta el puntal)
        # Pero con empotramiento en base: M_base = F × H · factor
        # Conservadoramente: M en base = P_tu × H_libre
        M_u_trans = P_tu * H_libre * 100     # kgf·cm
    else:
        M_u_trans = P_tu * L_col_cm          # kgf·cm

    M_acc = P_u * 2.0                   # kgf·cm - excentricidad accidental
    M_u_total = M_u_trans + M_acc       # kgf·cm

    # --- Pandeo por flexión (AISC E3) ---
    L_e_ry = L_e / dp['ry']             # esbeltez eje débil
    L_e_rx = L_e / dp['rx']             # esbeltez eje fuerte
    KLr = max(L_e_ry, L_e_rx)           # mayor esbeltez

    Fe = (math.pi**2 * E) / KLr**2       # AISC E3-4

    lim_esbeltez = 4.71 * (E / Fy)**0.5
    if KLr <= lim_esbeltez:
        Fcr = (0.658**(Fy / Fe)) * Fy    # AISC E3-2 (inelástico)
    else:
        Fcr = 0.877 * Fe                 # AISC E3-3 (elástico)

    Pn = Fcr * p['A']                   # kgf
    phi_Pn = 0.90 * Pn                  # kgf
    ratio_pandeo = P_u / phi_Pn if phi_Pn > 0 else 999

    # --- Flexión (AISC F2) ---
    # Lb = la longitud sin arriostramiento lateral
    if usar_puntal:
        Lb = H_libre * 100              # cm - desde base hasta nodo puntal
    else:
        Lb = L_col_cm
    Cb = 1.0

    Mp = dp['Zx'] * Fy                  # kgf·cm
    Mr = 0.7 * p['Sx'] * Fy             # kgf·cm
    Lp = dp['Lp']
    Lr = dp['Lr']

    if Lb <= Lp:
        Mnx = Mp                         # AISC F2-1
    elif Lb <= Lr:
        Mnx = Cb * (Mp - (Mp - Mr) * (Lb - Lp) / (Lr - Lp))  # AISC F2-2
        Mnx = min(Mnx, Mp)
    else:
        Fcr_flex = (Cb * math.pi**2 * E / (Lb / dp['rts'])**2 *
                    (1 + 0.078 * dp['J'] * dp['c'] /
                     (p['Sx'] * dp['ho'] / 10) * (Lb / dp['rts'])**2))  # AISC F2-3
        Mnx = min(p['Sx'] * Fcr_flex, Mp)

    phi_Mnx = 0.90 * Mnx
    ratio_flex = M_u_total / phi_Mnx if phi_Mnx > 0 else 999

    # --- Interacción H1-1 ---
    ratio_axial = P_u / phi_Pn if phi_Pn > 0 else 999

    if ratio_axial >= 0.2:
        ratio_interaccion = ratio_axial + (8/9) * ratio_flex  # H1-1a
        formula = "H1-1a"
    else:
        ratio_interaccion = P_u / (2 * phi_Pn) + M_u_total / phi_Mnx  # H1-1b
        formula = "H1-1b"

    cumple_interaccion = ratio_interaccion <= 1.0

    # --- Deriva lateral ---
    F_serv = F_lateral_total            # kgf - servicio (sin mayorar)

    if usar_puntal:
        # Con puntal: modelo de pórtico arriostrado
        # Rigidez lateral ≈ contribución columna + contribución puntal (diagonal)
        # K_col = 3·E·I_col / H_libre³  (voladizo empotrado en base)
        # K_brace = E·A_punt·cos²θ / L_diag
        # δ = F / (K_col + K_brace)

        H_libre_cm = H_libre * 100
        L_diag_cm = puntal_info['L_diag'] * 100
        theta = math.atan2(puntal_info['L_v'], puntal_info['L_h'])
        p_punt = puntal_info['p_punt']

        K_col = 3 * E * p['Ix'] / (H_libre_cm**3)           # kgf/cm
        K_brace = E * p_punt['A'] * math.cos(theta)**2 / L_diag_cm  # kgf/cm
        K_total = K_col + K_brace                             # kgf/cm

        delta_lateral = F_serv / K_total                      # cm
    else:
        # Voladizo puro: δ = F·H³/(3EI)
        delta_lateral = F_serv * (L_col_cm**3) / (3 * E * p['Ix'])

    delta_lim = L_col_cm / 400          # cm
    ratio_deriva = delta_lateral / delta_lim if delta_lim > 0 else 999
    cumple_deriva = ratio_deriva <= 1.0

    # --- Verificación del puntal de rodilla ---
    puntal_results = {}
    if usar_puntal:
        p_punt = puntal_info['p_punt']
        dp_punt = derived_props(p_punt, Fy, E)
        L_diag_cm = puntal_info['L_diag'] * 100
        theta = math.atan2(puntal_info['L_v'], puntal_info['L_h'])

        # Fuerza axial en el puntal (compresión por la fuerza lateral)
        # F_axial = F_lateral / cos(θ) (aprox, del equilibrio del nodo)
        F_punt_serv = F_serv / math.cos(theta)     # kgf servicio
        F_punt_u = P_tu / math.cos(theta)           # kgf última

        # Pandeo del puntal (AISC E3) — puntal articulado-articulado K=1.0
        K_punt = 1.0
        Le_punt = K_punt * L_diag_cm
        KLr_punt = Le_punt / min(dp_punt['rx'], dp_punt['ry'])  # menor radio de giro

        Fe_punt = (math.pi**2 * E) / KLr_punt**2

        if KLr_punt <= 4.71 * (E / Fy)**0.5:
            Fcr_punt = (0.658**(Fy / Fe_punt)) * Fy  # E3-2
        else:
            Fcr_punt = 0.877 * Fe_punt                # E3-3

        Pn_punt = Fcr_punt * p_punt['A']
        phi_Pn_punt = 0.90 * Pn_punt
        ratio_punt = F_punt_u / phi_Pn_punt if phi_Pn_punt > 0 else 999

        # Esbeltez máxima del puntal (límite 200 para compresión)
        esb_max_punt = KLr_punt

        puntal_results = {
            'perfil_puntal': PUNTAL["perfil"],
            'L_diag_m': puntal_info['L_diag'],
            'theta_deg': puntal_info['theta_deg'],
            'F_punt_u': F_punt_u,
            'phi_Pn_punt': phi_Pn_punt,
            'ratio_punt': ratio_punt,
            'cumple_punt': ratio_punt <= 1.0,
            'esbeltez_punt': esb_max_punt,
            'K_col': K_col,
            'K_brace': K_brace,
            'K_total': K_total,
        }

    # --- Resumen ---
    results = {
        'perfil': profile_name,
        'L_col_m': L_col_m,
        'K': K,
        'H_libre': H_libre,
        'usar_puntal': usar_puntal,
        # Cargas
        'P_u': P_u,
        'P_D': P_D,
        'P_L': P_L,
        'M_u_total': M_u_total,
        'M_u_trans': M_u_trans,
        # Pandeo
        'L_e': L_e,
        'KLr': KLr,
        'Fcr': Fcr,
        'Pn': Pn,
        'phi_Pn': phi_Pn,
        'ratio_pandeo': ratio_pandeo,
        # Flexión
        'Lb': Lb,
        'phi_Mnx': phi_Mnx,
        'ratio_flex': ratio_flex,
        # Interacción
        'ratio_axial': ratio_axial,
        'ratio_interaccion': ratio_interaccion,
        'formula_interaccion': formula,
        'cumple_interaccion': cumple_interaccion,
        # Deriva
        'delta_lateral': delta_lateral,
        'delta_lim': delta_lim,
        'ratio_deriva': ratio_deriva,
        'cumple_deriva': cumple_deriva,
        # Puntal
        **puntal_results,
        # Estado general
        'cumple_pandeo': ratio_pandeo <= 1.0,
        'cumple_flex': ratio_flex <= 1.0,
        'ratio_max': max(ratio_pandeo, ratio_interaccion, ratio_deriva,
                         puntal_results.get('ratio_punt', 0)),
    }

    if verbose:
        punt_str = f" | Puntal {PUNTAL['perfil']}" if usar_puntal else ""
        print(f"\n  COLUMNA: {profile_name} | H = {L_col_m} m | K = {K}{punt_str}")
        print(f"  {'-' * 65}")
        if usar_puntal:
            print(f"  Puntal: L_v={puntal_info['L_v']}m L_h={puntal_info['L_h']}m "
                  f"L_diag={puntal_info['L_diag']:.2f}m θ={puntal_info['theta_deg']:.1f}°")
            print(f"  H libre (base a nodo): {H_libre:.1f} m  |  K = {K}")
        print(f"  Carga axial última Pu:        {P_u:>10.2f} kgf")
        print(f"  Momento total Mu:            {M_u_total:>10.0f} kgf·cm")
        print(f"  KL/r = {KLr:.1f}  Fcr = {Fcr:.1f} kgf/cm²")
        print(f"  Pandeo (E3):    phiPn={phi_Pn:.0f}  ratio={ratio_pandeo:.3f}  "
              f"{'[OK]' if results['cumple_pandeo'] else '[NO]'}")
        print(f"  Flexión (F2):   Lb={Lb:.0f}cm  phiMn={phi_Mnx:.0f}  ratio={ratio_flex:.3f}  "
              f"{'[OK]' if results['cumple_flex'] else '[NO]'}")
        print(f"  Interacción {formula}: ratio={ratio_interaccion:.3f}  "
              f"{'[OK] CUMPLE' if cumple_interaccion else '[NO] NO CUMPLE'}")
        print(f"  Deriva lateral: δ={delta_lateral:.3f}cm  lim={delta_lim:.3f}cm  "
              f"ratio={ratio_deriva:.3f}  {'[OK]' if cumple_deriva else '[NO]'}")
        if usar_puntal:
            pr = puntal_results
            print(f"  Puntal {pr['perfil_puntal']}: F_u={pr['F_punt_u']:.0f}kgf  "
                  f"phiPn={pr['phi_Pn_punt']:.0f}kgf  ratio={pr['ratio_punt']:.3f}  "
                  f"{'[OK]' if pr['cumple_punt'] else '[NO]'}")

    return results


def run_all_columnas(verbose=True):
    """Ejecuta verificaciones para todos los perfiles candidatos de columnas."""
    candidatos = ["HEA 300", "HEA 400", "HEB 300", "HEB 360", "HEB 400"]

    if verbose:
        print(f"\n{'=' * 64}")
        print("CÁLCULO 3: COLUMNAS DEL PÓRTICO")
        print(f"{'=' * 64}")

    resultados = []
    for perfil in candidatos:
        r = calc_columna(perfil, L_col_m=STRUCTURE["H_col"], verbose=verbose)
        if r:
            resultados.append(r)

    if verbose:
        print(f"\n  {'Perfil':<10} {'Pandeo':>8} {'Flex':>8} "
              f"{'Interac':>8} {'Deriva':>8} {'Puntal':>8} {'Estado':>14}")
        print(f"  {'-' * 72}")
        for r in resultados:
            ok = (r['cumple_pandeo'] and r['cumple_flex'] and
                  r['cumple_interaccion'] and r['cumple_deriva'] and
                  r.get('cumple_punt', True))
            estado = "[OK] CUMPLE" if ok else "[NO] NO CUMPLE"
            punt_r = f"{r.get('ratio_punt', 0):.3f}" if r.get('usar_puntal') else "—"
            print(f"  {r['perfil']:<10} {r['ratio_pandeo']:>8.3f} {r['ratio_flex']:>8.3f} "
                  f"{r['ratio_interaccion']:>8.3f} {r['ratio_deriva']:>8.3f} "
                  f"{punt_r:>8} {estado:>14}")

        cumplen = [r for r in resultados if r['cumple_pandeo'] and r['cumple_flex'] and
                   r['cumple_interaccion'] and r['cumple_deriva'] and
                   r.get('cumple_punt', True)]
        if cumplen:
            sel = min(cumplen, key=lambda x: get_profile_by_name(x['perfil'])['w'])
            p = get_profile_by_name(sel['perfil'])
            print(f"\n  -> Columna seleccionada: {sel['perfil']} (peso: {p['w']} kgf/m)")
        else:
            print("\n  WARNING: Ningún perfil candidato cumple todas las verificaciones.")

    return resultados


if __name__ == "__main__":
    run_all_columnas(verbose=True)
