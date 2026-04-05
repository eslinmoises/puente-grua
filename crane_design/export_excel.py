# ============================================================
# EXPORTACIÓN A EXCEL - MEMORIA DE CÁLCULO
# Formato: openpyxl
# ============================================================

try:
    import openpyxl
    from openpyxl.styles import (Font, PatternFill, Alignment, Border, Side,
                                  numbers)
    from openpyxl.utils import get_column_letter
except ImportError:
    print("ERROR: openpyxl no está instalado. Ejecuta: pip install openpyxl")
    raise

from inputs import WHEEL_LOADS


# ============================================================
# ESTILOS
# ============================================================

HEADER_FILL = PatternFill(start_color="00003399", end_color="00003399",
                          fill_type="solid")
HEADER_FONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
INPUT_FONT = Font(name="Arial", size=10, color="0000FF")  # azul
RESULT_FONT = Font(name="Arial", size=10, color="000000")  # negro
WARNING_FONT = Font(name="Arial", size=10, color="FF0000")  # rojo
BOLD_FONT = Font(name="Arial", size=10, bold=True)
NORMAL_FONT = Font(name="Arial", size=10)

LIGHT_GREEN = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
LIGHT_RED = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
LIGHT_YELLOW = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")

THIN_BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)


def set_header(ws, row, col, value, span=1):
    """Escribe una celda de encabezado con estilo."""
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = Alignment(horizontal='center', vertical='center',
                               wrap_text=True)
    cell.border = THIN_BORDER
    if span > 1:
        ws.merge_cells(start_row=row, start_column=col,
                       end_row=row, end_column=col + span - 1)
    return cell


def set_cell(ws, row, col, value, font=None, fill=None, align='left',
             border=True, number_format=None):
    """Escribe una celda con estilo."""
    cell = ws.cell(row=row, column=col, value=value)
    if font:
        cell.font = font
    else:
        cell.font = NORMAL_FONT
    if fill:
        cell.fill = fill
    if border:
        cell.border = THIN_BORDER
    if align == 'center':
        cell.alignment = Alignment(horizontal='center')
    elif align == 'right':
        cell.alignment = Alignment(horizontal='right')
    else:
        cell.alignment = Alignment(horizontal='left')
    if number_format:
        cell.number_format = number_format
    return cell


def set_input(ws, row, col, value, number_format=None):
    """Celda de dato de entrada (azul)."""
    return set_cell(ws, row, col, value, font=INPUT_FONT,
                    number_format=number_format)


def set_result(ws, row, col, value, cumple=None, number_format=None):
    """Celda de resultado con color según estado."""
    if cumple is True:
        fill = LIGHT_GREEN
    elif cumple is False:
        fill = LIGHT_RED
    else:
        fill = None
    return set_cell(ws, row, col, value, font=RESULT_FONT,
                    fill=fill, number_format=number_format)


def auto_fit(ws, min_width=8, max_width=50):
    """Ajusta ancho de columnas al contenido."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            except:
                pass
        adjusted_width = min(max(max_len + 2, min_width), max_width)
        ws.column_dimensions[col_letter].width = adjusted_width


def freeze_top_row(ws):
    """Congela la primera fila."""
    ws.freeze_panes = "A2"


# ============================================================
# HOJA: INPUTS
# ============================================================

def create_inputs_sheet(wb, inputs_dict):
    """Crea la hoja INPUTS con todos los datos de entrada."""
    ws = wb.create_sheet("INPUTS")

    # Título
    ws.merge_cells('A1:D1')
    cell = ws['A1']
    cell.value = "MEMORIA DE CÁLCULO — PUENTE GRÚA 25 TON"
    cell.font = Font(name="Arial", size=14, bold=True)
    cell.alignment = Alignment(horizontal='center')

    ws.merge_cells('A2:D2')
    cell = ws['A2']
    cell.value = "Norma: ANSI/AISC 360-10 (LRFD) | CMAA #70 Clase C | Acero A36"
    cell.font = Font(name="Arial", size=11, italic=True)
    cell.alignment = Alignment(horizontal='center')

    row = 4
    for section_name, section_data in inputs_dict.items():
        set_header(ws, row, 1, section_name, span=2)
        row += 1
        for key, value in section_data.items():
            set_cell(ws, row, 1, key, font=BOLD_FONT)
            set_input(ws, row, 2, value)
            row += 1
        row += 1

    freeze_top_row(ws)
    auto_fit(ws)
    return ws


# ============================================================
# HOJA: CALC_1_VP
# ============================================================

def create_calc1_sheet(wb, results):
    """Crea la hoja CALC_1_VP - Vigas del Puente Grúa."""
    ws = wb.create_sheet("CALC_1_VP")

    ws.merge_cells('A1:F1')
    cell = ws['A1']
    cell.value = "CÁLCULO 1: VIGAS DEL PUENTE GRÚA"
    cell.font = Font(name="Arial", size=13, bold=True)
    cell.alignment = Alignment(horizontal='center')

    row = 3
    for r in results:
        # Encabezado del perfil
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        set_header(ws, row, 1, f"Perfil: {r['perfil']} | L = {r['L_m']} m", span=6)
        row += 1

        # Tabla de verificaciones
        headers = ["Verificación", "Referencia", "Demanda", "Capacidad", "Ratio", "Estado"]
        for i, h in enumerate(headers, 1):
            set_header(ws, row, i, h)
        row += 1

        # Datos
        verifications = [
            ("Flexión Mx", "AISC F2", r['M_u'], r['phi_Mnx'], r['ratio_flex'], r['cumple_flex']),
            ("Cortante", "AISC G2", r['V_u'], r['phi_Vn'], r['ratio_corte'], r['cumple_corte']),
            ("Flecha vertical", "CMAA Cl.C", r['delta_total'], r['delta_lim_cm'], r['ratio_flecha'], r['cumple_flecha']),
            ("Fatiga Cat.B", "AISC App.3", r['Delta_F'], r['Fsr'], r['ratio_fatiga'], r['cumple_fatiga']),
        ]

        for v in verifications:
            set_cell(ws, row, 1, v[0])
            set_cell(ws, row, 2, v[1])
            set_cell(ws, row, 3, v[2], align='right', number_format='#,##0.0')
            set_cell(ws, row, 4, v[3], align='right', number_format='#,##0.0')
            set_cell(ws, row, 5, v[4], align='right', number_format='0.000')
            set_result(ws, row, 6, "[OK] CUMPLE" if v[5] else "[NO] NO CUMPLE", cumple=v[5])
            row += 1

        row += 2

    freeze_top_row(ws)
    auto_fit(ws)
    return ws


# ============================================================
# HOJA: CALC_2_VC
# ============================================================

def create_calc2_sheet(wb, results):
    """Crea la hoja CALC_2_VC - Vigas Carrileras."""
    ws = wb.create_sheet("CALC_2_VC")

    ws.merge_cells('A1:G1')
    cell = ws['A1']
    cell.value = "CÁLCULO 2: VIGAS CARRILERAS"
    cell.font = Font(name="Arial", size=13, bold=True)
    cell.alignment = Alignment(horizontal='center')

    row = 3
    for r in results:
        perfil_label = f"{r['perfil']} | {r['tipo']}"
        if r['upn'] != '—':
            perfil_label += f" + {r['upn']}"
        perfil_label += f" | L = {r['L_m']} m"

        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        set_header(ws, row, 1, perfil_label, span=7)
        row += 1

        headers = ["Verificación", "Ref.", "Demanda", "Capacidad", "Ratio", "Limite", "Estado"]
        for i, h in enumerate(headers, 1):
            set_header(ws, row, i, h)
        row += 1

        verifications = [
            ("Clasificación", "AISC B4", "—", "Compacta" if r['compact'] else "No compacta", "—", "—", r['compact']),
            ("Flexión Biaxial", "AISC H1-1b", "—", "—", r['ratio_biaxial'], "≤ 1.0", r['cumple_biaxial']),
            ("Corte", "AISC G2", r['V_u'], r['phi_Vn'], r['ratio_corte'], "—", r['cumple_corte']),
            ("Sidesway Buckling", "AISC J10.4", "—", "—", r['ratio_swb'], "≤ 1.0", r['cumple_swb']),
            ("Web Yielding", "AISC J10.2", "—", "—", r['ratio_wy'], "≤ 1.0", r['cumple_wy']),
            ("Web Crippling", "AISC J10.3", "—", "—", r['ratio_wc'], "≤ 1.0", r['cumple_wc']),
            ("Flecha vertical", "CMAA Cl.C", f"{r['delta_v']:.3f} cm", f"{r['delta_v_lim']:.3f} cm", max(r['ratio_flecha_v'], r['ratio_flecha_abs']), "L/600", r['cumple_flecha_v']),
            ("Flecha horizontal", "CMAA Cl.C", f"{r['delta_h']:.3f} cm", f"{r['delta_h_lim']:.3f} cm", r['ratio_flecha_h'], "L/400", r['cumple_flecha_h']),
            ("Fatiga Cat.B", "AISC App.3", f"{r['Delta_F']:.2f}", f"{r['Fsr']:.2f}", r['ratio_fatiga'], "—", r['cumple_fatiga']),
        ]

        for v in verifications:
            set_cell(ws, row, 1, v[0])
            set_cell(ws, row, 2, v[1])
            set_cell(ws, row, 3, v[2])
            set_cell(ws, row, 4, v[3])
            set_cell(ws, row, 5, v[4], align='right')
            set_cell(ws, row, 6, v[5])
            set_result(ws, row, 7, "[OK] CUMPLE" if v[6] else "[NO] NO CUMPLE", cumple=v[6])
            row += 1

        row += 2

    freeze_top_row(ws)
    auto_fit(ws)
    return ws


# ============================================================
# HOJA: CALC_3_COL
# ============================================================

def create_calc3_sheet(wb, results):
    """Crea la hoja CALC_3_COL - Columnas."""
    ws = wb.create_sheet("CALC_3_COL")

    ws.merge_cells('A1:F1')
    cell = ws['A1']
    cell.value = "CÁLCULO 3: COLUMNAS DEL PÓRTICO"
    cell.font = Font(name="Arial", size=13, bold=True)
    cell.alignment = Alignment(horizontal='center')

    row = 3
    for r in results:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        set_header(ws, row, 1, f"Perfil: {r['perfil']} | H = {r['L_col_m']} m | K = {r['K']}", span=6)
        row += 1

        headers = ["Verificación", "Referencia", "Demanda", "Capacidad", "Ratio", "Estado"]
        for i, h in enumerate(headers, 1):
            set_header(ws, row, i, h)
        row += 1

        verifications = [
            ("Pandeo flexión", "AISC E3", r['P_u'], r['phi_Pn'], r['ratio_pandeo'], r['cumple_pandeo']),
            ("Flexión Mx", "AISC F2", r['M_u_total'], r['phi_Mnx'], r['ratio_flex'], r['cumple_flex']),
            ("Interacción", f"AISC {r['formula_interaccion']}", "—", "—", r['ratio_interaccion'], r['cumple_interaccion']),
            ("Deriva lateral", "H/400", r['delta_lateral'], r['delta_lim'], r['ratio_deriva'], r['cumple_deriva']),
        ]

        for v in verifications:
            set_cell(ws, row, 1, v[0])
            set_cell(ws, row, 2, v[1])
            set_cell(ws, row, 3, v[2], align='right', number_format='#,##0.0')
            set_cell(ws, row, 4, v[3], align='right', number_format='#,##0.0')
            set_cell(ws, row, 5, v[4], align='right', number_format='0.000')
            set_result(ws, row, 6, "[OK] CUMPLE" if v[5] else "[NO] NO CUMPLE", cumple=v[5])
            row += 1

        row += 2

    freeze_top_row(ws)
    auto_fit(ws)
    return ws


# ============================================================
# HOJA: RESUMEN
# ============================================================

def create_resumen_sheet(wb, all_results):
    """Crea la hoja RESUMEN con tabla comparativa final."""
    ws = wb.create_sheet("RESUMEN")

    ws.merge_cells('A1:F1')
    cell = ws['A1']
    cell.value = "RESUMEN DE VERIFICACIONES — PUENTE GRÚA 25 TON"
    cell.font = Font(name="Arial", size=13, bold=True)
    cell.alignment = Alignment(horizontal='center')

    row = 3
    set_header(ws, row, 1, "Cálculo", span=1)
    set_header(ws, row, 2, "Elemento", span=1)
    set_header(ws, row, 3, "Perfil", span=1)
    set_header(ws, row, 4, "Peso (kgf/m)", span=1)
    set_header(ws, row, 5, "Ratio Max", span=1)
    set_header(ws, row, 6, "Estado", span=1)
    row += 1

    calc_labels = ["VP - Viga Puente", "VC - Viga Carrilera", "COL - Columna"]

    for i, (label, results) in enumerate(zip(calc_labels, all_results)):
        if not results:
            continue
        # Mejor perfil
        cumplen = [r for r in results if r.get('cumple_flex', False) and r.get('cumple_corte', False)]
        if label.startswith("VP"):
            cumplen = [r for r in results if r.get('cumple_flex') and r.get('cumple_corte') and
                       r.get('cumple_flecha') and r.get('cumple_fatiga')]
            if cumplen:
                best = min(cumplen, key=lambda x: x.get('perfil', ''))
            else:
                best = results[0] if results else None
        elif label.startswith("VC"):
            cumplen = [r for r in results if r.get('cumple_biaxial') and r.get('cumple_corte') and
                       r.get('cumple_flecha_v') and r.get('cumple_flecha_h') and r.get('cumple_fatiga')]
            if cumplen:
                best = min(cumplen, key=lambda x: x.get('w', 999))
            else:
                best = results[0] if results else None
        else:
            cumplen = [r for r in results if r.get('cumple_pandeo') and r.get('cumple_flex') and
                       r.get('cumple_interaccion') and r.get('cumple_deriva')]
            if cumplen:
                best = min(cumplen, key=lambda x: x.get('perfil', ''))
            else:
                best = results[0] if results else None

        if best:
            estado = "[OK] CUMPLE"
            ratio = best.get('ratio_max', best.get('ratio_flex', 0))
            perfil = best.get('perfil', '?')
            peso = best.get('w', best.get('perfil', '?'))
            if isinstance(peso, str):
                peso_str = perfil
                perfil_nombre = perfil
            else:
                peso_str = f"{peso}"
                perfil_nombre = perfil
        else:
            estado = "[NO] NO CUMPLE"
            ratio = 999
            perfil_nombre = "—"
            peso_str = "—"

        set_cell(ws, row, 1, label)
        set_cell(ws, row, 2, "Perfil seleccionado")
        set_cell(ws, row, 3, perfil_nombre)
        set_cell(ws, row, 4, peso_str)
        set_cell(ws, row, 5, f"{ratio:.3f}" if ratio != 999 else "—", align='right')
        set_result(ws, row, 6, estado, cumple=(estado == "[OK] CUMPLE"))
        row += 1

    freeze_top_row(ws)
    auto_fit(ws)
    return ws


# ============================================================
# HOJA: CARGAS_ROBOT
# ============================================================

def create_cargas_robot_sheet(wb, crane_data, wheel_loads):
    """Crea la hoja CARGAS_ROBOT con cargas para modelo Robot."""
    ws = wb.create_sheet("CARGAS_ROBOT")

    ws.merge_cells('A1:E1')
    cell = ws['A1']
    cell.value = "CARGAS PARA MODELO ROBOT — PUENTE GRÚA 25 TON"
    cell.font = Font(name="Arial", size=12, bold=True)
    cell.alignment = Alignment(horizontal='center')

    row = 3
    headers = ["Caso", "Tipo", "Descripción", "Valor (kgf)", "Unidad"]
    for i, h in enumerate(headers, 1):
        set_header(ws, row, i, h)
    row += 1

    # CP - Cargas Permanentes
    cp_cases = [
        ("CP1", "CP", "Peso propio puente grúa", crane_data['W_puente'], "kgf"),
        ("CP2", "CP", "Peso propio vigas carrileras", "—", "kgf/m"),
        ("CP3", "CP", "Peso riel", wheel_loads['P_max'] * 0, "kgf/m"),
        ("CP4", "CP", "Peso accesorios", crane_data.get('w_acces', 55), "kgf/m"),
    ]

    for case in cp_cases:
        set_cell(ws, row, 1, case[0])
        set_cell(ws, row, 2, case[1])
        set_cell(ws, row, 3, case[2])
        set_cell(ws, row, 4, case[3])
        set_cell(ws, row, 5, case[4])
        row += 1

    row += 1

    # CV - Cargas Variables
    cv_cases = [
        ("CV1", "CV", "Carga máxima por rueda ( servicio)", wheel_loads['P_max'], "kgf"),
        ("CV2", "CV", "Carga mínima por rueda (servicio)", wheel_loads['P_min'], "kgf"),
        ("CV3", "CV", "Carga impacto vertical (+25%)", wheel_loads['P_max'] * 1.25, "kgf"),
        ("CV4", "CV", "Fuerza lateral por rueda", wheel_loads['P_max'] * 0.2, "kgf"),
    ]

    for case in cv_cases:
        set_cell(ws, row, 1, case[0])
        set_cell(ws, row, 2, case[1])
        set_cell(ws, row, 3, case[2])
        set_cell(ws, row, 4, case[3], number_format='#,##0.0')
        set_cell(ws, row, 5, case[4])
        row += 1

    freeze_top_row(ws)
    auto_fit(ws)
    return ws


# ============================================================
# FUNCIÓN PRINCIPAL DE EXPORTACIÓN
# ============================================================

def export_to_excel(filename, results_vp, results_vc, results_col,
                    inputs_dict=None):
    """
    Genera el archivo Excel con todas las hojas de la memoria de cálculo.

    Args:
        filename: nombre del archivo de salida (.xlsx)
        results_vp: resultados de calc_viga_puente
        results_vc: resultados de calc_viga_carrilera
        results_col: resultados de calc_columna
        inputs_dict: dict con datos de entrada para la hoja INPUTS
    """
    wb = openpyxl.Workbook()
    # Eliminar hoja por defecto
    wb.remove(wb.active)

    # Crear hojas
    if inputs_dict:
        create_inputs_sheet(wb, inputs_dict)

    create_calc1_sheet(wb, results_vp)
    create_calc2_sheet(wb, results_vc)
    create_calc3_sheet(wb, results_col)
    create_resumen_sheet(wb, [results_vp, results_vc, results_col])

    # Hoja de cargas Robot
    crane_data = {"W_puente": 5500, "w_acces": 55}
    create_cargas_robot_sheet(wb, crane_data, WHEEL_LOADS)

    wb.save(filename)
    print(f"\n  Excel exportado: {filename}")
    return wb
