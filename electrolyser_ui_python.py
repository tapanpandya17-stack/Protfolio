import csv
import math
import ctypes
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont
from datetime import datetime

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class ElectrolyserApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Electrolyser Single UI with Graphs - Python")
        self.setup_display()

        self.last_result = None
        self.history = []
        self.run_id_counter = 0
        self.max_runs_to_keep = 12

        self.type_list = ["PEM", "AEL", "AEM", "SOE"]

        self.type_presets = {
            "PEM": {"eff": 0.70, "capex": 2000, "opex": 0.03, "years": 20},
            "AEL": {"eff": 0.65, "capex": 1200, "opex": 0.02, "years": 25},
            "AEM": {"eff": 0.66, "capex": 1500, "opex": 0.025, "years": 22},
            "SOE": {"eff": 0.78, "capex": 2800, "opex": 0.04, "years": 12},
        }

        self.create_variables()
        self.create_ui()
        self.apply_preset()
        self.compute(False)

    def setup_display(self):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

        ui_scale = 1.15
        self.root.tk.call("tk", "scaling", ui_scale)

        default_font = tkfont.nametofont("TkDefaultFont")
        default_font.configure(family="Segoe UI", size=10)

        text_font = tkfont.nametofont("TkTextFont")
        text_font.configure(family="Segoe UI", size=10)

        fixed_font = tkfont.nametofont("TkFixedFont")
        fixed_font.configure(family="Consolas", size=11)

        self.root.option_add("*Font", default_font)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10), padding=(8, 5))
        style.configure("TCheckbutton", font=("Segoe UI", 10))
        style.configure("TEntry", font=("Segoe UI", 10), padding=3)
        style.configure("TCombobox", font=("Segoe UI", 10), padding=3)
        style.configure("TLabelframe.Label", font=("Segoe UI", 12, "bold"))
        style.configure("TNotebook.Tab", font=("Segoe UI", 10), padding=(10, 5))
        style.configure("Treeview", font=("Segoe UI", 10), rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        plt.rcParams.update({
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "legend.fontsize": 9,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        })

        self.root.geometry("1350x820")
        self.root.minsize(1100, 700)
    def create_variables(self):
        self.mode_var = tk.StringVar(value="Power -> H2")
        self.input_value_var = tk.DoubleVar(value=500)
        self.input_unit_var = tk.StringVar(value="kW")
        self.preset_var = tk.StringVar(value="PEM - Default")

        self.cells_var = tk.IntVar(value=80)
        self.cell_area_var = tk.DoubleVar(value=0.05)
        self.current_density_var = tk.DoubleVar(value=12000)
        self.cell_voltage_var = tk.DoubleVar(value=1.9)
        self.faradaic_var = tk.DoubleVar(value=1.0)
        self.efficiency_var = tk.DoubleVar(value=0.70)

        self.capex_var = tk.DoubleVar(value=2000)
        self.opex_var = tk.DoubleVar(value=0.03)
        self.lifetime_var = tk.DoubleVar(value=20)
        self.discount_var = tk.DoubleVar(value=0.07)

        self.auto_save_var = tk.BooleanVar(value=False)

        self.plot_vars = {
            "PEM": tk.BooleanVar(value=True),
            "AEL": tk.BooleanVar(value=True),
            "AEM": tk.BooleanVar(value=True),
            "SOE": tk.BooleanVar(value=True),
        }

    def create_ui(self):
        main = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(main, width=760)
        right = ttk.Frame(main)

        main.add(left, weight=0)
        main.add(right, weight=1)

        self.create_left_panel(left)
        self.create_right_panel(right)

    def create_left_panel(self, parent):
        frame = ttk.LabelFrame(parent, text="Inputs")
        frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        basic = ttk.LabelFrame(frame, text="Basic")
        basic.pack(fill=tk.X, padx=10, pady=8)

        ttk.Label(basic, text="Mode:").grid(row=0, column=0, sticky="e", padx=8, pady=8)
        mode_box = ttk.Combobox(
            basic,
            textvariable=self.mode_var,
            values=["Power -> H2", "H2 target -> Power"],
            state="readonly",
        )
        mode_box.grid(row=0, column=1, sticky="ew", padx=8, pady=8)
        mode_box.bind("<<ComboboxSelected>>", lambda e: self.compute(False))

        ttk.Label(basic, text="Input value:").grid(row=1, column=0, sticky="e", padx=8, pady=8)
        ttk.Entry(basic, textvariable=self.input_value_var).grid(row=1, column=1, sticky="ew", padx=8, pady=8)

        ttk.Label(basic, text="Units:").grid(row=1, column=2, sticky="e", padx=8, pady=8)
        unit_box = ttk.Combobox(
            basic,
            textvariable=self.input_unit_var,
            values=["kW", "kg/h"],
            state="readonly",
            width=8,
        )
        unit_box.grid(row=1, column=3, sticky="ew", padx=8, pady=8)
        unit_box.bind("<<ComboboxSelected>>", lambda e: self.compute(False))

        ttk.Label(basic, text="Preset:").grid(row=2, column=0, sticky="e", padx=8, pady=8)
        preset_box = ttk.Combobox(
            basic,
            textvariable=self.preset_var,
            values=[
                "Custom",
                "PEM - Default",
                "AEL - Default",
                "AEM - Default",
                "SOE - Default",
                "Fast-HighCurrent",
                "Low-Cost",
            ],
            state="readonly",
        )
        preset_box.grid(row=2, column=1, columnspan=3, sticky="ew", padx=8, pady=8)
        preset_box.bind("<<ComboboxSelected>>", lambda e: self.apply_preset())

        basic.columnconfigure(1, weight=1)

        quick = ttk.LabelFrame(frame, text="Quick controls")
        quick.pack(fill=tk.X, padx=10, pady=8)

        self.add_entry(quick, "Cells / stack:", self.cells_var, 0)
        self.add_entry(quick, "Cell area (m^2):", self.cell_area_var, 1)
        self.add_entry(quick, "Current density (A/m^2):", self.current_density_var, 2)
        self.add_entry(quick, "Cell voltage (V):", self.cell_voltage_var, 3)
        self.add_entry(quick, "Faradaic eff (0-1):", self.faradaic_var, 4)
        self.add_entry(quick, "Overall eff (0-1):", self.efficiency_var, 5)

        advanced = ttk.LabelFrame(frame, text="Advanced settings")
        advanced.pack(fill=tk.X, padx=10, pady=8)

        self.add_entry(advanced, "CAPEX (EUR/kW):", self.capex_var, 0)
        self.add_entry(advanced, "OPEX fraction/year:", self.opex_var, 1)
        self.add_entry(advanced, "Lifetime years:", self.lifetime_var, 2)
        self.add_entry(advanced, "Discount rate:", self.discount_var, 3)

        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X, padx=10, pady=14)

        ttk.Checkbutton(buttons, text="Auto-save", variable=self.auto_save_var).grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(buttons, text="Compute", command=lambda: self.compute(self.auto_save_var.get())).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(buttons, text="Save run", command=lambda: self.compute(True)).grid(row=0, column=2, padx=4, pady=4)
        ttk.Button(buttons, text="Export", command=self.export_results).grid(row=0, column=3, padx=4, pady=4)
        ttk.Button(buttons, text="Save figs", command=self.save_figures).grid(row=0, column=4, padx=4, pady=4)
        ttk.Button(buttons, text="History -> File", command=self.export_history).grid(row=0, column=5, padx=4, pady=4)

    def add_entry(self, parent, label, variable, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="e", padx=8, pady=7)
        entry = ttk.Entry(parent, textvariable=variable)
        entry.grid(row=row, column=1, sticky="ew", padx=8, pady=7)
        entry.bind("<Return>", lambda e: self.compute(False))
        entry.bind("<FocusOut>", lambda e: self.compute(False))
        parent.columnconfigure(1, weight=1)

    def create_right_panel(self, parent):
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.summary_tab = ttk.Frame(notebook)
        self.plots_tab = ttk.Frame(notebook)
        self.history_tab = ttk.Frame(notebook)

        notebook.add(self.summary_tab, text="Summary")
        notebook.add(self.plots_tab, text="Plots")
        notebook.add(self.history_tab, text="History")

        self.create_summary_tab()
        self.create_plots_tab()
        self.create_history_tab()

    def create_summary_tab(self):
        self.summary_text = tk.Text(
            self.summary_tab,
            font=("Consolas", 12),
            wrap=tk.WORD,
            height=20,
        )
        self.summary_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        outputs = ttk.LabelFrame(self.summary_tab, text="Status & Key outputs")
        outputs.pack(fill=tk.X, padx=12, pady=12)

        self.status_var = tk.StringVar(value="Status: Ready")
        ttk.Label(outputs, textvariable=self.status_var, font=("Segoe UI", 13, "bold")).grid(
            row=0, column=0, columnspan=4, sticky="w", padx=8, pady=8
        )

        self.out_h2 = tk.StringVar(value="-")
        self.out_power = tk.StringVar(value="-")
        self.out_itotal = tk.StringVar(value="-")
        self.out_icell = tk.StringVar(value="-")
        self.out_capex = tk.StringVar(value="-")
        self.out_opex = tk.StringVar(value="-")
        self.out_lcoe = tk.StringVar(value="-")

        rows = [
            ("H2 production (kg/h):", self.out_h2),
            ("Electrical power (kW):", self.out_power),
            ("Total current (A):", self.out_itotal),
            ("Cell current (A):", self.out_icell),
            ("CAPEX (EUR):", self.out_capex),
            ("OPEX (EUR/yr):", self.out_opex),
            ("LCOE (EUR/kg):", self.out_lcoe),
        ]

        for i, (label, var) in enumerate(rows, start=1):
            ttk.Label(outputs, text=label).grid(row=i, column=0, sticky="e", padx=8, pady=5)
            ttk.Label(outputs, textvariable=var).grid(row=i, column=1, sticky="w", padx=8, pady=5)

    def create_plots_tab(self):
        options = ttk.LabelFrame(self.plots_tab, text="Plot options")
        options.pack(side=tk.LEFT, fill=tk.Y, padx=12, pady=12)

        for name in self.type_list:
            ttk.Checkbutton(
                options,
                text=name,
                variable=self.plot_vars[name],
                command=lambda: self.compute(False),
            ).pack(anchor="w", padx=12, pady=8)

        fig_frame = ttk.Frame(self.plots_tab)
        fig_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.fig, (self.ax_lcoe, self.ax_water) = plt.subplots(
            2, 1, figsize=(8.5, 5.8), dpi=100
        )
        self.fig.tight_layout(pad=3)

        self.canvas = FigureCanvasTkAgg(self.fig, master=fig_frame)
        canvas_widget = self.canvas.get_tk_widget()
        canvas_widget.configure(width=900, height=620)
        canvas_widget.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
    def create_history_tab(self):
        columns = [
            "RunID",
            "Timestamp",
            "SelectedPreset",
            "Mode",
            "InputValue",
            "Type",
            "H2_kgph",
            "Power_kW",
            "Water_kgph",
            "LCOE_EURperkg",
        ]

        self.history_tree = ttk.Treeview(self.history_tab, columns=columns, show="headings")
        self.history_tree.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=150, anchor="center")

        buttons = ttk.Frame(self.history_tab)
        buttons.pack(fill=tk.X, padx=12, pady=12)

        ttk.Button(buttons, text="Delete Selected", command=self.delete_selected_history).pack(side=tk.LEFT, padx=6)
        ttk.Button(buttons, text="Clear History", command=self.clear_history).pack(side=tk.LEFT, padx=6)
        ttk.Button(buttons, text="Export History", command=self.export_history).pack(side=tk.LEFT, padx=6)
        ttk.Button(buttons, text="Load Selected", command=self.load_selected_history).pack(side=tk.LEFT, padx=6)

    def apply_preset(self):
        preset = self.preset_var.get()

        if preset == "PEM - Default":
            values = (0.05, 12000, 1.9, 0.70, 1.0, 2000, 0.03, 20)
        elif preset == "AEL - Default":
            values = (0.08, 8000, 1.85, 0.65, 1.0, 1200, 0.02, 25)
        elif preset == "AEM - Default":
            values = (0.06, 9000, 1.85, 0.66, 1.0, 1500, 0.025, 22)
        elif preset == "SOE - Default":
            values = (0.04, 10000, 1.6, 0.78, 1.0, 2800, 0.04, 12)
        elif preset == "Fast-HighCurrent":
            values = (0.03, 20000, 2.0, 0.60, 1.0, 2300, 0.04, 12)
        elif preset == "Low-Cost":
            values = (0.12, 6000, 1.9, 0.70, 1.0, 1000, 0.02, 25)
        else:
            self.compute(False)
            return

        Acell, j, Vcell, eff, far, capex, opex, life = values

        self.cell_area_var.set(Acell)
        self.current_density_var.set(j)
        self.cell_voltage_var.set(Vcell)
        self.efficiency_var.set(eff)
        self.faradaic_var.set(far)
        self.capex_var.set(capex)
        self.opex_var.set(opex)
        self.lifetime_var.set(life)

        self.compute(False)

    def capital_recovery_factor(self, rate, years):
        if years <= 0:
            return 1.0
        if rate == 0:
            return 1.0 / years
        return (rate * (1 + rate) ** years) / ((1 + rate) ** years - 1)

    def compute(self, save_history=False):
        try:
            mode = self.mode_var.get()
            val = float(self.input_value_var.get())
            unit = self.input_unit_var.get()
            preset = self.preset_var.get()
            selected_type = preset.split(" - ")[0] if " - " in preset else preset

            N_cells = int(self.cells_var.get())
            A_cell = float(self.cell_area_var.get())
            j = float(self.current_density_var.get())
            V_cell = float(self.cell_voltage_var.get())
            faradaic = float(self.faradaic_var.get())
            eff = float(self.efficiency_var.get())
            CAPEX_per_kW = float(self.capex_var.get())
            OPEX_frac = float(self.opex_var.get())
            years = float(self.lifetime_var.get())
            discount = float(self.discount_var.get())

            if val <= 0:
                raise ValueError("Input value must be greater than 0.")
            if A_cell <= 0:
                raise ValueError("Cell area must be greater than 0.")
            if j <= 0:
                raise ValueError("Current density must be greater than 0.")
            if faradaic <= 0:
                raise ValueError("Faradaic efficiency must be greater than 0.")
            if eff <= 0:
                raise ValueError("Overall efficiency must be greater than 0.")

            E_H2 = 33.3
            K_A = 26588.67945
            rho_H2 = 0.0899439073
            rho_water = 1000

            if mode == "Power -> H2":
                if unit == "kW":
                    P_kW = val
                else:
                    P_kW = val * E_H2 / eff
                m_dot = P_kW * eff / E_H2
            else:
                if unit == "kg/h":
                    m_dot = val
                else:
                    m_dot = val * eff / E_H2
                P_kW = m_dot * E_H2 / eff

            I_tot = m_dot * K_A / faradaic
            I_cell = j * A_cell
            N_stacks = math.ceil(I_tot / I_cell)

            V_stack = N_cells * V_cell
            P_stack = V_stack * I_cell / 1000

            water_kgph = m_dot * (0.01801528 / 0.002016) / faradaic
            water_m3ph = water_kgph / rho_water
            h2_m3ph = m_dot / rho_H2

            CAPEX_total = CAPEX_per_kW * P_kW
            OPEX_per_year = OPEX_frac * CAPEX_total

            crf = self.capital_recovery_factor(discount, years)
            ann_capex = CAPEX_total * crf

            annual_h2 = m_dot * 8760
            lcoe = (ann_capex + OPEX_per_year) / annual_h2 if annual_h2 > 0 else float("nan")

            self.last_result = {
                "preset": preset,
                "selected_type": selected_type,
                "mode": mode,
                "input_value": val,
                "input_unit": unit,
                "m_dot": m_dot,
                "P_kW": P_kW,
                "I_tot": I_tot,
                "I_cell": I_cell,
                "N_stacks": N_stacks,
                "V_stack": V_stack,
                "P_stack": P_stack,
                "water_kgph": water_kgph,
                "water_m3ph": water_m3ph,
                "h2_m3ph": h2_m3ph,
                "CAPEX_total": CAPEX_total,
                "OPEX_per_year": OPEX_per_year,
                "lcoe": lcoe,
            }

            self.update_outputs()
            self.update_summary()
            self.update_plots()

            if save_history:
                self.append_history()

            self.status_var.set(f"Status: Compute OK ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})")

        except Exception as err:
            self.status_var.set(f"Status: Error - {err}")
            messagebox.showerror("Compute Error", str(err))

    def update_outputs(self):
        r = self.last_result

        self.out_h2.set(f"{r['m_dot']:.6f}")
        self.out_power.set(f"{r['P_kW']:.3f}")
        self.out_itotal.set(f"{r['I_tot']:.0f}")
        self.out_icell.set(f"{r['I_cell']:.0f}")
        self.out_capex.set(f"{r['CAPEX_total']:.2f}")
        self.out_opex.set(f"{r['OPEX_per_year']:.2f}")
        self.out_lcoe.set(f"{r['lcoe']:.4f}")

    def update_summary(self):
        r = self.last_result

        text = f"""
Mode: {r['mode']}    Input: {r['input_value']:.4f} {r['input_unit']}
Preset: {r['preset']}    Type: {r['selected_type']}

H2 production:       {r['m_dot']:.6f} kg/h
Electrical power:    {r['P_kW']:.3f} kW
LCOE:                {r['lcoe']:.4f} EUR/kg

Total current:       {r['I_tot']:.0f} A
Per-cell current:    {r['I_cell']:.0f} A
Stacks required:     {r['N_stacks']}
Stack voltage:       {r['V_stack']:.2f} V
Stack power:         {r['P_stack']:.3f} kW

Water needed:        {r['water_kgph']:.6f} kg/h
Water volume:        {r['water_m3ph']:.6f} m^3/h
Hydrogen volume:     {r['h2_m3ph']:.6f} m^3/h

CAPEX total:         {r['CAPEX_total']:.2f} EUR
OPEX/year:           {r['OPEX_per_year']:.2f} EUR/year
"""

        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert(tk.END, text.strip())

    def update_plots(self):
        r = self.last_result

        self.ax_lcoe.clear()
        self.ax_water.clear()

        E_H2 = 33.3
        discount = float(self.discount_var.get())

        P_kW = r["P_kW"]
        m_dot = r["m_dot"]
        mode = r["mode"]

        Pmin = max(0.01, P_kW * 0.05)
        Pmax = max(P_kW * 1.5, P_kW * 2)
        P_range = [Pmin + i * (Pmax - Pmin) / 159 for i in range(160)]

        for t in self.type_list:
            if not self.plot_vars[t].get():
                continue

            tp = self.type_presets[t]
            H_range = []
            LCOE_range = []
            Water_range = []

            for Pi in P_range:
                mi = Pi * tp["eff"] / E_H2
                capex_i = tp["capex"] * Pi
                opex_i = tp["opex"] * capex_i
                crf_i = self.capital_recovery_factor(discount, tp["years"])
                ann_capex_i = capex_i * crf_i
                annual_h2_i = mi * 8760

                lcoe_i = (ann_capex_i + opex_i) / annual_h2_i if annual_h2_i > 0 else float("nan")
                water_i = mi * (0.01801528 / 0.002016)

                H_range.append(mi)
                LCOE_range.append(lcoe_i)
                Water_range.append(water_i)

            self.ax_lcoe.plot(H_range, LCOE_range, linewidth=1.9, label=f"{t} sweep")
            self.ax_water.plot(H_range, Water_range, linewidth=1.9, label=f"{t} sweep")

            if mode == "Power -> H2":
                Pi_now = P_kW
                mi_now = Pi_now * tp["eff"] / E_H2
            else:
                mi_now = m_dot
                Pi_now = mi_now * E_H2 / tp["eff"]

            capex_now = tp["capex"] * Pi_now
            opex_now = tp["opex"] * capex_now
            crf_now = self.capital_recovery_factor(discount, tp["years"])
            ann_capex_now = capex_now * crf_now
            lcoe_now = (ann_capex_now + opex_now) / (mi_now * 8760)
            water_now = mi_now * (0.01801528 / 0.002016)

            self.ax_lcoe.scatter(mi_now, lcoe_now, s=90, edgecolor="black")
            self.ax_water.scatter(mi_now, water_now, s=90, edgecolor="black")

        self.ax_lcoe.set_title("LCOE vs H2 production")
        self.ax_lcoe.set_xlabel("H2 production (kg/h)")
        self.ax_lcoe.set_ylabel("LCOE (EUR/kg)")
        self.ax_lcoe.grid(True)
        self.ax_lcoe.legend()

        self.ax_water.set_title("Water needed vs H2 production")
        self.ax_water.set_xlabel("H2 production (kg/h)")
        self.ax_water.set_ylabel("Water needed (kg/h)")
        self.ax_water.grid(True)
        self.ax_water.legend()

        self.fig.tight_layout(pad=3)
        self.canvas.draw()

    def append_history(self):
        r = self.last_result
        self.run_id_counter += 1
        run_id = self.run_id_counter
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        E_H2 = 33.3
        discount = float(self.discount_var.get())

        for t in self.type_list:
            tp = self.type_presets[t]

            if r["mode"] == "Power -> H2":
                Pi_t = r["P_kW"]
                mi_t = Pi_t * tp["eff"] / E_H2
            else:
                mi_t = r["m_dot"]
                Pi_t = mi_t * E_H2 / tp["eff"]

            water_t = mi_t * (0.01801528 / 0.002016)
            capex_t = tp["capex"] * Pi_t
            opex_t = tp["opex"] * capex_t
            crf_t = self.capital_recovery_factor(discount, tp["years"])
            ann_capex_t = capex_t * crf_t
            lcoe_t = (ann_capex_t + opex_t) / (mi_t * 8760)

            self.history.append({
                "RunID": run_id,
                "Timestamp": timestamp,
                "SelectedPreset": r["preset"],
                "Mode": r["mode"],
                "InputValue": r["input_value"],
                "Type": t,
                "H2_kgph": mi_t,
                "Power_kW": Pi_t,
                "Water_kgph": water_t,
                "LCOE_EURperkg": lcoe_t,
            })

        unique_ids = sorted(set(row["RunID"] for row in self.history))
        if len(unique_ids) > self.max_runs_to_keep:
            keep_ids = set(unique_ids[-self.max_runs_to_keep:])
            self.history = [row for row in self.history if row["RunID"] in keep_ids]

        self.refresh_history_table()

    def refresh_history_table(self):
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        for row in reversed(self.history):
            self.history_tree.insert(
                "",
                tk.END,
                values=[
                    row["RunID"],
                    row["Timestamp"],
                    row["SelectedPreset"],
                    row["Mode"],
                    row["InputValue"],
                    row["Type"],
                    f"{row['H2_kgph']:.6f}",
                    f"{row['Power_kW']:.3f}",
                    f"{row['Water_kgph']:.6f}",
                    f"{row['LCOE_EURperkg']:.4f}",
                ],
            )

    def export_results(self):
        if self.last_result is None:
            messagebox.showwarning("No Data", "No results to export. Press Compute first.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            title="Save results as",
        )

        if not file_path:
            return

        with open(file_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Parameter", "Value"])
            for key, value in self.last_result.items():
                writer.writerow([key, value])

        messagebox.showinfo("Export", f"Saved results:\n{file_path}")

    def export_history(self):
        if not self.history:
            messagebox.showwarning("No Data", "No history to export.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            title="Save history as",
        )

        if not file_path:
            return

        columns = [
            "RunID",
            "Timestamp",
            "SelectedPreset",
            "Mode",
            "InputValue",
            "Type",
            "H2_kgph",
            "Power_kW",
            "Water_kgph",
            "LCOE_EURperkg",
        ]

        with open(file_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(self.history)

        messagebox.showinfo("Export", f"Saved history:\n{file_path}")

    def save_figures(self):
        if self.last_result is None:
            messagebox.showwarning("No Data", "No figures to save. Press Compute first.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("PDF files", "*.pdf")],
            title="Save figures as",
        )

        if not file_path:
            return

        self.fig.savefig(file_path, dpi=300)
        messagebox.showinfo("Export", f"Saved figure:\n{file_path}")

    def delete_selected_history(self):
        selected = self.history_tree.selection()

        if not selected:
            messagebox.showwarning("Delete history", "No row selected.")
            return

        values = self.history_tree.item(selected[0], "values")
        run_id = int(values[0])
        row_type = values[5]

        self.history = [
            row for row in self.history
            if not (row["RunID"] == run_id and row["Type"] == row_type)
        ]

        self.refresh_history_table()
        self.status_var.set("Status: Deleted selected history row")

    def clear_history(self):
        if messagebox.askyesno("Confirm clear", "Clear all history?"):
            self.history = []
            self.refresh_history_table()
            self.status_var.set("Status: History cleared")

    def load_selected_history(self):
        selected = self.history_tree.selection()

        if not selected:
            messagebox.showwarning("Load history", "Select a history row first.")
            return

        values = self.history_tree.item(selected[0], "values")

        self.preset_var.set(values[2])
        self.mode_var.set(values[3])
        self.input_value_var.set(float(values[4]))

        self.apply_preset()
        self.compute(False)

        self.status_var.set(f"Status: Loaded run {values[0]}")


if __name__ == "__main__":
    root = tk.Tk()
    app = ElectrolyserApp(root)
    root.mainloop()

