# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Python structural engineering calculation program for a 25-ton double-girder overhead crane support structure. Performs three independent LRFD calculations per ANSI/AISC 360-10 and CMAA #70 Class C, then exports a formatted Excel calculation report.

**Single external dependency**: `openpyxl` (Excel export). All other computation uses Python standard library (`math`, `collections`).

## Running the Program

```bash
cd crane_design
python main.py   # Batch mode: prints console summary + generates crane_design_25ton.xlsx
python gui.py    # GUI mode: Tkinter window for interactive input and formatted report
```

No build or install step required. All code is in `crane_design/`. GUI uses only `tkinter` (stdlib).

## Module Architecture

```
crane_design/
├── main.py                # Orchestrates all calculations, prints console summary, exports Excel
├── gui.py                 # Tkinter GUI: editable input fields + scrollable formatted text report
├── inputs.py              # Single source of truth: CRANE, STRUCTURE, RAIL, STEEL_A36, CMAA_C, WHEEL_LOADS, PUNTAL dicts
├── profiles.py            # Steel profile database (HEA/HEB/IPE/UPN tables) + derived_props(p, Fy, E)
├── barre.py               # Barre critical position & isostatic envelope formulas
├── composite_section.py   # Composite beam sections: composite_option_b(), composite_option_c(), iterate_all_sections()
├── calc_viga_puente.py    # Calc 1: bridge girders (L=7m, 4 checks)
├── calc_viga_carrilera.py # Calc 2: rail beams (L=5m or 7m, 11 checks, all section types)
├── calc_columna.py        # Calc 3: support frame columns (K=1.2, 4 checks)
└── export_excel.py        # openpyxl workbook: INPUTS, CALC_1_VP, CALC_2_VC, CALC_3_COL, RESUMEN, CARGAS_ROBOT
```

## Critical Engineering Rules

### Units Convention
- **All internal calculations**: kgf (force), cm (length). No exceptions.
- Convert to m/mm/MPa only for display output.
- Every formula comment must cite its AISC reference (e.g., `# AISC F2-2`).

### Load Distinctions (common source of errors)
- `P_max`/`P_min` in `WHEEL_LOADS` are loads **per rail wheel on the rail beam** (carrilera).
- Loads on the **bridge girder** (viga puente) must be recalculated from `Q + W_carro`:
  - `P_viga_cerca = (Q + W_carro) * (S - e_min) / S` → divide by 2 for per-wheel load on most-loaded girder
- These two sets of loads are **not interchangeable**.
- Equilibrium check: `2 * (P_max + P_min) == Q + W_carro + W_puente` (= 34,000 kgf ✓)

### LRFD Load Factoring
```python
# Separate permanent crane load (CP) from variable (CV):
P_pg = W_puente / 4  # permanent per wheel
P_gc = P_max - P_pg  # variable per wheel
P_vu = (1 + C_IV) * (1.2 * P_pg + 1.6 * P_gc)  # factored vertical with impact
P_tu = 1.6 * P_ts    # factored lateral
q_u  = 1.2 * w_D / 100  # factored distributed (kgf/cm)
```

### Calc 2 (Rail Beam) — 11 Required Checks
The most complex module. All 11 must be computed for every candidate section:
1. **V1** — Section classification (AISC B4): λ_f = bf/(2·tf), λ_w = h/tw
2. **V2** — Strong-axis flexure + LTB (AISC F2): Lp, Lr, Mnx with Cb=1.0
3. **V3** — Weak-axis flexure (AISC F6): Mny using top flange plastic modulus Zt = bf²·tf/4
4. **V4** — Biaxial interaction (AISC H1-1b): M_ux/φMnx + M_uy/φMny ≤ 1.0
5. **V5** — Shear (AISC G2.1): Vn = 0.6·Fy·Aw·Cv1, φv = 1.00
6. **V6** — Sidesway web buckling (AISC J10.4): only when top flange unbraced, φ = 0.85
7. **V7** — Web local yielding (AISC J10.2): Rn1 = Fy·tw·(2.5·k + N), φ = 1.00
8. **V8** — Web crippling (AISC J10.3): Rn2 formula depends on N/d ratio, φ = 0.75
9. **V9** — Vertical deflection (SLS): δv ≤ L/600 and δv ≤ 2.5 cm
10. **V10** — Horizontal deflection (SLS): δh ≤ L/400
11. **V11** — Fatigue (AISC App. 3, Cat. B): Fsr = (Cf·329/N)^(1/3), Cf=120e8, Fth=1125 kgf/cm²

### Composite Section Types for Calc 2
Three section types are evaluated for every base profile:
- **Simple**: base profile only
- **Option (b)**: full UPN channel laid on top of base flange (geometric constraint: interior clearance ≥ bf_base + 5 mm)
- **Option (c)**: UPN cut in half, each half welded to sides of top flange (no geometric constraint)

For option (b): `Iy_comp = Iy_base + Ix_UPN`  
For option (c): `Iy_comp = Iy_base + 2·(Iy_UPN/2 + A_mitad·d_lat²)` where `d_lat = bf_base/20 + e_y_upn`

UPN centroid eccentricities (e_y, cm): 200→2.01, 220→2.14, 240→2.23, 260→2.36, 280→2.53, 300→2.70

### profiles.py — Derived Properties
`derived_props(p, Fy, E)` computes from raw profile data:
- J (St. Venant torsion): `(2·bf·tf³ + (d-2tf)·tw³) / 3` (all in cm)
- Cw (warping): `tf·ho²·bf³ / 24` (cm⁶)
- rts (AISC): `((Iy·Cw)^0.5 / Sx)^0.5`
- Lp (AISC F2-5): `1.76·ry·√(E/Fy)`
- Lr (AISC F2-6): full formula with `c = 1.0` for doubly-symmetric sections

### Error Handling
- Print `WARNING:` for unsupported configurations; do not raise exceptions.
- Print all intermediate values for audit trail.
- Functions should return `None` (not crash) when a section fails a geometric check (e.g., `composite_option_b` returns `None` if clearance < 5 mm).

## Profile Candidates
- **Calc 1** (bridge girders): HEA 400, HEB 400, HEA 450, HEB 360
- **Calc 2** (rail beams): HEA 300–500, HEB 300–500, IPE 300–500 (base); UPN 200–300 (composite)
- **Calc 3** (columns): HEA 300, HEA 400, HEB 300, HEB 360, HEB 400

## Excel Output Format
- Font: Arial 10pt
- Headers: bold, dark blue background (`00003399`), white text
- Input values: blue text (user-modifiable)
- Result values: black text
- Non-compliant cells: light red background
- Compliant cells: light green background
- Thin borders on all tables; freeze top row on each sheet
- Auto-fit column widths

## Key Design Parameters (from inputs.py)
```python
Q = 25000 kgf, W_carro = 3500 kgf, W_puente = 5500 kgf
S_grua = 7.0 m, e_min = 1.16 m, a_rueda = 1.8 m
L_vano_tipo = 7.0 m, L_vano_ext = 5.0 m, H_col = 8.0 m
Fy = 2530 kgf/cm², E = 2100000 kgf/cm²
C_IV = 0.25, C_FLa = 0.20, C_FLo = 0.10
P_max = 13263.57 kgf, P_min = 3736.43 kgf (per rail wheel)
# Knee braces (puntales de rodilla) — PUNTAL dict:
PUNTAL = {"perfil": "HEA 400", "L_v": 2.0 m, "L_h": 2.0 m, "activo": True}
# When active, effective span for rail beam = L_ef_con_puntales = 5.0 m (STRUCTURE dict)
```
