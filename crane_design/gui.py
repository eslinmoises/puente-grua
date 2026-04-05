# ============================================================
# INTERFAZ GRÁFICA — PUENTE GRÚA 25 TON
# Ventana de inputs + Nota de cálculo formateada + Cargas Robot
# Tkinter (sin dependencias externas)
# ============================================================

import sys
import os
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from inputs import CRANE, STRUCTURE, RAIL, STEEL_A36, CMAA_C, WHEEL_LOADS, PUNTAL
from profiles import (HEA_PROFILES, HEB_PROFILES, IPE_PROFILES, UPN_PROFILES,
                       get_profile_by_name, derived_props)
from calc_viga_puente import calc_viga_puente
from calc_viga_carrilera import calc_viga_carrilera
from calc_columna import calc_columna
from composite_section import iterate_all_sections
from calc_robot_loads import calc_cargas_robot

# ============================================================
# COLORES Y ESTILOS
# ============================================================
BG_MAIN    = "#1e1e2e"
BG_FRAME   = "#2a2a3e"
BG_INPUT   = "#363650"
BG_HEADER  = "#0d47a1"
BG_RESULTS = "#1a1a2a"
FG_MAIN    = "#e0e0e0"
FG_LABEL   = "#b0b0cc"
FG_INPUT   = "#ffffff"
FG_HEADER  = "#ffffff"
FG_OK      = "#4caf50"
FG_FAIL    = "#f44336"
FG_WARN    = "#ff9800"
FG_FORMULA = "#64b5f6"
FG_VALUE   = "#ce93d8"
FG_SECTION = "#ffd54f"
FG_UNIT    = "#80cbc4"
FG_ROBOT   = "#80deea"
ACCENT       = "#5c6bc0"
ACCENT_HOVER = "#7986cb"
FONT_MAIN    = ("Segoe UI", 10)
FONT_LABEL   = ("Segoe UI", 9)
FONT_HEADER  = ("Segoe UI", 11, "bold")
FONT_TITLE   = ("Segoe UI", 14, "bold")
FONT_MONO    = ("Consolas", 10)
FONT_MONO_SM = ("Consolas", 9)
FONT_REPORT  = ("Consolas", 10)

# Perfiles candidatos por defecto para cada cálculo
DEFAULT_VP  = {"HEA 360", "HEA 400", "HEA 450", "HEB 360", "HEB 400"}
DEFAULT_COL = {"HEA 300", "HEA 400", "HEB 300", "HEB 360", "HEB 400"}


class CraneDesignGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Puente Grúa 25 ton — Cálculo Estructural AISC 360-10 (LRFD)")
        self.root.geometry("1500x960")
        self.root.minsize(1200, 700)
        self.root.configure(bg=BG_MAIN)

        self.vars = {}
        self.profile_checks = {"vp": {}, "col": {}}   # {perfil_nombre: BooleanVar}
        self.results = None

        self._setup_styles()
        self._build_ui()

    # =========================================================
    # ESTILOS
    # =========================================================
    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Main.TFrame",    background=BG_MAIN)
        style.configure("Card.TFrame",    background=BG_FRAME)
        style.configure("Header.TLabel",  background=BG_HEADER, foreground=FG_HEADER,
                         font=FONT_HEADER, padding=(10, 6))
        style.configure("Section.TLabel", background=BG_FRAME, foreground=FG_SECTION,
                         font=("Segoe UI", 10, "bold"), padding=(0, 4))
        style.configure("Field.TLabel",   background=BG_FRAME, foreground=FG_LABEL,
                         font=FONT_LABEL, padding=(0, 2))
        style.configure("Unit.TLabel",    background=BG_FRAME, foreground=FG_UNIT,
                         font=("Segoe UI", 8), padding=(2, 2))
        style.configure("Title.TLabel",   background=BG_MAIN, foreground=FG_MAIN,
                         font=FONT_TITLE, padding=(10, 8))
        style.configure("Main.TNotebook", background=BG_MAIN)
        style.configure("Main.TNotebook.Tab", font=("Segoe UI", 10), padding=(12, 6))

    # =========================================================
    # CONSTRUCCIÓN DE UI
    # =========================================================
    def _build_ui(self):
        ttk.Label(self.root,
                  text="⚙  PUENTE GRÚA — Cálculo Estructural",
                  style="Title.TLabel").pack(fill="x", padx=10, pady=(5, 0))
        ttk.Label(self.root,
                  text="Norma: ANSI/AISC 360-10 (LRFD) | CMAA #70 Clase C | Acero A36",
                  style="Title.TLabel",
                  font=("Segoe UI", 9)).pack(fill="x", padx=10, pady=(0, 5))

        paned = ttk.PanedWindow(self.root, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=10, pady=5)

        # ---- PANEL IZQUIERDO: INPUTS ----
        left_frame = tk.Frame(paned, bg=BG_MAIN, width=500)
        paned.add(left_frame, weight=1)

        canvas   = tk.Canvas(left_frame, bg=BG_MAIN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=canvas.yview)
        self.inputs_frame = tk.Frame(canvas, bg=BG_MAIN)
        self.inputs_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.inputs_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self._build_input_sections()

        # Botones
        btn_frame = tk.Frame(left_frame, bg=BG_MAIN)
        btn_frame.pack(fill="x", pady=10, padx=5)

        tk.Button(btn_frame, text="▶  CALCULAR",
                   font=("Segoe UI", 12, "bold"),
                   bg=ACCENT, fg="#fff",
                   activebackground=ACCENT_HOVER, activeforeground="#fff",
                   relief="flat", cursor="hand2", padx=20, pady=8,
                   command=self._run_calculation).pack(fill="x", pady=(0, 5))

        tk.Button(btn_frame, text="📄  Exportar Excel",
                   font=("Segoe UI", 10),
                   bg="#388e3c", fg="#fff",
                   activebackground="#2e7d32", activeforeground="#fff",
                   relief="flat", cursor="hand2", padx=12, pady=5,
                   command=self._export_excel).pack(fill="x")

        # ---- PANEL DERECHO: RESULTADOS (Notebook) ----
        right_frame = tk.Frame(paned, bg=BG_MAIN)
        paned.add(right_frame, weight=2)

        nb = ttk.Notebook(right_frame, style="Main.TNotebook")
        nb.pack(fill="both", expand=True)

        # Tab 1: Nota de cálculo
        tab_calc = tk.Frame(nb, bg=BG_RESULTS)
        nb.add(tab_calc, text="  Nota de Cálculo  ")

        tk.Label(tab_calc, text="  NOTA DE CÁLCULO",
                  bg=BG_HEADER, fg=FG_HEADER, font=FONT_HEADER,
                  anchor="w", padx=10, pady=6).pack(fill="x")

        self.results_text = tk.Text(
            tab_calc, bg=BG_RESULTS, fg=FG_MAIN,
            font=FONT_REPORT, wrap="none",
            insertbackground=FG_MAIN, relief="flat",
            padx=15, pady=10, spacing1=1, spacing3=1)
        ys1 = ttk.Scrollbar(tab_calc, orient="vertical",   command=self.results_text.yview)
        xs1 = ttk.Scrollbar(tab_calc, orient="horizontal", command=self.results_text.xview)
        self.results_text.configure(yscrollcommand=ys1.set, xscrollcommand=xs1.set)
        ys1.pack(side="right",  fill="y")
        xs1.pack(side="bottom", fill="x")
        self.results_text.pack(fill="both", expand=True)

        # Tab 2: Cargas Robot
        tab_robot = tk.Frame(nb, bg=BG_RESULTS)
        nb.add(tab_robot, text="  Cargas Robot SA  ")

        tk.Label(tab_robot, text="  CARGAS PARA ROBOT STRUCTURAL ANALYSIS",
                  bg="#004d40", fg="#e0f2f1", font=FONT_HEADER,
                  anchor="w", padx=10, pady=6).pack(fill="x")

        self.robot_text = tk.Text(
            tab_robot, bg=BG_RESULTS, fg=FG_MAIN,
            font=FONT_REPORT, wrap="none",
            insertbackground=FG_MAIN, relief="flat",
            padx=15, pady=10, spacing1=1, spacing3=1)
        ys2 = ttk.Scrollbar(tab_robot, orient="vertical",   command=self.robot_text.yview)
        xs2 = ttk.Scrollbar(tab_robot, orient="horizontal", command=self.robot_text.xview)
        self.robot_text.configure(yscrollcommand=ys2.set, xscrollcommand=xs2.set)
        ys2.pack(side="right",  fill="y")
        xs2.pack(side="bottom", fill="x")
        self.robot_text.pack(fill="both", expand=True)

        # Configurar tags de formato — Nota de Cálculo
        self._configure_tags(self.results_text)

        # Configurar tags de formato — Robot
        self._configure_tags(self.robot_text)
        self.robot_text.tag_configure("robot_h", font=("Consolas", 11, "bold"),
                                       foreground=FG_ROBOT, spacing1=8, spacing3=3)
        self.robot_text.tag_configure("robot_tbl", font=FONT_MONO_SM, foreground="#b2ebf2")
        self.robot_text.tag_configure("robot_key", font=("Consolas", 10, "bold"),
                                       foreground=FG_SECTION)

        self._show_welcome()
        self._show_robot_welcome()

    def _configure_tags(self, widget):
        widget.tag_configure("title",       font=("Consolas", 14, "bold"),
                              foreground=FG_SECTION, spacing1=10, spacing3=5)
        widget.tag_configure("h1",          font=("Consolas", 12, "bold"),
                              foreground="#90caf9", spacing1=8, spacing3=3)
        widget.tag_configure("h2",          font=("Consolas", 11, "bold"),
                              foreground=FG_SECTION, spacing1=6, spacing3=2)
        widget.tag_configure("h3",          font=("Consolas", 10, "bold"),
                              foreground="#b0bec5", spacing1=4, spacing3=2)
        widget.tag_configure("formula",     font=("Consolas", 9),  foreground=FG_FORMULA)
        widget.tag_configure("value",       font=("Consolas", 10, "bold"), foreground=FG_VALUE)
        widget.tag_configure("ok",          font=("Consolas", 10, "bold"), foreground=FG_OK)
        widget.tag_configure("fail",        font=("Consolas", 10, "bold"), foreground=FG_FAIL)
        widget.tag_configure("warn",        font=("Consolas", 10),         foreground=FG_WARN)
        widget.tag_configure("unit",        font=("Consolas", 9),          foreground=FG_UNIT)
        widget.tag_configure("line",        font=("Consolas", 10),         foreground="#546e7a")
        widget.tag_configure("table_header",font=("Consolas", 10, "bold"),
                              foreground="#90caf9", background="#1e2a3a")
        widget.tag_configure("table_ok",    font=("Consolas", 10), foreground=FG_OK)
        widget.tag_configure("table_fail",  font=("Consolas", 10), foreground=FG_FAIL)
        widget.tag_configure("normal",      font=FONT_REPORT,       foreground=FG_MAIN)
        widget.tag_configure("dimmed",      font=("Consolas", 9),   foreground="#607d8b")
        widget.tag_configure("separator",   font=("Consolas", 10),  foreground="#37474f")

    # =========================================================
    # SECCIONES DE INPUT
    # =========================================================
    def _build_input_sections(self):
        parent = self.inputs_frame

        # --- GRÚA ---
        self._section_header(parent, "🏗️  DATOS DE LA GRÚA")
        f = self._card(parent)
        self._input_row(f, "Q",        "Capacidad nominal",          CRANE["Q"],        "kgf")
        self._input_row(f, "W_carro",  "Peso carro + polipasto",     CRANE["W_carro"],  "kgf")
        self._input_row(f, "W_puente", "Peso del puente grúa",       CRANE["W_puente"], "kgf")
        self._input_row(f, "S_grua",   "Luz del puente (entre rieles)", CRANE["S_grua"], "m")
        self._input_row(f, "e_min",    "Dist. mín. gancho-riel",     CRANE["e_min"],    "m")
        self._input_row(f, "a_rueda",  "Wheelbase testera (carrilera)", CRANE["a_rueda"], "m")
        self._input_row(f, "a_carro",  "Wheelbase carro (viga puente)", CRANE.get("a_carro", 1.2), "m")
        self._combo_row(f, "clase_CMAA", "Clasificación CMAA",
                         ["A", "B", "C", "D", "E", "F"], CRANE["clase_CMAA"])

        # --- ESTRUCTURA ---
        self._section_header(parent, "🏢  ESTRUCTURA DE SOPORTE")
        f = self._card(parent)
        self._input_row(f, "L_nave",             "Longitud total nave",        STRUCTURE["L_nave"],             "m")
        self._input_row(f, "N_vanos",            "Número de vanos",            STRUCTURE["N_vanos"],            "—")
        self._input_row(f, "L_vano_tipo",        "Luz vano tipo",              STRUCTURE["L_vano_tipo"],        "m")
        self._input_row(f, "L_vano_ext",         "Luz vanos extremos",         STRUCTURE["L_vano_ext"],         "m")
        self._input_row(f, "H_col",              "Altura columnas",            STRUCTURE["H_col"],              "m")
        self._checkbox_row(f, "puntales",        "Vano con puntales (V.C.)",   STRUCTURE["puntales"])
        self._input_row(f, "L_ef_con_puntales",  "Luz efectiva V.C. c/puntales", STRUCTURE["L_ef_con_puntales"], "m")

        # --- PUNTALES DE RODILLA ---
        self._section_header(parent, "📐  PUNTALES DE RODILLA (COLUMNA)")
        f = self._card(parent)
        self._checkbox_row(f, "puntal_activo", "Activar puntal de rodilla", PUNTAL["activo"])
        todos = [p["nombre"] for p in HEA_PROFILES + HEB_PROFILES + IPE_PROFILES + UPN_PROFILES]
        self._combo_row(f, "perfil_puntal", "Perfil del puntal", todos, PUNTAL["perfil"])
        self._input_row(f, "L_v",       "Longitud vertical L_v",     PUNTAL["L_v"],    "m")
        self._input_row(f, "L_h",       "Longitud horizontal L_h",   PUNTAL["L_h"],    "m")
        self._combo_row(f, "tipo_union","Tipo de unión",
                         ["soldada", "atornillada"], PUNTAL["tipo_union"])

        # --- RIEL ---
        self._section_header(parent, "🛤️  RIEL")
        f = self._card(parent)
        self._combo_row(f, "tipo_riel", "Tipo de riel",
                         ["barra_maciza", "riel_ferroviario"], RAIL["tipo"])
        self._input_row(f, "h_riel",   "Altura del riel",        RAIL["h_riel"],   "cm")
        self._input_row(f, "b_riel",   "Ancho del riel",         RAIL["b_riel"],   "cm")
        self._input_row(f, "w_riel",   "Peso del riel",          RAIL["w_riel"],   "kgf/m")
        self._input_row(f, "N1",       "Long. contacto rueda",   RAIL["N1"],       "cm")
        self._input_row(f, "w_acces",  "Peso accesorios",        RAIL["w_acces"],  "kgf/m")

        # --- MATERIAL ---
        self._section_header(parent, "🔩  ACERO A36")
        f = self._card(parent)
        self._input_row(f, "Fy", "Esfuerzo de fluencia", STEEL_A36["Fy"], "kgf/cm²")
        self._input_row(f, "Fu", "Esfuerzo último",      STEEL_A36["Fu"], "kgf/cm²")
        self._input_row(f, "E",  "Módulo elasticidad",   STEEL_A36["E"],  "kgf/cm²")

        # --- FACTORES CMAA ---
        self._section_header(parent, "📐  FACTORES CMAA CLASE C")
        f = self._card(parent)
        self._input_row(f, "C_IV",      "Factor impacto vertical",       CMAA_C["C_IV"],      "—")
        self._input_row(f, "C_FLa",     "Factor lateral",                CMAA_C["C_FLa"],     "—")
        self._input_row(f, "C_FLo",     "Factor longitudinal (frenado)", CMAA_C["C_FLo"],     "—")
        self._input_row(f, "flecha_v",  "Límite flecha vertical (L/n)",  CMAA_C["flecha_v"],  "—")
        self._input_row(f, "flecha_h",  "Límite flecha horizontal (L/n)",CMAA_C["flecha_h"],  "—")
        self._input_row(f, "flecha_abs","Flecha absoluta máxima",        CMAA_C["flecha_abs"],"cm")
        self._input_row(f, "N_ciclos",  "Ciclos vida útil (fatiga)",     CMAA_C["N_ciclos"],  "—")

        # --- SELECCIÓN DE PERFILES VP ---
        self._section_header(parent, "📋  PERFILES — VIGA PUENTE (VP)")
        f = self._card(parent)
        tk.Label(f, text="  Seleccionar perfiles a verificar:", bg=BG_FRAME,
                  fg=FG_LABEL, font=FONT_LABEL).pack(anchor="w", padx=8, pady=(4, 2))
        self._profile_checkbox_group(f, "vp",
            HEA_PROFILES + HEB_PROFILES,
            DEFAULT_VP)

        # --- SELECCIÓN DE PERFILES COL ---
        self._section_header(parent, "📋  PERFILES — COLUMNAS (COL)")
        f = self._card(parent)
        tk.Label(f, text="  Seleccionar perfiles a verificar:", bg=BG_FRAME,
                  fg=FG_LABEL, font=FONT_LABEL).pack(anchor="w", padx=8, pady=(4, 2))
        self._profile_checkbox_group(f, "col",
            HEA_PROFILES + HEB_PROFILES,
            DEFAULT_COL)

        # --- PASO CARGAS ROBOT ---
        self._section_header(parent, "🤖  CARGAS ROBOT SA")
        f = self._card(parent)
        self._input_row(f, "paso_robot", "Paso de malla (posición)", 0.25, "m")

    # =========================================================
    # HELPERS DE INPUTS
    # =========================================================
    def _section_header(self, parent, text):
        tk.Label(parent, text=text, bg=BG_HEADER, fg=FG_HEADER,
                  font=("Segoe UI", 10, "bold"), anchor="w",
                  padx=10, pady=5).pack(fill="x", padx=5, pady=(10, 0))

    def _card(self, parent):
        f = tk.Frame(parent, bg=BG_FRAME,
                      highlightbackground="#3a3a5a", highlightthickness=1)
        f.pack(fill="x", padx=5, pady=(0, 2))
        return f

    def _input_row(self, parent, key, label, default, unit):
        row = tk.Frame(parent, bg=BG_FRAME)
        row.pack(fill="x", padx=10, pady=1)
        tk.Label(row, text=label, bg=BG_FRAME, fg=FG_LABEL,
                  font=FONT_LABEL, width=28, anchor="w").pack(side="left")
        var = tk.StringVar(value=str(default))
        self.vars[key] = var
        tk.Entry(row, textvariable=var, bg=BG_INPUT, fg=FG_INPUT,
                  font=FONT_MAIN, insertbackground=FG_INPUT,
                  relief="flat", width=13, justify="right").pack(side="left", padx=(5, 3))
        tk.Label(row, text=unit, bg=BG_FRAME, fg=FG_UNIT,
                  font=("Segoe UI", 8), width=8, anchor="w").pack(side="left")

    def _combo_row(self, parent, key, label, options, default):
        row = tk.Frame(parent, bg=BG_FRAME)
        row.pack(fill="x", padx=10, pady=1)
        tk.Label(row, text=label, bg=BG_FRAME, fg=FG_LABEL,
                  font=FONT_LABEL, width=28, anchor="w").pack(side="left")
        var = tk.StringVar(value=str(default))
        self.vars[key] = var
        ttk.Combobox(row, textvariable=var, values=options,
                      width=12, state="readonly",
                      font=FONT_MAIN).pack(side="left", padx=(5, 3))

    def _checkbox_row(self, parent, key, label, default):
        row = tk.Frame(parent, bg=BG_FRAME)
        row.pack(fill="x", padx=10, pady=1)
        var = tk.BooleanVar(value=default)
        self.vars[key] = var
        tk.Checkbutton(row, text=label, variable=var,
                        bg=BG_FRAME, fg=FG_LABEL, selectcolor=BG_INPUT,
                        font=FONT_LABEL, activebackground=BG_FRAME,
                        activeforeground=FG_MAIN).pack(anchor="w")

    def _profile_checkbox_group(self, parent, key, profiles, defaults):
        """Crea un grupo de checkboxes para selección múltiple de perfiles."""
        grid = tk.Frame(parent, bg=BG_FRAME)
        grid.pack(fill="x", padx=8, pady=(0, 6))
        col = 0
        row = 0
        for p in profiles:
            name = p["nombre"]
            var = tk.BooleanVar(value=(name in defaults))
            self.profile_checks[key][name] = var
            cb = tk.Checkbutton(grid, text=name, variable=var,
                                  bg=BG_FRAME, fg=FG_LABEL,
                                  selectcolor=BG_INPUT, font=("Segoe UI", 8),
                                  activebackground=BG_FRAME, activeforeground=FG_MAIN)
            cb.grid(row=row, column=col, sticky="w", padx=4, pady=1)
            col += 1
            if col >= 4:
                col = 0
                row += 1

    # =========================================================
    # LECTURA DE INPUTS
    # =========================================================
    def _read_inputs(self):
        try:
            CRANE["Q"]          = float(self.vars["Q"].get())
            CRANE["W_carro"]    = float(self.vars["W_carro"].get())
            CRANE["W_puente"]   = float(self.vars["W_puente"].get())
            CRANE["S_grua"]     = float(self.vars["S_grua"].get())
            CRANE["e_min"]      = float(self.vars["e_min"].get())
            CRANE["a_rueda"]    = float(self.vars["a_rueda"].get())
            CRANE["a_carro"]    = float(self.vars["a_carro"].get())
            CRANE["clase_CMAA"] = self.vars["clase_CMAA"].get()

            STRUCTURE["L_nave"]            = float(self.vars["L_nave"].get())
            STRUCTURE["N_vanos"]           = int(float(self.vars["N_vanos"].get()))
            STRUCTURE["L_vano_tipo"]       = float(self.vars["L_vano_tipo"].get())
            STRUCTURE["L_vano_ext"]        = float(self.vars["L_vano_ext"].get())
            STRUCTURE["H_col"]             = float(self.vars["H_col"].get())
            STRUCTURE["puntales"]          = self.vars["puntales"].get()
            STRUCTURE["L_ef_con_puntales"] = float(self.vars["L_ef_con_puntales"].get())

            PUNTAL["activo"]     = self.vars["puntal_activo"].get()
            PUNTAL["perfil"]     = self.vars["perfil_puntal"].get()
            PUNTAL["L_v"]        = float(self.vars["L_v"].get())
            PUNTAL["L_h"]        = float(self.vars["L_h"].get())
            PUNTAL["tipo_union"] = self.vars["tipo_union"].get()

            RAIL["tipo"]    = self.vars["tipo_riel"].get()
            RAIL["h_riel"]  = float(self.vars["h_riel"].get())
            RAIL["b_riel"]  = float(self.vars["b_riel"].get())
            RAIL["w_riel"]  = float(self.vars["w_riel"].get())
            RAIL["N1"]      = float(self.vars["N1"].get())
            RAIL["w_acces"] = float(self.vars["w_acces"].get())

            STEEL_A36["Fy"] = float(self.vars["Fy"].get())
            STEEL_A36["Fu"] = float(self.vars["Fu"].get())
            STEEL_A36["E"]  = float(self.vars["E"].get())

            CMAA_C["C_IV"]      = float(self.vars["C_IV"].get())
            CMAA_C["C_FLa"]     = float(self.vars["C_FLa"].get())
            CMAA_C["C_FLo"]     = float(self.vars["C_FLo"].get())
            CMAA_C["flecha_v"]  = float(self.vars["flecha_v"].get())
            CMAA_C["flecha_h"]  = float(self.vars["flecha_h"].get())
            CMAA_C["flecha_abs"]= float(self.vars["flecha_abs"].get())
            CMAA_C["N_ciclos"]  = int(float(self.vars["N_ciclos"].get()))

            # Recalcular WHEEL_LOADS con los nuevos inputs
            Q  = CRANE["Q"];  Wc = CRANE["W_carro"]
            Wp = CRANE["W_puente"]
            S  = CRANE["S_grua"]; e = CRANE["e_min"]
            R_cerca = (Q + Wc) * (S - e) / S + Wp / 2
            R_lejos = (Q + Wc) * e / S       + Wp / 2
            WHEEL_LOADS["P_max"] = R_cerca / 2
            WHEEL_LOADS["P_min"] = R_lejos / 2
            WHEEL_LOADS["P_sed"] = Wp / 4

            return True
        except ValueError as ex:
            messagebox.showerror("Error de entrada", f"Valor numérico inválido:\n{ex}")
            return False

    def _get_selected_profiles(self, key):
        """Retorna lista de nombres de perfiles seleccionados para VP o COL."""
        return [name for name, var in self.profile_checks[key].items() if var.get()]

    # =========================================================
    # CÁLCULO PRINCIPAL
    # =========================================================
    def _run_calculation(self):
        if not self._read_inputs():
            return

        # ---- Limpiar paneles ----
        self.results_text.delete("1.0", "end")
        self.robot_text.delete("1.0", "end")

        # ========= NOTA DE CÁLCULO =========
        rt = self.results_text
        self._w(rt, "\n  MEMORIA DE CÁLCULO\n", "title")
        self._w(rt, f"  ESTRUCTURA DE SOPORTE — PUENTE GRÚA "
                    f"{CRANE['Q']/1000:.0f} TON\n", "h1")
        self._w(rt, "═" * 72 + "\n", "line")
        self._w(rt, f"  Norma: ANSI/AISC 360-10 (LRFD)\n", "dimmed")
        self._w(rt, f"  CMAA #70 Clase {CRANE['clase_CMAA']}\n", "dimmed")
        self._w(rt, f"  Acero: A36 (Fy = {STEEL_A36['Fy']} kgf/cm²)\n\n", "dimmed")

        # ---- 1. Datos de entrada ----
        self._write_section(rt, "1. DATOS DE ENTRADA")
        self._write_input_table(rt)

        # ---- 2. Cargas por rueda ----
        self._write_section(rt, "2. CARGAS POR RUEDA (Estática de la grúa)")
        self._write_wheel_loads(rt)

        # ---- 3. Cálculo 1: Viga Puente ----
        self._write_section(rt, "3. CÁLCULO 1: VIGAS DEL PUENTE GRÚA")
        perfiles_vp = self._get_selected_profiles("vp")
        if not perfiles_vp:
            self._w(rt, "  ⚠ Ningún perfil VP seleccionado.\n", "warn")
            perfiles_vp = []

        resultados_vp = []
        for perfil in perfiles_vp:
            r = calc_viga_puente(perfil, L_m=CRANE["S_grua"], verbose=False)
            if r:
                resultados_vp.append(r)
                self._write_vp_detail(rt, r)

        if resultados_vp:
            self._write_comparison_table_vp(rt, resultados_vp)

        # ---- 4. Cálculo 2: Vigas Carrileras ----
        self._write_section(rt, "4. CÁLCULO 2: VIGAS CARRILERAS")
        luces_vc = []
        if STRUCTURE["puntales"]:
            luces_vc.append((STRUCTURE["L_ef_con_puntales"], "con puntales"))
        luces_vc.append((STRUCTURE["L_vano_tipo"], "sin puntales"))

        resultados_vc_all = []
        for idx, (L_ef, desc) in enumerate(luces_vc):
            self._write_h3(rt, f"4.{idx+1}. Luz efectiva L = {L_ef} m ({desc})")
            base_profiles = HEA_PROFILES + HEB_PROFILES + IPE_PROFILES
            todas = iterate_all_sections(base_profiles, UPN_PROFILES)
            resultados_vc = []
            for sec in todas:
                r = calc_viga_carrilera(sec, L_m=L_ef, verbose=False)
                resultados_vc.append(r)
            resultados_vc.sort(key=lambda x: x["ratio_max"])
            resultados_vc_all.extend(resultados_vc)

            self._write_comparison_table_vc(rt, resultados_vc[:15], L_ef, desc)

            cumplen = [r for r in resultados_vc if self._vc_cumple(r)]
            if cumplen:
                best = min(cumplen, key=lambda x: x["w"])
                self._write_vc_detail(rt, best)
            else:
                self._w(rt, "\n  ⚠ Ninguna configuración cumple todas las verificaciones\n", "warn")

        # ---- 5. Cálculo 3: Columnas ----
        self._write_section(rt, "5. CÁLCULO 3: COLUMNAS DEL PÓRTICO")
        perfiles_col = self._get_selected_profiles("col")
        if not perfiles_col:
            self._w(rt, "  ⚠ Ningún perfil COL seleccionado.\n", "warn")

        resultados_col = []
        for perfil in perfiles_col:
            r = calc_columna(perfil, L_col_m=STRUCTURE["H_col"], verbose=False)
            if r:
                resultados_col.append(r)
                self._write_col_detail(rt, r)

        if resultados_col:
            self._write_comparison_table_col(rt, resultados_col)

        # ---- 6. Resumen final ----
        self._write_section(rt, "6. RESUMEN FINAL")
        self._write_final_summary(rt, resultados_vp, resultados_vc_all, resultados_col)

        # ========= CARGAS ROBOT =========
        paso = float(self.vars.get("paso_robot", tk.StringVar(value="0.25")).get()
                     if "paso_robot" in self.vars else 0.25)
        try:
            paso = float(self.vars["paso_robot"].get())
        except Exception:
            paso = 0.25

        robot_data = calc_cargas_robot(paso_m=paso)
        self._write_robot_section(robot_data)

        # Guardar para exportación
        self.results = {
            "vp": resultados_vp,
            "vc": resultados_vc_all,
            "col": resultados_col,
            "robot": robot_data,
        }

        self.results_text.see("1.0")
        self.robot_text.see("1.0")

    # =========================================================
    # HELPERS DE ESCRITURA (compartidos)
    # =========================================================
    def _w(self, widget, text, tag="normal"):
        widget.insert("end", text, tag)

    def _write_section(self, w, text):
        self._w(w, f"\n{'━' * 72}\n", "separator")
        self._w(w, f"  {text}\n", "h2")
        self._w(w, f"{'━' * 72}\n\n", "separator")

    def _write_h3(self, w, text):
        self._w(w, f"\n  ── {text} ──\n\n", "h3")

    def _write_calc(self, w, label, formula, value, unit=""):
        self._w(w, f"  {label:<35s}", "normal")
        if formula:
            self._w(w, f" = {formula}", "formula")
        self._w(w, " = ", "normal")
        self._w(w, f"{value}", "value")
        if unit:
            self._w(w, f" {unit}", "unit")
        self._w(w, "\n")

    def _write_check(self, w, label, demand, capacity, ratio, cumple, ref=""):
        self._w(w, f"  {label:<32s}", "normal")
        self._w(w, f"{demand:>12s}  ", "normal")
        self._w(w, f"{capacity:>12s}  ", "normal")
        self._w(w, f"{ratio:>8s}  ", "value")
        self._w(w, f"{'✓ CUMPLE' if cumple else '✗ NO CUMPLE':<14s}",
                "ok" if cumple else "fail")
        if ref:
            self._w(w, f"  {ref}", "dimmed")
        self._w(w, "\n")

    # =========================================================
    # SECCIONES DE LA NOTA DE CÁLCULO
    # =========================================================
    def _write_input_table(self, w):
        sections = {
            "Grúa": [
                ("Capacidad nominal Q",         f"{CRANE['Q']:.0f}",         "kgf"),
                ("Peso carro W_carro",          f"{CRANE['W_carro']:.0f}",   "kgf"),
                ("Peso puente W_puente",        f"{CRANE['W_puente']:.0f}",  "kgf"),
                ("Luz puente S",                f"{CRANE['S_grua']:.1f}",    "m"),
                ("Dist. mín. gancho-riel e_min",f"{CRANE['e_min']:.2f}",     "m"),
                ("Wheelbase testera a_rueda",   f"{CRANE['a_rueda']:.2f}",   "m"),
                ("Wheelbase carro a_carro",     f"{CRANE.get('a_carro',1.2):.2f}", "m"),
            ],
            "Estructura": [
                ("Luz vano tipo L",             f"{STRUCTURE['L_vano_tipo']:.1f}", "m"),
                ("Altura columnas H",           f"{STRUCTURE['H_col']:.1f}",       "m"),
                ("Puntales",                    "Sí" if STRUCTURE["puntales"] else "No", ""),
                ("Luz efectiva con puntales",   f"{STRUCTURE['L_ef_con_puntales']:.1f}", "m"),
            ],
            "Material A36": [
                ("Fy",  f"{STEEL_A36['Fy']}",  "kgf/cm²"),
                ("Fu",  f"{STEEL_A36['Fu']}",  "kgf/cm²"),
                ("E",   f"{STEEL_A36['E']}",   "kgf/cm²"),
            ],
        }
        for sect, items in sections.items():
            self._w(w, f"  {sect}:\n", "h3")
            for label, val, unit in items:
                self._w(w, f"    {label:<35s}", "normal")
                self._w(w, f"{val:>12s}", "value")
                self._w(w, f"  {unit}\n", "unit")
            self._w(w, "\n")

    def _write_wheel_loads(self, w):
        Q = CRANE["Q"]; Wc = CRANE["W_carro"]; Wp = CRANE["W_puente"]
        S = CRANE["S_grua"]; e = CRANE["e_min"]
        self._w(w, "  Carro a e_min del riel cercano:\n\n", "dimmed")
        R_cerca = (Q + Wc) * (S - e) / S + Wp / 2
        R_lejos = (Q + Wc) * e / S       + Wp / 2
        Pmax = R_cerca / 2
        Pmin = R_lejos / 2
        self._write_calc(w, "R_cerca (reacción testera cercana)", "(Q+W_c)·(S-e)/S + W_p/2", f"{R_cerca:.2f}", "kgf")
        self._write_calc(w, "R_lejos (reacción testera lejana)",  "(Q+W_c)·e/S + W_p/2",     f"{R_lejos:.2f}", "kgf")
        self._write_calc(w, "P_max = R_cerca/2", "por rueda riel cercano", f"{Pmax:.2f}", "kgf/rueda")
        self._write_calc(w, "P_min = R_lejos/2", "por rueda riel lejano",  f"{Pmin:.2f}", "kgf/rueda")
        self._w(w, "\n")
        total = 2 * (Pmax + Pmin); expected = Q + Wc + Wp
        self._w(w, f"  Equilibrio: 2·(P_max+P_min) = {total:.2f} kgf  =  Q+W_c+W_p = {expected:.0f} kgf  ", "normal")
        if abs(total - expected) < 1.0:
            self._w(w, "✓ OK\n\n", "ok")
        else:
            self._w(w, f"✗ ERROR Δ={abs(total-expected):.2f}\n\n", "fail")

    def _write_vp_detail(self, w, r):
        self._write_h3(w, f"Perfil: {r['perfil']}  |  L = {r['L_m']} m")
        self._w(w, "  Cargas:\n", "h3")
        self._write_calc(w, "P servicio/rueda", "", f"{r['P_s_rueda']:.2f}", "kgf")
        self._write_calc(w, "P última con impacto (LRFD)",
                          "(1+C_IV)·(1.2·P_pg+1.6·P_gc)", f"{r['P_vu']:.2f}", "kgf")
        self._write_calc(w, "q_u (peso propio)", "1.2·w_pp", f"{r['q_u_kgf_cm']:.4f}", "kgf/cm")
        self._w(w, "\n  Momentos de diseño (Barré):\n", "h3")
        self._write_calc(w, "M puntuales", "P_vu/(2L)·(L-a/2)²", f"{r['M_puntuales']:.0f}", "kgf·cm")
        self._write_calc(w, "M peso propio", "q_u·L²/8",          f"{r['M_pp']:.0f}",       "kgf·cm")
        self._write_calc(w, "M_u total",    "M_punt + M_pp",      f"{r['M_u']:.0f}",        "kgf·cm")
        self._w(w, "\n  Verificaciones:\n", "h3")
        hdr = (f"  {'Verificación':<32s} {'Demanda':>12s}  {'Capacidad':>12s}  "
               f"{'Ratio':>8s}  {'Estado':<14s}  {'Ref.'}\n")
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 95 + "\n", "separator")
        self._write_check(w, "Flexión Mx (LTB)",
                           f"{r['M_u']:.0f}", f"{r['phi_Mnx']:.0f}",
                           f"{r['ratio_flex']:.3f}", r['cumple_flex'], "AISC F2")
        self._write_check(w, "Cortante V",
                           f"{r['V_u']:.0f}", f"{r['phi_Vn']:.0f}",
                           f"{r['ratio_corte']:.3f}", r['cumple_corte'], "AISC G2")
        self._write_check(w, "Flecha vertical",
                           f"{r['delta_total']:.3f} cm", f"{r['delta_lim_cm']:.3f} cm",
                           f"{max(r['ratio_flecha'],r['ratio_flecha_abs']):.3f}",
                           r['cumple_flecha'], "L/600")
        self._write_check(w, "Fatiga Cat.B",
                           f"{r['Delta_F']:.1f}", f"{r['Fsr']:.1f}",
                           f"{r['ratio_fatiga']:.3f}", r['cumple_fatiga'], "AISC App.3")
        self._w(w, "\n")

    def _write_comparison_table_vp(self, w, results):
        self._write_h3(w, "TABLA COMPARATIVA — VIGAS PUENTE")
        hdr = (f"  {'Perfil':<10s} {'Peso':>6s}  {'Flex':>8s}  {'Corte':>8s}  "
               f"{'Flecha':>8s}  {'Fatiga':>8s}  {'RatMax':>8s}  {'Estado':<14s}\n")
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 90 + "\n", "separator")
        for r in results:
            ok  = r['cumple_flex'] and r['cumple_corte'] and r['cumple_flecha'] and r['cumple_fatiga']
            p   = get_profile_by_name(r['perfil'])
            wt  = p['w'] if p else 0
            tag = "table_ok" if ok else "table_fail"
            line = (f"  {r['perfil']:<10s} {wt:>6.1f}  {r['ratio_flex']:>8.3f}  "
                    f"{r['ratio_corte']:>8.3f}  "
                    f"{max(r['ratio_flecha'],r['ratio_flecha_abs']):>8.3f}  "
                    f"{r['ratio_fatiga']:>8.3f}  {r['ratio_max']:>8.3f}  "
                    f"{'✓ CUMPLE' if ok else '✗ NO CUMPLE':<14s}\n")
            self._w(w, line, tag)
        self._w(w, "\n")

    def _vc_cumple(self, r):
        return (r.get('cumple_biaxial', False) and r.get('cumple_corte',  False) and
                r.get('cumple_flecha_v', False) and r.get('cumple_flecha_h', False) and
                r.get('cumple_fatiga',  False) and r.get('cumple_swb', True) and
                r.get('cumple_wy',       True) and r.get('cumple_wc',  True))

    def _write_comparison_table_vc(self, w, results, L, desc):
        self._w(w, f"  Top {len(results)} configuraciones (L={L}m, {desc}):\n\n", "dimmed")
        hdr = (f"  {'Perfil':<12s} {'Tipo':<28s} {'kg/m':>6s}  {'Biax':>6s}  "
               f"{'Corte':>6s}  {'δv':>6s}  {'δh':>6s}  {'Fat':>6s}  {'Max':>6s}  {'Estado':<12s}\n")
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 110 + "\n", "separator")
        for r in results:
            ok  = self._vc_cumple(r)
            tag = "table_ok" if ok else "table_fail"
            line = (f"  {r['perfil']:<12s} {r['tipo']:<28s} {r['w']:>6.1f}  "
                    f"{r['ratio_biaxial']:>6.3f}  {r['ratio_corte']:>6.3f}  "
                    f"{max(r['ratio_flecha_v'],r['ratio_flecha_abs']):>6.3f}  "
                    f"{r['ratio_flecha_h']:>6.3f}  {r['ratio_fatiga']:>6.3f}  "
                    f"{r['ratio_max']:>6.3f}  {'✓' if ok else '✗':<12s}\n")
            self._w(w, line, tag)
        self._w(w, "\n")

    def _write_vc_detail(self, w, r):
        titulo = f"  ▸ SELECCIONADO: {r['perfil']} ({r['tipo']})"
        if r.get('upn', '—') != '—':
            titulo += f" + {r['upn']}"
        self._w(w, titulo + "\n", "ok")
        self._w(w, f"    Peso: {r['w']:.1f} kgf/m  |  Ratio máximo: {r['ratio_max']:.3f}\n\n", "value")
        hdr = f"    {'Verificación':<30s} {'Ratio':>8s}  {'Estado':<14s}  {'Ref.'}\n"
        self._w(w, hdr, "table_header")
        self._w(w, "    " + "─" * 70 + "\n", "separator")
        checks = [
            ("Clasificación sección",  "—" if r['compact'] else f"{r.get('lambda_f',0):.2f}",
             r['compact'], "AISC B4"),
            ("Flexión biaxial H1-1b",  f"{r['ratio_biaxial']:.3f}", r['cumple_biaxial'], "AISC H1"),
            ("Cortante",               f"{r['ratio_corte']:.3f}",   r['cumple_corte'],   "AISC G2"),
            ("Sidesway buckling",      f"{r['ratio_swb']:.3f}",     r['cumple_swb'],     "AISC J10.4"),
            ("Web yielding",           f"{r['ratio_wy']:.3f}",      r['cumple_wy'],      "AISC J10.2"),
            ("Web crippling",          f"{r['ratio_wc']:.3f}",      r['cumple_wc'],      "AISC J10.3"),
            ("Flecha vertical",        f"{max(r['ratio_flecha_v'],r['ratio_flecha_abs']):.3f}",
             r['cumple_flecha_v'], "L/600"),
            ("Flecha horizontal",      f"{r['ratio_flecha_h']:.3f}", r['cumple_flecha_h'], "L/400"),
            ("Fatiga Cat.B",           f"{r['ratio_fatiga']:.3f}",  r['cumple_fatiga'],  "AISC App.3"),
        ]
        for label, ratio, cumple, ref in checks:
            self._w(w, f"    {label:<30s} {ratio:>8s}  ", "normal")
            self._w(w, f"{'✓ CUMPLE' if cumple else '✗ NO CUMPLE':<14s}", "ok" if cumple else "fail")
            self._w(w, f"  {ref}\n", "dimmed")
        self._w(w, "\n")

    def _write_col_detail(self, w, r):
        self._write_h3(w, f"Perfil: {r['perfil']}  |  H = {r['L_col_m']} m  |  K = {r['K']}")
        self._w(w, "  Cargas:\n", "h3")
        self._write_calc(w, "P_u (axial última)", "1.2·P_D + 1.6·P_L", f"{r['P_u']:.2f}", "kgf")
        self._write_calc(w, "M_u (momento total)", "M_trans + M_acc",   f"{r['M_u_total']:.0f}", "kgf·cm")
        self._w(w, "\n")
        hdr = (f"  {'Verificación':<30s} {'Demanda':>12s}  {'Capacidad':>12s}  "
               f"{'Ratio':>8s}  {'Estado':<14s}  {'Ref.'}\n")
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 100 + "\n", "separator")
        self._write_check(w, "Pandeo flexión (E3)",
                           f"{r['P_u']:.0f}", f"{r['phi_Pn']:.0f}",
                           f"{r['ratio_pandeo']:.3f}", r['cumple_pandeo'], "AISC E3")
        self._write_check(w, "Flexión Mx (F2)",
                           f"{r['M_u_total']:.0f}", f"{r['phi_Mnx']:.0f}",
                           f"{r['ratio_flex']:.3f}", r['cumple_flex'], "AISC F2")
        self._write_check(w, f"Interacción ({r['formula_interaccion']})",
                           "—", "—",
                           f"{r['ratio_interaccion']:.3f}", r['cumple_interaccion'],
                           f"AISC {r['formula_interaccion']}")
        self._write_check(w, "Deriva lateral",
                           f"{r['delta_lateral']:.3f} cm", f"{r['delta_lim']:.3f} cm",
                           f"{r['ratio_deriva']:.3f}", r['cumple_deriva'], "H/400")
        if r.get('usar_puntal') and 'ratio_punt' in r:
            self._write_check(w, f"Puntal ({r.get('perfil_puntal','')})",
                               f"{r.get('F_punt_u',0):.0f}", f"{r.get('phi_Pn_punt',0):.0f}",
                               f"{r['ratio_punt']:.3f}", r.get('cumple_punt', False), "AISC E3")
        self._w(w, "\n")

    def _write_comparison_table_col(self, w, results):
        self._write_h3(w, "TABLA COMPARATIVA — COLUMNAS")
        hdr = (f"  {'Perfil':<10s} {'Peso':>6s}  {'Pandeo':>8s}  {'Flex':>8s}  "
               f"{'Interac':>8s}  {'Deriva':>8s}  {'Max':>8s}  {'Estado':<14s}\n")
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 90 + "\n", "separator")
        for r in results:
            ok  = (r['cumple_pandeo'] and r['cumple_flex'] and
                   r['cumple_interaccion'] and r['cumple_deriva'] and
                   r.get('cumple_punt', True))
            p   = get_profile_by_name(r['perfil'])
            wt  = p['w'] if p else 0
            tag = "table_ok" if ok else "table_fail"
            line = (f"  {r['perfil']:<10s} {wt:>6.1f}  {r['ratio_pandeo']:>8.3f}  "
                    f"{r['ratio_flex']:>8.3f}  {r['ratio_interaccion']:>8.3f}  "
                    f"{r['ratio_deriva']:>8.3f}  {r['ratio_max']:>8.3f}  "
                    f"{'✓ CUMPLE' if ok else '✗ NO CUMPLE':<14s}\n")
            self._w(w, line, tag)
        self._w(w, "\n")

    def _write_final_summary(self, w, vp, vc, col):
        self._w(w, "═" * 72 + "\n", "line")
        self._w(w, "  PERFILES SELECCIONADOS\n\n", "h2")
        hdr = f"  {'Elemento':<22s} {'Perfil/Sección':<24s} {'kg/m':>6s}  {'Ratio':>8s}  {'Estado':<14s}\n"
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 80 + "\n", "separator")

        def _row(label, perfil, wt, ratio, ok):
            self._w(w, f"  {label:<22s} {perfil:<24s} {wt:>6.1f}  {ratio:>8.3f}  ",
                    "table_ok" if ok else "table_fail")
            self._w(w, "✓ CUMPLE\n" if ok else "✗ NO CUMPLE\n", "ok" if ok else "fail")

        cumplen_vp = [r for r in vp if r['cumple_flex'] and r['cumple_corte'] and
                       r['cumple_flecha'] and r['cumple_fatiga']]
        if cumplen_vp:
            best = min(cumplen_vp, key=lambda x: get_profile_by_name(x['perfil'])['w'])
            p = get_profile_by_name(best['perfil'])
            _row("Viga Puente", best['perfil'], p['w'], best['ratio_max'], True)
        else:
            _row("Viga Puente", "— ninguno cumple —", 0, 0, False)

        cumplen_vc = [r for r in vc if self._vc_cumple(r)]
        if cumplen_vc:
            best = min(cumplen_vc, key=lambda x: x['w'])
            desc = f"{best['perfil']} ({best['tipo'][:18]})"
            _row("Viga Carrilera", desc, best['w'], best['ratio_max'], True)
        else:
            _row("Viga Carrilera", "— ninguno cumple —", 0, 0, False)

        cumplen_col = [r for r in col if r['cumple_pandeo'] and r['cumple_flex'] and
                        r['cumple_interaccion'] and r['cumple_deriva'] and
                        r.get('cumple_punt', True)]
        if cumplen_col:
            best = min(cumplen_col, key=lambda x: get_profile_by_name(x['perfil'])['w'])
            p = get_profile_by_name(best['perfil'])
            _row("Columna", best['perfil'], p['w'], best['ratio_max'], True)
        else:
            _row("Columna", "— ninguno cumple —", 0, 0, False)

        self._w(w, "\n")
        self._w(w, "═" * 72 + "\n", "line")
        self._w(w, "\n  Fin de la memoria de cálculo.\n", "dimmed")

    # =========================================================
    # SECCIÓN ROBOT STRUCTURAL ANALYSIS
    # =========================================================
    def _write_robot_section(self, d):
        w = self.robot_text
        self._w(w, "\n  CARGAS PARA ROBOT STRUCTURAL ANALYSIS\n", "title")
        self._w(w, f"  Puente Grúa {CRANE['Q']/1000:.0f} ton  —  AISC 360-10 / CMAA Clase {CRANE['clase_CMAA']}\n", "h1")
        self._w(w, "═" * 90 + "\n\n", "line")

        # ----------------------------------------------------------
        # A. CARGAS NODALES POR RUEDA (resumen)
        # ----------------------------------------------------------
        self._w(w, "A.  CARGAS POR RUEDA (servicio y mayoradas LRFD)\n", "robot_h")
        self._w(w, "─" * 90 + "\n", "separator")

        self._w(w, "\n  VIGA CARRILERA (Runway beam)\n", "h3")
        self._w(w, "  Cada testera tiene 2 ruedas separadas a_rueda = "
                   f"{d['a_rueda_m']:.2f} m\n\n", "dimmed")

        hdr = (f"  {'Caso':<28s} {'Fz [kgf]':>12s}  {'Fy [kgf]':>12s}  "
               f"{'Fx [kgf]':>12s}  {'Nota'}\n")
        self._w(w, hdr, "table_header")
        self._w(w, "  " + "─" * 80 + "\n", "separator")

        rows_vc = [
            ("SERVICIO — riel cercano",  d['vc_Fz_near'],  d['vc_Fy'],  d['vc_Fx'],  "carro a e_min"),
            ("SERVICIO — riel lejano",   d['vc_Fz_far'],   d['vc_Fy'],  d['vc_Fx'],  "carro a e_min"),
            ("SERVICIO — sin carga",     d['vc_Fz_empty'], 0,           0,            "puente vacío"),
            ("LRFD (con impacto) — cerc",d['vc_Fzu_near'], d['vc_Fyu'], d['vc_Fxu'], "(1+C_IV)·(1.2CP+1.6CV)"),
            ("LRFD (con impacto) — lej", d['vc_Fzu_far'],  d['vc_Fyu'], d['vc_Fxu'], "(1+C_IV)·(1.2CP+1.6CV)"),
        ]
        for label, Fz, Fy, Fx, nota in rows_vc:
            self._w(w, f"  {label:<28s} {Fz:>12.1f}  {Fy:>12.1f}  {Fx:>12.1f}  {nota}\n",
                    "robot_tbl")

        self._w(w, "\n  ► Dirección Fy = horizontal lateral (⊥ al puente, hacia el riel)\n", "dimmed")
        self._w(w, "  ► Dirección Fx = longitudinal / frenado (‖ al riel carrilera)\n", "dimmed")
        self._w(w, "  ► Dirección Fz = vertical descendente\n\n", "dimmed")

        self._w(w, "\n  VIGA PUENTE (Bridge girder)\n", "h3")
        self._w(w, "  Carro tiene 2 ruedas separadas a_carro = "
                   f"{d['a_carro_m']:.2f} m sobre cada viga\n\n", "dimmed")

        hdr2 = (f"  {'Caso':<28s} {'Fz viga cercana':>16s}  {'Fz viga lejana':>16s}  "
                f"{'Fy':>10s}  {'Nota'}\n")
        self._w(w, hdr2, "table_header")
        self._w(w, "  " + "─" * 86 + "\n", "separator")

        rows_vp = [
            ("SERVICIO / rueda",         d['vp_Fz_near'],    d['vp_Fz_far'],    d['vp_Fy'],  "kgf/rueda"),
            ("LRFD / rueda",             d['vp_Fzu_near'],   d['vp_Fzu_far'],   d['vp_Fyu'], "kgf/rueda"),
        ]
        for label, Fz_n, Fz_f, Fy, nota in rows_vp:
            self._w(w, f"  {label:<28s} {Fz_n:>16.1f}  {Fz_f:>16.1f}  {Fy:>10.1f}  {nota}\n",
                    "robot_tbl")

        # ----------------------------------------------------------
        # B. FACTORES DE CARGA (para combinaciones en Robot)
        # ----------------------------------------------------------
        self._w(w, "\n\nB.  FACTORES DE CARGA (AISC 360-10 / CMAA Clase C)\n", "robot_h")
        self._w(w, "─" * 90 + "\n\n", "separator")

        factores = [
            ("CP — Carga permanente (peso puente W_p/4 / rueda)", "γ = 1.20"),
            ("CV — Carga variable grúa (Q+W_carro - CP)",         "γ = 1.60"),
            ("Impacto vertical C_IV",
             f"(1 + {CMAA_C['C_IV']:.2f}) = {1+CMAA_C['C_IV']:.2f}  (aplicar a toda la carga vertical)"),
            ("Lateral C_FLa",
             f"{CMAA_C['C_FLa']:.2f}·(Q+W_c)/4 = {CMAA_C['C_FLa']*(CRANE['Q']+CRANE['W_carro'])/4:.1f} kgf/rueda  →  γ = 1.60"),
            ("Frenado longitudinal C_FLo",
             f"{CMAA_C['C_FLo']:.2f}·(P_max+P_min) = {CMAA_C['C_FLo']*(WHEEL_LOADS['P_max']+WHEEL_LOADS['P_min']):.1f} kgf/truck  →  γ = 1.60"),
        ]
        for label, val in factores:
            self._w(w, f"  {label:<55s}  ", "normal")
            self._w(w, f"{val}\n", "value")

        self._w(w, "\n  Combinación LRFD principal:\n", "h3")
        self._w(w, "  U = 1.2·D + 1.6·L  donde:\n", "formula")
        self._w(w, "    D = cargas permanentes (peso estructura + W_puente/4)\n", "dimmed")
        self._w(w, "    L = cargas de grúa  =  (1+C_IV)·(Q+W_carro)  +  C_FLa·(Q+W_carro)  +  C_FLo·...\n\n", "dimmed")

        # ----------------------------------------------------------
        # C. TABLA CARGAS MÓVILES — VIGA CARRILERA
        # ----------------------------------------------------------
        self._w(w, "\nC.  TABLA CARGAS MÓVILES — VIGA CARRILERA\n", "robot_h")
        self._w(w, f"    Riel CERCANO (P_max = {WHEEL_LOADS['P_max']:.1f} kgf/rueda)\n", "dimmed")
        self._w(w, f"    Paso = {d['paso_m']:.2f} m  |  L_vano = {d['L_vano_m']:.1f} m  |  "
                   f"a_rueda = {d['a_rueda_m']:.2f} m\n", "dimmed")
        self._w(w, "─" * 90 + "\n\n", "separator")

        hdr3 = (f"  {'x_paso':>8s}  {'x_R1 [m]':>10s}  {'x_R2 [m]':>10s}  "
                f"{'Fz_R1':>10s}  {'Fz_R2':>10s}  "
                f"{'Fy_R1':>10s}  {'Fy_R2':>10s}  "
                f"{'Fx_R1':>10s}  {'Nota'}\n")
        self._w(w, hdr3, "table_header")
        self._w(w, "  " + "─" * 88 + "\n", "separator")

        vc_tbl = d["vc_table"]
        # Mostrar todas las filas (ya son pocas para un vano de 7m con paso 0.25m → ~37 filas)
        for row in vc_tbl:
            x1_str = f"{row['x_r1_m']:.2f}" if row['x_r1_m'] is not None else "  —  "
            x2_str = f"{row['x_r2_m']:.2f}" if row['x_r2_m'] is not None else "  —  "
            nota = "★ Barré" if (row['Fz_near_r1'] > 0 and row['Fz_near_r2'] > 0) else ""
            line = (f"  {row['x_paso_m']:>8.2f}  {x1_str:>10s}  {x2_str:>10s}  "
                    f"{row['Fz_near_r1']:>10.1f}  {row['Fz_near_r2']:>10.1f}  "
                    f"{row['Fy_r1']:>10.1f}  {row['Fy_r2']:>10.1f}  "
                    f"{row['Fx_r1']:>10.1f}  {nota}\n")
            self._w(w, line, "robot_tbl")

        # ----------------------------------------------------------
        # D. TABLA CARGAS MÓVILES — VIGA PUENTE
        # ----------------------------------------------------------
        self._w(w, "\n\nD.  TABLA CARGAS MÓVILES — VIGA PUENTE (Trolley)\n", "robot_h")
        self._w(w, f"    Viga CERCANA (P_vp_near = {d['vp_Fz_near']:.1f} kgf/rueda) | "
                   f"Viga LEJANA = {d['vp_Fz_far']:.1f} kgf/rueda\n", "dimmed")
        self._w(w, f"    Paso = {d['paso_m']:.2f} m  |  S = {d['S_m']:.1f} m  |  "
                   f"a_carro = {d['a_carro_m']:.2f} m\n", "dimmed")
        self._w(w, "─" * 90 + "\n\n", "separator")

        hdr4 = (f"  {'y_paso':>8s}  {'y_R1 [m]':>10s}  {'y_R2 [m]':>10s}  "
                f"{'Fz_near_R1':>12s}  {'Fz_near_R2':>12s}  "
                f"{'Fz_far_R1':>12s}  {'Fy_R1':>10s}\n")
        self._w(w, hdr4, "table_header")
        self._w(w, "  " + "─" * 88 + "\n", "separator")

        for row in d["vp_table"]:
            y1_str = f"{row['y_r1_m']:.2f}" if row['y_r1_m'] is not None else "  —  "
            y2_str = f"{row['y_r2_m']:.2f}" if row['y_r2_m'] is not None else "  —  "
            line = (f"  {row['y_paso_m']:>8.2f}  {y1_str:>10s}  {y2_str:>10s}  "
                    f"{row['Fz_near_r1']:>12.1f}  {row['Fz_near_r2']:>12.1f}  "
                    f"{row['Fz_far_r1']:>12.1f}  {row['Fy_r1']:>10.1f}\n")
            self._w(w, line, "robot_tbl")

        # ----------------------------------------------------------
        # E. ENVOLVENTE DE REACCIONES EN APOYOS
        # ----------------------------------------------------------
        self._w(w, "\n\nE.  ENVOLVENTE DE REACCIONES EN APOYOS — VIGA CARRILERA\n", "robot_h")
        self._w(w, "    Para verificar reacciones en Robot con carga en movimiento\n\n", "dimmed")

        hdr5 = (f"  {'x_paso':>8s}  {'RA_cerc':>10s}  {'RB_cerc':>10s}  "
                f"{'RA_lej':>10s}  {'RB_lej':>10s}  {'R_tot_A':>10s}  {'R_tot_B':>10s}\n")
        self._w(w, hdr5, "table_header")
        self._w(w, "  " + "─" * 80 + "\n", "separator")

        env = d["vc_envelope"]
        RA_max_n = max((r['RA_near'] for r in env), default=0)
        RB_max_n = max((r['RB_near'] for r in env), default=0)

        for row in env:
            R_tot_A = row['RA_near'] + row['RA_far']
            R_tot_B = row['RB_near'] + row['RB_far']
            is_max_A = abs(row['RA_near'] - RA_max_n) < 0.1
            is_max_B = abs(row['RB_near'] - RB_max_n) < 0.1
            line = (f"  {row['x_paso_m']:>8.2f}  {row['RA_near']:>10.1f}  {row['RB_near']:>10.1f}  "
                    f"{row['RA_far']:>10.1f}  {row['RB_far']:>10.1f}  "
                    f"{R_tot_A:>10.1f}  {R_tot_B:>10.1f}"
                    f"{'  ◄ Rmáx A' if is_max_A else '  ◄ Rmáx B' if is_max_B else ''}\n")
            self._w(w, line, "robot_tbl")

        # Valores máximos de referencia
        from calc_robot_loads import resumen_maximos
        mx = resumen_maximos(d)
        self._w(w, "\n  Reacciones máximas de referencia (servicio):\n", "h3")
        R_barre_n = mx.get('R_barre_near', mx.get('R_near_max', 0))
        R_barre_f = mx.get('R_barre_far',  mx.get('R_far_max',  0))
        self._w(w, f"    R_max riel cercano = {R_barre_n:.1f} kgf"
                   f"  [Barré analítico: P·(2-a/L)]\n", "value")
        self._w(w, f"    R_max riel lejano  = {R_barre_f:.1f} kgf\n\n", "value")

        self._w(w, "\n  ═" * 45 + "\n", "separator")
        self._w(w, "  Todos los valores en kgf (fuerzas) | m (posiciones)\n", "dimmed")
        self._w(w, "  Para Robot: convertir a kN dividiendo por 101.97\n", "dimmed")
        self._w(w, "  1 kgf = 9.807 N = 0.009807 kN\n\n", "dimmed")

        # Conversión rápida kgf → kN
        self._w(w, "  CONVERSIÓN RÁPIDA (kgf → kN):\n", "h3")
        conv_items = [
            ("P_max (riel cerc., servicio)", d['vc_Fz_near']),
            ("P_min (riel lej., servicio)",  d['vc_Fz_far']),
            ("P_tu (lateral LRFD)",          d['vc_Fyu']),
            ("P_vu_near (vertical LRFD)",    d['vc_Fzu_near']),
            ("P_vp_near (VP servicio/rueda)",d['vp_Fz_near']),
            ("P_vp_vu_near (VP LRFD/rueda)", d['vp_Fzu_near']),
        ]
        for label, val_kgf in conv_items:
            self._w(w, f"    {label:<40s} {val_kgf:>10.1f} kgf  =  {val_kgf/101.97:>8.2f} kN\n",
                    "robot_tbl")
        self._w(w, "\n")

    # =========================================================
    # MENSAJES DE BIENVENIDA
    # =========================================================
    def _show_welcome(self):
        w = self.results_text
        self._w(w, "\n\n", "normal")
        self._w(w, "        ╔══════════════════════════════════════════════════╗\n", "line")
        self._w(w, "        ║   PROGRAMA DE CÁLCULO ESTRUCTURAL               ║\n", "h2")
        self._w(w, "        ║   PUENTE GRÚA — AISC 360-10 (LRFD)             ║\n", "h2")
        self._w(w, "        ║                                                  ║\n", "line")
        self._w(w, "        ║   1. Revise los datos de entrada (izquierda)    ║\n", "normal")
        self._w(w, "        ║   2. Seleccione perfiles a verificar            ║\n", "normal")
        self._w(w, "        ║   3. Pulse «CALCULAR»                           ║\n", "normal")
        self._w(w, "        ║   4. Ver pestaña «Cargas Robot SA» para Robot   ║\n", "normal")
        self._w(w, "        ╚══════════════════════════════════════════════════╝\n", "line")

    def _show_robot_welcome(self):
        w = self.robot_text
        self._w(w, "\n\n", "normal")
        self._w(w, "        ╔══════════════════════════════════════════════════╗\n", "line")
        self._w(w, "        ║   CARGAS PARA ROBOT STRUCTURAL ANALYSIS         ║\n", "robot_h")
        self._w(w, "        ║                                                  ║\n", "line")
        self._w(w, "        ║   Pulse «CALCULAR» en la nota de cálculo        ║\n", "normal")
        self._w(w, "        ║   para generar:                                  ║\n", "normal")
        self._w(w, "        ║                                                  ║\n", "line")
        self._w(w, "        ║   A. Cargas Fz / Fy / Fx por rueda              ║\n", "normal")
        self._w(w, "        ║   B. Factores LRFD para combinar en Robot       ║\n", "normal")
        self._w(w, "        ║   C. Tabla posición × carga (Viga Carrilera)    ║\n", "normal")
        self._w(w, "        ║   D. Tabla posición × carga (Viga Puente)       ║\n", "normal")
        self._w(w, "        ║   E. Envolvente reacciones en apoyos            ║\n", "normal")
        self._w(w, "        ╚══════════════════════════════════════════════════╝\n", "line")

    # =========================================================
    # EXPORTAR EXCEL
    # =========================================================
    def _export_excel(self):
        if self.results is None:
            messagebox.showinfo("Aviso", "Primero ejecute el cálculo (botón CALCULAR).")
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="crane_design_25ton.xlsx",
            title="Guardar memoria de cálculo")
        if not filepath:
            return
        try:
            from export_excel import export_to_excel
            inputs_dict = {
                "Datos de Grúa":    dict(CRANE),
                "Estructura":       dict(STRUCTURE),
                "Riel":             dict(RAIL),
                "Acero A36":        dict(STEEL_A36),
                "Factores CMAA":    dict(CMAA_C),
                "Cargas por Rueda": dict(WHEEL_LOADS),
            }
            export_to_excel(filepath,
                             self.results["vp"],
                             self.results["vc"],
                             self.results["col"],
                             inputs_dict)
            messagebox.showinfo("Exportado", f"Excel guardado en:\n{filepath}")
        except Exception as ex:
            messagebox.showerror("Error", f"Error al exportar:\n{ex}")


# ============================================================
# MAIN
# ============================================================
def main():
    root = tk.Tk()
    CraneDesignGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
