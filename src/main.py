import glob
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

DATA_DIR = "../data/"
OUT_DIR = "./out/"

ALPHA_W = 4.55e-3  # Temperature coefficient of resistivity for tungsten [K^-1]
T0_K = 293.15  # Ambient temperature [K] (~20 °C)

# Wheatstone bridge nominal resistors (balance: Rx = R_var * R2 / R1)
R1_NOM = 100.0  # [Ohm]
R2_NOM = 150.0  # [Ohm]
R_MULT = 10e3  # [Ohm] multiplier resistor used in place of R2 for Rx = 15 kOhm
TOL_R = 0.05  # nominal tolerance of R1 and R2 (±5 %)

os.makedirs(OUT_DIR, exist_ok=True)


def filament_thermal_model(V, R0, beta, I0):
    """Thermal model from R = R0 + beta * V * I, solved for I(V)."""
    V_safe = np.where(np.abs(V) < 1e-12, 1e-12, V)
    return (-R0 + np.sqrt(R0**2 + 4.0 * beta * V_safe**2)) / (2.0 * beta * V_safe) + I0


def linear_model(x, m, q):
    return m * x + q


def bridge_resistors(filename):
    """Return (R1, R2) used in the bridge for a given Wheatstone file."""
    if "15kohm" in filename.lower():
        return R1_NOM, R_MULT  # R2 replaced by 10 kOhm -> Rx = 100 * R_var
    return R1_NOM, R2_NOM


def plot_temp_vs_power(df, base_name, r0_ref=None):
    """Plot filament temperature T [K] vs dissipated power P [W] for all positive bulb data."""
    sub = df[(df["V_V"] > 0) & (df["I_A"] > 0)].copy()
    if sub.empty:
        return

    v = np.asarray(sub["V_V"], dtype=float)
    i = np.asarray(sub["I_A"], dtype=float)

    power = v * i
    r_inst = v / i

    # Use fitted R0 if available, otherwise fall back to lowest-voltage point
    r0 = r0_ref if (r0_ref is not None and r0_ref > 0) else r_inst[0]
    temp_k = T0_K + (1.0 / ALPHA_W) * ((r_inst / r0) - 1.0)

    plt.figure(figsize=(7, 4.5))
    plt.scatter(power, temp_k, s=6, alpha=0.85, label=f"T(P) with R0 = {r0:.3f} Ω")
    plt.title(f"{base_name} - Temperature vs Power")
    plt.xlabel("Dissipated Power P [W]")
    plt.ylabel("Filament Temperature T [K]")
    plt.grid(True, linestyle="--", linewidth=0.5, alpha=0.5)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, f"{base_name}_T_vs_P.png"), dpi=150)
    plt.close()


def fit_file(filepath, save_plot=True):
    df = pd.read_csv(filepath)
    filename = os.path.basename(filepath)
    base_name = os.path.splitext(filename)[0]

    # --- CASE 1: WHEATSTONE BRIDGE ---
    if {"dV_V", "R_ohm"}.issubset(df.columns):
        x = df["R_ohm"].to_numpy()
        y = df["dV_V"].to_numpy()
        popt, pcov = curve_fit(f=linear_model, xdata=x, ydata=y)
        m, q = popt
        dm, dq = np.sqrt(np.diag(pcov))

        R_eq = -q / m
        var_Req = (dq / m) ** 2 + (q * dm / m**2) ** 2 - 2 * (q / m**3) * pcov[0, 1]
        dR_eq = np.sqrt(var_Req)

        # Unknown resistance: Rx = R_var(eq) * R2 / R1
        R1, R2 = bridge_resistors(filename)
        k = R2 / R1
        Rx = R_eq * k
        dRx_fit = dR_eq * k  # fit uncertainty only
        # total: fit + ±5 % tolerance on R1 and R2 (quadrature)
        dRx_tot = abs(Rx) * np.sqrt((dR_eq / R_eq) ** 2 + 2 * TOL_R**2)

        x_fit = np.linspace(x.min(), x.max(), 200)
        y_fit = linear_model(x_fit, m, q)

        xlabel, ylabel = "R_var [Ohm]", "V_W [V]"
        eq_label = (
            f"Fit: m={m:.3e} V/Ohm, q={q:.3f} V\n"
            f"R_var(eq) = {R_eq:.2f} ± {dR_eq:.2f} Ohm\n"
            f"Rx = R_var·R2/R1 = {Rx:.2f} ± {dRx_tot:.2f} Ohm"
        )
        result = {
            "file": filename,
            "method": "Wheatstone Bridge",
            "model": "V_W = m*R + q",
            "param_1": m,
            "err_1": dm,
            "param_2": q,
            "err_2": dq,
            "param_3": np.nan,
            "err_3": np.nan,
            "derived_quantity": "R_var_eq [Ohm]",
            "derived_value": R_eq,
            "derived_err": dR_eq,
            "R1_ohm": R1,
            "R2_ohm": R2,
            "Rx_ohm": Rx,
            "Rx_err_fit": dRx_fit,
            "Rx_err_tot": dRx_tot,
        }

    # --- CASE 2: I-V CURVE (NON-LINEAR BULB) ---
    elif {"V_V", "I_A"}.issubset(df.columns) and "lampadina" in base_name.lower():
        df_trunc = df[(df["V_V"] > 0) & (df["V_V"] < 0.5)]

        x = np.asarray(df_trunc["V_V"], dtype=float)
        y = np.asarray(df_trunc["I_A"], dtype=float)

        popt, pcov = curve_fit(
            filament_thermal_model,
            x,
            y,
            p0=[0.3, 0.8, 0.0],
            bounds=([1e-4, 1e-4, -0.5], [50.0, 50.0, 0.5]),
            maxfev=20000,
        )
        R0, beta, I0 = popt
        dR0, dbeta, dI0 = np.sqrt(np.diag(pcov))

        x_fit = np.linspace(x.min(), x.max(), 300)
        y_fit = filament_thermal_model(x_fit, R0, beta, I0)

        xlabel, ylabel = "Voltage V [V]", "Current I [A]"
        eq_label = (
            f"Fit (V<0.5V): R0={R0:.3f}±{dR0:.3f} Ω, "
            f"β={beta:.3f}±{dbeta:.3f}, I0={I0:.4f}±{dI0:.4f} A"
        )
        result = {
            "file": filename,
            "method": "Ohm's Law (Bulb)",
            "model": "I = (-R0 + sqrt(R0^2 + 4*beta*V^2))/(2*beta*V) + I0",
            "param_1": R0,
            "err_1": dR0,
            "param_2": beta,
            "err_2": dbeta,
            "param_3": I0,
            "err_3": dI0,
            "derived_quantity": "R0 [Ohm]",
            "derived_value": R0,
            "derived_err": dR0,
        }

        if save_plot:
            plot_temp_vs_power(df, base_name, r0_ref=R0)

    # --- CASE 3: I-V CURVE (LINEAR RESISTOR) ---
    elif {"V_V", "I_A"}.issubset(df.columns):
        x = df["V_V"].to_numpy()
        y = df["I_A"].to_numpy()

        popt, pcov = curve_fit(linear_model, x, y)
        m, q = popt
        dm, dq = np.sqrt(np.diag(pcov))

        R = 1.0 / m
        dR = dm / (m**2)

        x_fit = np.linspace(x.min(), x.max(), 200)
        y_fit = linear_model(x_fit, m, q)

        xlabel, ylabel = "Voltage V [V]", "Current I [A]"
        eq_label = f"Fit: I = m·V + q\nR = 1/m = {R:.3f} ± {dR:.3f} Ohm"
        result = {
            "file": filename,
            "method": "Ohm's Law (Resistor)",
            "model": "I = m*V + q",
            "param_1": m,
            "err_1": dm,
            "param_2": q,
            "err_2": dq,
            "param_3": np.nan,
            "err_3": np.nan,
            "derived_quantity": "R [Ohm]",
            "derived_value": R,
            "derived_err": dR,
        }

    else:
        raise ValueError(
            f"Unrecognized column format for {filename}: {list(df.columns)}"
        )

    if save_plot:
        plt.figure(figsize=(7, 4.5))
        plt.scatter(x, y, s=6, alpha=0.85, label="Data")
        plt.plot(x_fit, y_fit, color="crimson", lw=1.2, label=eq_label)
        plt.title(base_name)
        plt.xlabel(xlabel)
        plt.ylabel(ylabel)
        plt.grid(True, linestyle="--", linewidth=0.5, alpha=0.5)
        plt.legend(fontsize=8)
        plt.tight_layout()
        plt.savefig(os.path.join(OUT_DIR, f"{base_name}_fit.png"), dpi=150)
        plt.close()

    return result


if __name__ == "__main__":
    files = sorted(
        glob.glob(os.path.join(DATA_DIR, "wheatstone_Rx*.csv"))
        + glob.glob(os.path.join(DATA_DIR, "ohm_*.csv"))
    )

    results = [fit_file(f, save_plot=True) for f in files]
    summary_table = pd.DataFrame(results)
    summary_table.to_csv("fit_summary_11_files.csv", index=False)
    print(summary_table.to_string(index=False))

    wheat = summary_table.loc[summary_table["method"] == "Wheatstone Bridge"]
    cols = [
        "file",
        "R1_ohm",
        "R2_ohm",
        "derived_value",
        "derived_err",
        "Rx_ohm",
        "Rx_err_fit",
        "Rx_err_tot",
    ]
    wheat_out = wheat.loc[:, cols].rename(
        columns={"derived_value": "R_var_eq", "derived_err": "dR_var_eq"}
    )
    print("\n--- Wheatstone: Rx = R_var(eq) * R2 / R1 ---")
    print(wheat_out.to_string(index=False))
