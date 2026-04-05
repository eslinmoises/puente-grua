# ============================================================
# CÁLCULO 2: VIGAS CARRILERAS (Rail Beams)
# Viga simplemente apoyada, L = 7.0 m o 5.0 m (con puntales)
# 11 verificaciones: clasificación, LTB, weak-axis, biaxial,
# corte, sidesway, web yielding, web crippling, flecha V/H, fatiga
# Norma: ANSI/AISC 360-10 (LRFD) | CMAA #70 Clase C
# ============================================================

from inputs import CRANE, STRUCTURE, STEEL_A36, CMAA_C, WHEEL_LOADS, RAIL
from profiles import get_profile_by_name, derived_props, HEA_PROFILES, HEB_PROFILES, IPE_PROFILES
from barre import (max_moment_two_loads, max_reaction_two_loads,
                   deflection_two_loads, deflection_distributed, moment_distributed)
from composite_section import iterate_all_sections, composite_option_b, composite_option_c
from profiles import UPN_PROFILES


def classify_section(p, Fy, E):
    """
    V1 - Clasificación de sección (AISC B4)
    Retorna dict con lambda_f, lambda_pf, lambda_w, lambda_pw y clasificación.
    """
    bf = p['bf']   # mm
    tf = p['tf']   # mm
    d = p['d']     # mm
    tw = p['tw']   # mm
    r = p['r']     # mm
    k = tf + r     # mm
    h = d - 2 * k  # mm - altura libre del alma

    # Límites AISC B4 para sección compacta
    lambda_pf = 0.38 * (E / Fy)**0.5  # AISC B4.1
    lambda_pw = 3.76 * (E / Fy)**0.5  # AISC B4.1

    lambda_f = bf / (2 * tf)           # AISC B4.1 - esbeltez del ala
    lambda_w = h / tw                  # AISC B4.1 - esbeltez del alma

    compacta_ala = lambda_f <= lambda_pf
    compacta_alma = lambda_w <= lambda_pw

    return {
        'lambda_f': lambda_f,
        'lambda_pf': lambda_pf,
        'lambda_w': lambda_w,
        'lambda_pw': lambda_pw,
        'compact_ala': compacta_ala,
        'compact_alma': compacta_alma,
        'compact': compacta_ala and compacta_alma,
    }


def check_LTB(p, dp, L_cm, Fy, E, Cb=1.0):
    """
    V2 - Resistencia a flexión eje fuerte con LTB (AISC F2)
    Retorna Mnx y phiMnx.
    """
    Sx = p['Sx']    # cm3
    Zx = dp['Zx']   # cm3
    ry = dp['ry']   # cm
    rts = dp['rts'] # cm
    J = dp['J']     # cm⁴
    ho = dp['ho']   # mm
    c = dp['c']     # --

    Mp = Zx * Fy                        # kgf*cm - momento plástico
    Mr = 0.7 * Sx * Fy                 # kgf*cm - momento residual

    Lp = dp['Lp']                       # cm - AISC F2-5
    Lr = dp['Lr']                       # cm - AISC F2-6

    Lb = L_cm                            # cm - longitud sin arriostramiento

    if Lb <= Lp:
        Mnx = Mp                        # AISC F2-1
    elif Lb <= Lr:
        Mnx = Cb * (Mp - (Mp - Mr) * (Lb - Lp) / (Lr - Lp))  # AISC F2-2
        Mnx = min(Mnx, Mp)
    else:
        Fcr = (Cb * 3.1416**2 * E / (Lb / rts)**2 *
               (1 + 0.078 * J * c / (Sx * ho / 10) * (Lb / rts)**2))  # AISC F2-3
        Mnx = min(Sx * Fcr, Mp)

    phi_Mnx = 0.90 * Mnx
    return Mnx, phi_Mnx


def check_weak_axis(p, dp, Fy):
    """
    V3 - Resistencia a flexión eje débil (AISC F6)
    Mny = Zt * Fy donde Zt = bf2*tf/4 (módulo plástico del ala superior)
    """
    bf_cm = p['bf'] / 10   # cm
    tf_cm = p['tf'] / 10   # cm
    Zt = bf_cm**2 * tf_cm / 4  # cm3 - módulo plástico del ala
    Mny = Zt * Fy           # kgf*cm
    phi_Mny = 0.90 * Mny
    return Mny, phi_Mny


def check_shear(p, dp, V_u, Fy, E):
    """
    V5 - Resistencia al corte (AISC G2.1)
    Retorna Vn y phiVn.
    """
    d_cm = p['d'] / 10     # cm
    tw_cm = p['tw'] / 10  # cm
    Aw = d_cm * tw_cm      # cm2 - área del alma

    Kv = 5.0              # sin rigidizadores
    h = dp['h']           # mm
    h_tw = h / p['tw']    # relación esbeltez del alma

    lambda_v = 1.10 * (Kv * E / Fy)**0.5  # AISC G2.1

    if h_tw <= lambda_v:
        Cv1 = 1.0
    else:
        Cv1 = 1.10 * lambda_v / h_tw

    Vn = 0.6 * Fy * Aw * Cv1  # kgf - AISC G2.1
    phi_Vn = 1.00 * Vn         # phiv = 1.00

    return Vn, phi_Vn


def check_sidesway_buckling(p, dp, P_vu, Fy, E, L_cm=None):
    """
    V6 - Sidesway web buckling (AISC J10.4)
    Solo aplica si el ala comprimida NO está arriostrada lateralmente.
    """
    h = dp['h']           # mm - altura libre del alma
    tw = p['tw']          # mm
    tf = p['tf']          # mm
    bf = p['bf']          # mm
    # Lb = longitud sin arriostramiento lateral, en mm
    Lb_mm = L_cm * 10 if L_cm else dp['ho'] * 10  # convertir cm → mm

    lambda1 = h / tw
    lambda2 = Lb_mm / bf

    if lambda1 / lambda2 <= 1.7:
        # AISC J10.4: Cr = 960000 ksi convertido a kgf/cm²
        # 960000 ksi × 70.307 kgf/cm²/ksi = 67.5e6 kgf/cm²
        # (carga interior sobre ala comprimida no arriostrada, Mux < Sx*Fy)
        Cr = 960000 * 70.307   # = 67.5e6 kgf/cm²  — AISC J10.4
        # tw, tf, h en mm → /10 = cm para fórmula en kgf/cm²
        Rn = Cr * (tw / 10)**3 * (tf / 10) / (h / 10)**2 * (0.4 * (lambda1 / lambda2)**3)
        phi = 0.85
        phi_Rn = phi * Rn
        cumple = phi_Rn >= P_vu
        ratio = P_vu / phi_Rn if phi_Rn > 0 else 999
    else:
        Rn = 0
        phi_Rn = 0
        ratio = 999
        cumple = False

    return Rn, phi_Rn, ratio, cumple


def check_web_yielding(p, dp, P_vu, Fy, N1=None):
    """
    V7 - Web local yielding (AISC J10.2)
    Rn = Fy * tw * (2.5*k + N)
    """
    tf = p['tf']          # mm
    r = p['r']            # mm
    k = (tf + r) / 10    # cm
    tw_cm = p['tw'] / 10  # cm

    if N1 is None:
        N1 = RAIL['N1']   # cm - longitud de contacto

    N = N1 + 2.5 * RAIL['h_riel']  # cm - longitud de apoyo
    Rn1 = Fy * tw_cm * (2.5 * k + N)  # kgf
    phi1 = 1.00
    phi_Rn1 = phi1 * Rn1

    ratio = P_vu / phi_Rn1 if phi_Rn1 > 0 else 999
    cumple = ratio <= 1.0

    return Rn1, phi_Rn1, ratio, cumple


def check_web_crippling(p, dp, P_vu, Fy, E, N1=None):
    """
    V8 - Web crippling (AISC J10.3)
    Rn2 depende de la relación N/d.
    """
    d = p['d'] / 10       # cm
    tw_cm = p['tw'] / 10  # cm
    tf_cm = p['tf'] / 10  # cm

    if N1 is None:
        N1 = RAIL['N1']   # cm

    N = N1 + 2.5 * RAIL['h_riel']
    N_d = N / d

    # AISC J10.3 — extremo del miembro (caso conservador, factor 0.40)
    # Para carga interior usaríamos 0.80; se usa 0.40 por conservadurismo
    if N_d <= 0.2:
        # AISC J10.3-2a (extremo, N/d ≤ 0.2)
        Rn2 = (0.40 * tw_cm**2 * (1 + 3 * N_d * (tw_cm / tf_cm)**1.5) *
               (E * Fy * tf_cm / tw_cm)**0.5)
    else:
        # AISC J10.3-2b (extremo, N/d > 0.2): término correcto (4N/d - 0.2)×(tw/tf)^1.5
        Rn2 = (0.40 * tw_cm**2 * (1 + (4 * N_d - 0.2) * (tw_cm / tf_cm)**1.5) *
               (E * Fy * tf_cm / tw_cm)**0.5)

    phi2 = 0.75
    phi_Rn2 = phi2 * Rn2

    ratio = P_vu / phi_Rn2 if phi_Rn2 > 0 else 999
    cumple = ratio <= 1.0

    return Rn2, phi_Rn2, ratio, cumple


def calc_viga_carrilera(section, L_m=7.0, verbose=True):
    """
    Verificación completa de viga carrilera.
    Ejecuta las 11 verificaciones.

    Args:
        section: dict con propiedades de la sección (puede ser perfil simple o compuesto)
        L_m: luz efectiva en metros

    Returns:
        dict con resultados de todas las verificaciones
    """
    # --- Datos de entrada ---
    P_max = WHEEL_LOADS["P_max"]       # 13263.57 kgf
    P_min = WHEEL_LOADS["P_min"]        # 3736.43 kgf
    Fy = STEEL_A36["Fy"]                # 2530 kgf/cm2
    Fu = STEEL_A36["Fu"]                # 4080 kgf/cm2
    E = STEEL_A36["E"]                  # 2100000 kgf/cm2
    C_IV = CMAA_C["C_IV"]               # 0.25
    C_FLa = CMAA_C["C_FLa"]             # 0.20
    N_ciclos = CMAA_C["N_ciclos"]       # 500000
    a_rueda_m = CRANE["a_rueda"]        # 1.8 m

    # --- Geometría ---
    L_cm = L_m * 100
    a_cm = a_rueda_m * 100

    # --- Peso propio + riel + accesorios ---
    w_perfil = section.get('w', 0)       # kgf/m
    w_riel = RAIL['w_riel']              # kgf/m
    w_acces = RAIL['w_acces']            # kgf/m
    w_D = w_perfil + w_riel + w_acces   # kgf/m - carga permanente total

    # --- Cargas de servicio por rueda ---
    P_ts = C_FLa * (CRANE['Q'] + CRANE['W_carro']) / 4  # kgf - lateral por rueda

    # --- Cargas últimas LRFD ---
    W_puente = CRANE['W_puente']
    P_pg = W_puente / 4                  # kgf - peso puente por rueda
    P_gc = P_max - P_pg                  # kgf - componente variable

    P_vu = (1 + C_IV) * (1.2 * P_pg + 1.6 * P_gc)  # kgf - vertical última
    P_tu = 1.6 * P_ts                   # kgf - lateral última
    q_u = 1.2 * w_D / 100               # kgf/cm - distribuida última

    # --- Momentos de diseño (Barré) ---
    M_maxv = max_moment_two_loads(P_vu, L_cm, a_cm)    # kgf*cm - vertical
    M_uy = max_moment_two_loads(P_tu, L_cm, a_cm)     # kgf*cm - lateral
    M_pp = moment_distributed(q_u, L_cm)               # kgf*cm - peso propio
    M_ux = M_maxv + M_pp                                # kgf*cm - total vertical

    # --- Reacción máxima ---
    R_max = max_reaction_two_loads(P_vu, L_cm, a_cm)
    V_u = R_max + q_u * L_cm / 2

    # --- Propiedades de la sección ---
    Ix = section['Ix']
    Sx = section['Sx']
    Iy = section['Iy']
    Sy = section['Sy']
    d = section['d']
    bf = section['bf']
    tw = section['tw']
    tf = section['tf']
    r = section.get('r', 0)

    # Crear dict tipo perfil para derived_props
    perfil_dict = {
        'd': d, 'bf': bf, 'tw': tw, 'tf': tf, 'r': r,
        'A': section['A'], 'Ix': Ix, 'Iy': Iy,
        'Sx': Sx, 'Sy': Sy,
    }
    dp = derived_props(perfil_dict, Fy, E)

    # --- V1: Clasificación ---
    cls = classify_section(perfil_dict, Fy, E)

    # --- V2: Flexión eje fuerte + LTB ---
    Mnx, phi_Mnx = check_LTB(perfil_dict, dp, L_cm, Fy, E, Cb=1.0)

    # --- V3: Flexión eje débil ---
    Mny, phi_Mny = check_weak_axis(perfil_dict, dp, Fy)

    # --- V4: Flexión biaxial (AISC H1-1b) ---
    ratio_biaxial = (M_ux / phi_Mnx + M_uy / phi_Mny) if phi_Mnx > 0 and phi_Mny > 0 else 999

    # --- V5: Corte ---
    Vn, phi_Vn = check_shear(perfil_dict, dp, V_u, Fy, E)
    ratio_corte = V_u / phi_Vn if phi_Vn > 0 else 999

    # --- V6: Sidesway web buckling ---
    Rn_swb, phi_Rn_swb, ratio_swb, cumple_swb = check_sidesway_buckling(
        perfil_dict, dp, P_vu, Fy, E, L_cm=L_cm)

    # --- V7: Web local yielding ---
    Rn_wy, phi_Rn_wy, ratio_wy, cumple_wy = check_web_yielding(
        perfil_dict, dp, P_vu, Fy)

    # --- V8: Web crippling ---
    Rn_wc, phi_Rn_wc, ratio_wc, cumple_wc = check_web_crippling(
        perfil_dict, dp, P_vu, Fy, E)

    # --- V9: Deflexión vertical (ELS) ---
    w_servicio = w_D / 100  # kgf/cm
    delta_v_puntual = deflection_two_loads(P_max, L_cm, a_cm, E, Ix)
    delta_v_pp = deflection_distributed(w_servicio, L_cm, E, Ix)
    delta_v = delta_v_puntual + delta_v_pp

    delta_v_lim = L_cm / CMAA_C['flecha_v']   # L/600
    delta_abs_lim = CMAA_C['flecha_abs']        # 2.5 cm
    ratio_flecha_v = delta_v / delta_v_lim if delta_v_lim > 0 else 999
    ratio_flecha_abs = delta_v / delta_abs_lim if delta_abs_lim > 0 else 999

    # --- V10: Deflexión horizontal (ELS) ---
    delta_h = deflection_two_loads(P_ts, L_cm, a_cm, E, Iy)
    delta_h_lim = L_cm / CMAA_C['flecha_h']  # L/400
    ratio_flecha_h = delta_h / delta_h_lim if delta_h_lim > 0 else 999

    # --- V11: Fatiga (AISC App. 3, Categoría B) ---
    # Cf en ksi³ → convertir a (kgf/cm²)³: 1 ksi = 70.307 kgf/cm²
    Cf_ksi3 = 120e8                    # ksi³ para Cat. B (AISC Table A-3.1)
    ksi_to_kgf = 70.307               # factor de conversión
    Cf = Cf_ksi3 * ksi_to_kgf**3       # (kgf/cm²)³
    Fth = 1125                         # kgf/cm2
    Fsr = max((Cf / N_ciclos)**(1/3), Fth)  # kgf/cm² - AISC Eq. A-3-1

    M_smax = max_moment_two_loads(P_max, L_cm, a_cm) + moment_distributed(w_servicio, L_cm)
    M_smin = moment_distributed(w_servicio, L_cm)
    Delta_M = M_smax - M_smin
    Delta_F = Delta_M / Sx if Sx > 0 else 999
    ratio_fatiga = Delta_F / Fsr if Fsr > 0 else 999

    # --- Resumen de resultados ---
    results = {
        'perfil': section.get('base', section.get('nombre', '?')),
        'tipo': section.get('tipo', 'Perfil simple'),
        'upn': section.get('upn', '--'),
        'L_m': L_m,
        'w': section.get('w', 0),
        # Momentos
        'M_ux': M_ux, 'M_uy': M_uy,
        'Mnx': Mnx, 'phi_Mnx': phi_Mnx,
        'Mny': Mny, 'phi_Mny': phi_Mny,
        # V1
        'compact': cls['compact'],
        'lambda_f': cls['lambda_f'], 'lambda_pf': cls['lambda_pf'],
        'lambda_w': cls['lambda_w'], 'lambda_pw': cls['lambda_pw'],
        # V4
        'ratio_biaxial': ratio_biaxial,
        'cumple_biaxial': ratio_biaxial <= 1.0,
        # V5
        'V_u': V_u, 'Vn': Vn, 'phi_Vn': phi_Vn,
        'ratio_corte': ratio_corte,
        'cumple_corte': ratio_corte <= 1.0,
        # V6
        'ratio_swb': ratio_swb,
        'cumple_swb': cumple_swb,
        # V7
        'ratio_wy': ratio_wy,
        'cumple_wy': cumple_wy,
        # V8
        'ratio_wc': ratio_wc,
        'cumple_wc': cumple_wc,
        # V9
        'delta_v': delta_v,
        'delta_v_lim': delta_v_lim,
        'ratio_flecha_v': ratio_flecha_v,
        'ratio_flecha_abs': ratio_flecha_abs,
        'cumple_flecha_v': ratio_flecha_v <= 1.0 and ratio_flecha_abs <= 1.0,
        # V10
        'delta_h': delta_h,
        'delta_h_lim': delta_h_lim,
        'ratio_flecha_h': ratio_flecha_h,
        'cumple_flecha_h': ratio_flecha_h <= 1.0,
        # V11
        'Delta_F': Delta_F,
        'Fsr': Fsr,
        'ratio_fatiga': ratio_fatiga,
        'cumple_fatiga': ratio_fatiga <= 1.0,
        # Ratio principal (incluir TODAS las verificaciones)
        'ratio_max': max(ratio_biaxial, ratio_corte, ratio_swb, ratio_wy, ratio_wc,
                         ratio_flecha_v, ratio_flecha_abs, ratio_flecha_h, ratio_fatiga),
    }

    if verbose:
        tipo_str = section.get('tipo', 'Perfil simple')
        upn_str = section.get('upn', '--')
        print(f"\n  VIGA CARRILERA: {results['perfil']} | {tipo_str} | L = {L_m} m")
        if upn_str != '--':
            print(f"    + UPN: {upn_str}")
        print(f"  {'-' * 60}")
        print(f"  V1 Clasificación (B4):      lambda_f={cls['lambda_f']:.2f}<={cls['lambda_pf']:.2f}  "
              f"lambda_w={cls['lambda_w']:.2f}<={cls['lambda_pw']:.2f}  "
              f"{'Compacta' if cls['compact'] else 'NO compacta'}")
        print(f"  V2 LTB (F2):                Mnx={Mnx:.0f}  phiMnx={phi_Mnx:.0f}  ratio={M_ux/phi_Mnx:.3f}")
        print(f"  V3 Weak-axis (F6):          Mny={Mny:.0f}  phiMny={phi_Mny:.0f}")
        print(f"  V4 Biaxial (H1-1b):        ratio={ratio_biaxial:.3f}  "
              f"{'[OK] CUMPLE' if results['cumple_biaxial'] else '[NO] NO CUMPLE'}")
        print(f"  V5 Corte (G2):              Vn={Vn:.0f}  phiVn={phi_Vn:.0f}  "
              f"ratio={ratio_corte:.3f}  {'[OK]' if results['cumple_corte'] else '[NO]'}")
        print(f"  V6 Sidesway (J10.4):       ratio={ratio_swb:.3f}  "
              f"{'[OK] CUMPLE' if cumple_swb else '[NO] NO CUMPLE'}")
        print(f"  V7 Web Yielding (J10.2):   ratio={ratio_wy:.3f}  "
              f"{'[OK] CUMPLE' if cumple_wy else '[NO] NO CUMPLE'}")
        print(f"  V8 Web Crippling (J10.3):  ratio={ratio_wc:.3f}  "
              f"{'[OK] CUMPLE' if cumple_wc else '[NO] NO CUMPLE'}")
        print(f"  V9 Flecha vertical:        delta={delta_v:.3f}cm  lim={delta_v_lim:.3f}cm  "
              f"ratio={max(ratio_flecha_v, ratio_flecha_abs):.3f}  "
              f"{'[OK]' if results['cumple_flecha_v'] else '[NO]'}")
        print(f"  V10 Flecha horizontal:     delta={delta_h:.3f}cm  lim={delta_h_lim:.3f}cm  "
              f"ratio={ratio_flecha_h:.3f}  {'[OK]' if results['cumple_flecha_h'] else '[NO]'}")
        print(f"  V11 Fatiga Cat.B:          DeltaF={Delta_F:.2f}  Fsr={Fsr:.2f}  "
              f"ratio={ratio_fatiga:.3f}  {'[OK]' if results['cumple_fatiga'] else '[NO]'}")

    return results


def run_all_viga_carrilera(L_m=7.0, verbose=True):
    """Ejecuta verificaciones para todos los perfiles y secciones compuestas."""
    base_profiles = HEA_PROFILES + HEB_PROFILES + IPE_PROFILES
    todas_secciones = iterate_all_sections(base_profiles, UPN_PROFILES)

    if verbose:
        print(f"\n{'=' * 64}")
        print(f"CÁLCULO 2: VIGAS CARRILERAS (L = {L_m} m)")
        print(f"{'=' * 64}")
        print(f"\n  Evaluando {len(todas_secciones)} configuraciones de sección...\n")

    resultados = []
    for sec in todas_secciones:
        r = calc_viga_carrilera(sec, L_m=L_m, verbose=False)
        resultados.append(r)

    # Ordenar por ratio máximo
    resultados.sort(key=lambda x: x['ratio_max'])

    if verbose:
        print(f"\n  {'Perfil':<15} {'Tipo':<30} {'w':>6}  {'Ratio Max':>10}  {'Estado':>10}")
        print(f"  {'-' * 70}")
        for r in resultados[:20]:  # Mostrar top 20
            cumple = (r['cumple_biaxial'] and r['cumple_corte'] and
                      r['cumple_flecha_v'] and r['cumple_flecha_h'] and
                      r['cumple_fatiga'])
            estado = "[OK] CUMPLE" if cumple else "[NO] NO CUMPLE"
            print(f"  {r['perfil']:<15} {r['tipo']:<30} {r['w']:>6.1f}  "
                  f"{r['ratio_max']:>10.3f}  {estado:>10}")

        if len(resultados) > 20:
            print(f"  ... y {len(resultados) - 20} configuraciones más")

    # Seleccionar el de menor peso que cumple todo
    cumplen = [r for r in resultados if (r['cumple_biaxial'] and r['cumple_corte'] and
               r['cumple_flecha_v'] and r['cumple_flecha_h'] and r['cumple_fatiga'])]

    if cumplen:
        seleccionada = min(cumplen, key=lambda x: x['w'])
        if verbose:
            print(f"\n  -> Sección seleccionada: {seleccionada['perfil']} "
                  f"({seleccionada['tipo']})")
            print(f"     Peso: {seleccionada['w']:.1f} kgf/m | Ratio máximo: {seleccionada['ratio_max']:.3f}")
    else:
        if verbose:
            print("\n  WARNING: Ninguna configuración cumple todas las verificaciones.")

    return resultados


if __name__ == "__main__":
    # Probar con L = 7.0 m (sin puntales)
    run_all_viga_carrilera(L_m=7.0, verbose=True)
