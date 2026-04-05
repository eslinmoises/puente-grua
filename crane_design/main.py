# ============================================================
# EJECUTOR PRINCIPAL -- PUENTE GRÚA 25 TON
# Norma: ANSI/AISC 360-10 (LRFD) | CMAA #70 Clase C
# ============================================================

import sys
import os

# Añadir el directorio del paquete al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from inputs import CRANE, STRUCTURE, STEEL_A36, CMAA_C, WHEEL_LOADS, RAIL
from profiles import HEA_PROFILES, HEB_PROFILES, IPE_PROFILES, UPN_PROFILES, get_profile_by_name
from calc_viga_puente import run_all_viga_puente, calc_viga_puente
from calc_viga_carrilera import run_all_viga_carrilera, calc_viga_carrilera
from calc_columna import run_all_columnas, calc_columna
from composite_section import iterate_all_sections

# Verificar que openpyxl esté disponible
try:
    import openpyxl
except ImportError:
    print("ERROR: openpyxl no está instalado.")
    print("  Ejecuta: pip install openpyxl")
    sys.exit(1)


def print_header():
    """Imprime el encabezado del programa."""
    print("\n" + "=" * 66)
    print("||  PUENTE GRUA 25 TON - RESUMEN DE VERIFICACIONES            ||")
    print("||  Norma: AISC 360-10 (LRFD) | CMAA Clase C | Acero A36     ||")
    print("=" * 66)


def main():
    """Ejecutor principal."""
    print_header()

    # --- Verificación de equilibrio global -----------------------
    total_carga = CRANE['Q'] + CRANE['W_carro'] + CRANE['W_puente']
    equilibrio = 2 * (WHEEL_LOADS['P_max'] + WHEEL_LOADS['P_min'])
    print(f"\n  Equilibrio global: 2*(P_max + P_min) = {equilibrio:.2f} kgf")
    print(f"  Q + W_carro + W_puente            = {total_carga:.2f} kgf")
    if abs(equilibrio - total_carga) < 1.0:
        print("  [OK] Equilibrio verificado")
    else:
        print(f"  WARNING: Discrepancia de {abs(equilibrio - total_carga):.2f} kgf")

    # --- CÁLCULO 1: VIGAS DEL PUENTE GRÚA ----------------------
    print("\n" + "=" * 66)
    print("||  CÁLCULO 1: VIGAS DEL PUENTE GRÚA                           ||")
    print("=" * 66)

    candidatos_vp = ["HEA 400", "HEB 400", "HEA 450", "HEB 360"]
    resultados_vp = []
    for perfil in candidatos_vp:
        r = calc_viga_puente(perfil, L_m=7.0, verbose=True)
        if r:
            resultados_vp.append(r)

    # Tabla comparativa VP
    print("\n  RESUMEN COMPARATIVO - VIGAS PUENTE")
    print("  " + "-" * 60)
    print(f"  {'Perfil':<10} {'Flex':>10} {'Corte':>10} {'Flecha':>10} {'Fatiga':>10} {'Estado':>10}")
    print("  " + "-" * 60)
    for r in resultados_vp:
        ok = (r['cumple_flex'] and r['cumple_corte'] and
              r['cumple_flecha'] and r['cumple_fatiga'])
        estado = "[OK] CUMPLE" if ok else "[NO] NO CUMPLE"
        max_ratio = max(r['ratio_flex'], r['ratio_corte'],
                        max(r['ratio_flecha'], r['ratio_flecha_abs']), r['ratio_fatiga'])
        print(f"  {r['perfil']:<10} {r['ratio_flex']:>10.3f} {r['ratio_corte']:>10.3f} "
              f"{max_ratio:>10.3f} {r['ratio_fatiga']:>10.3f} {estado:>10}")

    # Mejor perfil VP
    cumplen_vp = [r for r in resultados_vp if (r['cumple_flex'] and r['cumple_corte'] and
               r['cumple_flecha'] and r['cumple_fatiga'])]
    if cumplen_vp:
        best_vp = min(cumplen_vp, key=lambda x: get_profile_by_name(x['perfil'])['w'])
        print(f"\n  -> Perfil VP seleccionado: {best_vp['perfil']} "
              f"(ratio máximo: {best_vp['ratio_max']:.3f})")
    else:
        best_vp = resultados_vp[0] if resultados_vp else None
        print("\n  WARNING: Ningún perfil VP cumple todas las verificaciones.")

    # --- CÁLCULO 2: VIGAS CARRILERAS ----------------------------
    print("\n" + "=" * 66)
    print("||  CÁLCULO 2: VIGAS CARRILERAS                               ||")
    print("=" * 66)

    # Evaluar AMBOS escenarios de luz según el prompt
    luces_vc = [
        (STRUCTURE['L_ef_con_puntales'], "con puntales"),
        (STRUCTURE['L_vano_tipo'], "sin puntales"),
    ]

    resultados_vc_all = []
    best_vc = None

    for L_ef, desc in luces_vc:
        print(f"\n  Luz efectiva: {L_ef} m ({desc})")

        # Generar todas las secciones
        base_profiles = HEA_PROFILES + HEB_PROFILES + IPE_PROFILES
        todas_secciones = iterate_all_sections(base_profiles, UPN_PROFILES)
        print(f"  Total configuraciones evaluadas: {len(todas_secciones)}")

        resultados_vc = []
        for sec in todas_secciones:
            r = calc_viga_carrilera(sec, L_m=L_ef, verbose=False)
            resultados_vc.append(r)

        # Ordenar por ratio máximo
        resultados_vc.sort(key=lambda x: x['ratio_max'])
        resultados_vc_all.extend(resultados_vc)

        print(f"\n  TOP 10 CONFIGURACIONES - VIGAS CARRILERAS (L={L_ef}m, {desc})")
        print("  " + "-" * 75)
        print(f"  {'Perfil':<15} {'Tipo':<28} {'w':>6}  {'Ratio':>8}  {'Estado':>10}")
        print("  " + "-" * 75)
        for r in resultados_vc[:10]:
            ok = (r['cumple_biaxial'] and r['cumple_corte'] and
                  r['cumple_flecha_v'] and r['cumple_flecha_h'] and r['cumple_fatiga'] and
                  r.get('cumple_swb', True) and r.get('cumple_wy', True) and r.get('cumple_wc', True))
            estado = "[OK] CUMPLE" if ok else "[NO] NO CUMPLE"
            print(f"  {r['perfil']:<15} {r['tipo']:<28} {r['w']:>6.1f}  "
                  f"{r['ratio_max']:>8.3f}  {estado:>10}")

        # Mejor sección para este escenario
        cumplen_vc = [r for r in resultados_vc if (r['cumple_biaxial'] and r['cumple_corte'] and
                   r['cumple_flecha_v'] and r['cumple_flecha_h'] and r['cumple_fatiga'] and
                   r.get('cumple_swb', True) and r.get('cumple_wy', True) and r.get('cumple_wc', True))]
        if cumplen_vc:
            best = min(cumplen_vc, key=lambda x: x['w'])
            print(f"\n  -> Sección VC seleccionada ({desc}): {best['perfil']} "
                  f"({best['tipo']})")
            print(f"     Peso: {best['w']:.1f} kgf/m | Ratio máximo: {best['ratio_max']:.3f}")
            if best_vc is None or best['w'] < best_vc['w']:
                best_vc = best
        else:
            print(f"\n  WARNING: Ninguna configuración VC cumple ({desc}).")

    # --- CÁLCULO 3: COLUMNAS -----------------------------------
    print("\n" + "=" * 66)
    print("||  CÁLCULO 3: COLUMNAS DEL PÓRTICO                         ||")
    print("=" * 66)

    candidatos_col = ["HEA 300", "HEA 400", "HEB 300", "HEB 360", "HEB 400"]
    resultados_col = []
    for perfil in candidatos_col:
        r = calc_columna(perfil, L_col_m=8.0, verbose=True)
        if r:
            resultados_col.append(r)

    # Tabla comparativa COL
    print("\n  RESUMEN COMPARATIVO - COLUMNAS")
    print("  " + "-" * 65)
    print(f"  {'Perfil':<10} {'Pandeo':>10} {'Flex':>10} {'Interac':>12} {'Deriva':>10} {'Estado':>10}")
    print("  " + "-" * 65)
    for r in resultados_col:
        ok = (r['cumple_pandeo'] and r['cumple_flex'] and
              r['cumple_interaccion'] and r['cumple_deriva'])
        estado = "[OK] CUMPLE" if ok else "[NO] NO CUMPLE"
        print(f"  {r['perfil']:<10} {r['ratio_pandeo']:>10.3f} {r['ratio_flex']:>10.3f} "
              f"{r['ratio_interaccion']:>12.3f} {r['ratio_deriva']:>10.3f} {estado:>10}")

    # Mejor perfil COL
    cumplen_col = [r for r in resultados_col if (r['cumple_pandeo'] and r['cumple_flex'] and
               r['cumple_interaccion'] and r['cumple_deriva'])]
    if cumplen_col:
        best_col = min(cumplen_col, key=lambda x: get_profile_by_name(x['perfil'])['w'])
        print(f"\n  -> Columna seleccionada: {best_col['perfil']} "
              f"(ratio máximo: {best_col['ratio_max']:.3f})")
    else:
        best_col = resultados_col[0] if resultados_col else None
        print("\n  WARNING: Ningún perfil COL cumple todas las verificaciones.")

    # --- TABLA COMPARATIVA FINAL --------------------------------
    print("\n" + "=" * 66)
    print("||  RESUMEN FINAL - PERFILES SELECCIONADOS                   ||")
    print("=" * 66)
    print(f"  {'Elemento':<20} {'Perfil':<15} {'Ratio Max':>10}  {'Estado':>10}")
    print("  " + "-" * 58)
    if best_vp:
        ok = (best_vp['cumple_flex'] and best_vp['cumple_corte'] and
              best_vp['cumple_flecha'] and best_vp['cumple_fatiga'])
        print(f"  {'Viga Puente':<20} {best_vp['perfil']:<15} {best_vp['ratio_max']:>10.3f}  "
              f"{'[OK] CUMPLE' if ok else '[NO] NO CUMPLE':<10}")
    if best_vc:
        ok = (best_vc['cumple_biaxial'] and best_vc['cumple_corte'] and
              best_vc['cumple_flecha_v'] and best_vc['cumple_flecha_h'] and best_vc['cumple_fatiga'] and
              best_vc.get('cumple_swb', True) and best_vc.get('cumple_wy', True) and best_vc.get('cumple_wc', True))
        print(f"  {'Viga Carrilera':<20} {best_vc['perfil']:<15} {best_vc['ratio_max']:>10.3f}  "
              f"{'[OK] CUMPLE' if ok else '[NO] NO CUMPLE':<10}")
    if best_col:
        ok = (best_col['cumple_pandeo'] and best_col['cumple_flex'] and
              best_col['cumple_interaccion'] and best_col['cumple_deriva'])
        print(f"  {'Columna':<20} {best_col['perfil']:<15} {best_col['ratio_max']:>10.3f}  "
              f"{'[OK] CUMPLE' if ok else '[NO] NO CUMPLE':<10}")

    # --- EXPORTAR A EXCEL ---------------------------------------
    print("\n" + "=" * 66)
    print("||  EXPORTANDO A EXCEL...                                    ||")
    print("=" * 66)

    from export_excel import export_to_excel

    inputs_dict = {
        "Datos de Grúa": CRANE,
        "Estructura": STRUCTURE,
        "Riel": RAIL,
        "Acero A36": STEEL_A36,
        "Factores CMAA": CMAA_C,
        "Cargas por Rueda": WHEEL_LOADS,
    }

    output_file = "crane_design_25ton.xlsx"
    export_to_excel(output_file, resultados_vp, resultados_vc_all, resultados_col, inputs_dict)

    print(f"\n  Archivo generado: {output_file}")
    print("\n" + "=" * 66)
    print("  CÁLCULO COMPLETADO")
    print("=" * 66 + "\n")

    return {
        'vp': resultados_vp,
        'vc': resultados_vc_all,
        'col': resultados_col,
        'best_vp': best_vp,
        'best_vc': best_vc,
        'best_col': best_col,
    }


if __name__ == "__main__":
    main()
