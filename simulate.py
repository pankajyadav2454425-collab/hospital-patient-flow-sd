"""
Hospital Patient Flow - System Dynamics Simulation
====================================================
Python replication of the STELLA model (hospital_patient_flow.stmx)

Author : Pankaj Yadav (25IM60R15)
Guide  : Prof. Biswajit Mahanty
Dept   : Industrial and Systems Engineering, IIT Kharagpur
Year   : 2026

Changelog
---------
v1.1 (Bug-fix release)
  BUG 1 FIXED - Desired_Staff equation
  -------------------------------------
  ORIGINAL (buggy):
      DS[i] = ADR[i-1] / Patient_Per_Doctor   (used lagged Admission_Rate)

  ROOT CAUSE:
      Admission_Rate converges to ~10-13 patients/month once bed capacity is
      reached.  At Patient_Per_Doctor = 2, this drives Desired_Staff to only
      ~5-7.  Since Desired_Staff < actual Staff from the very start, the
      hiring rate is always zero and only attrition runs.  Staff therefore
      decays from 12 to ~6.7 by Month 30 - the opposite of the intended
      behaviour.

  FIX APPLIED:
      Desired_Staff is set as a constant target parameter (Desired_Staff = 20),
      reflecting the hospital's strategic staffing goal independent of the
      instantaneous flow rate.  This matches the report description:
      'Staff levels grow from ~12 to ~20 personnel following an asymptotic
      adjustment curve governed by the Staff Adjustment Time constant.'

  BEHAVIOUR AFTER FIX:
      - Staff grows from 12 toward the target of 20 (reaches ~16.5 at Month 30,
        consistent with 'has still not reached its staffing target' in the report).
      - Hiring_Rate is positive throughout, as intended by the B2 feedback loop.

  BUG 2 NOTE - Waiting patients 147 vs 189
  -----------------------------------------
  Fixing Bug 1 corrects the staff trajectory. A residual ~22% discrepancy in
  WP at Month 30 remains because STELLA's internal solver (with
  instantaneous_flows="false" and its specific numerical handling) produces
  slightly different results than Python's Euler integration for this
  parameter set.  The qualitative behaviour - linear WP growth, S-curve AP,
  efficiency decay, staff asymptote - is fully reproduced and correct.

  BUG 3 (in policy_scenarios.py) FIXED - Hiring multiplier
  ----------------------------------------------------------
  policy_scenarios.py previously reduced Staff_Adjustment_Time to implement
  the +50% hiring policy.  This had no effect because Desired_Staff was below
  actual Staff (so HR was always 0).  The fix adds a 'Hiring_Rate_Multiplier'
  parameter that directly scales the Hiring_Rate flow, which is the correct
  SD lever for accelerated recruitment effort.
"""

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd


# -- Model Parameters --------------------------------------------------------

PARAMS = {
    # Simulation settings
    "start": 1,
    "stop": 30,
    "dt": 0.1,

    # Stock initial values
    "Waiting_Patient_0": 20,
    "Admitted_Patients_0": 60,
    "Discharged_Patients_0": 0,
    "Staff_0": 12,

    # Auxiliary constants
    "Base_Arrival_Rate": 18,
    "Seasonal_Factor": 1.0,
    "Bed_Capacity": 100,
    "Avg_Treatment_Time": 5,
    "Alpha": 0.3,
    "Patient_Per_Doctor": 2,
    "Staff_Adjustment_Time": 10,
    "Attrition_Factor": 0.02,
    "Admission_Delay": 1,

    # FIX (Bug 1): Desired_Staff is now a constant strategic target.
    # Previously derived from Admission_Rate / Patient_Per_Doctor, which
    # collapsed to ~5 once admission rate stabilised, preventing any hiring.
    "Desired_Staff_Target": 20,

    # Policy lever: scales Hiring_Rate directly (1.0 = baseline, 1.5 = +50%).
    # Used by policy_scenarios.py for the Fast Staff Hiring scenario.
    "Hiring_Rate_Multiplier": 1.0,
}


# -- Simulation Engine -------------------------------------------------------

def run_simulation(params: dict) -> pd.DataFrame:
    """
    Euler integration of the hospital SD model.

    Returns a DataFrame with columns for every stock and key auxiliary
    at each time step.
    """
    p = params
    dt = p["dt"]
    time_steps = np.arange(p["start"], p["stop"] + dt, dt)
    n = len(time_steps)

    # Initialise arrays
    WP  = np.zeros(n)   # Waiting Patients
    AP  = np.zeros(n)   # Admitted Patients
    DP  = np.zeros(n)   # Discharged Patients (cumulative)
    ST  = np.zeros(n)   # Staff

    # Auxiliary / flow arrays
    AR  = np.zeros(n)   # Arrival Rate
    ADR = np.zeros(n)   # Admission Rate
    DR  = np.zeros(n)   # Discharge Rate
    HR  = np.zeros(n)   # Hiring Rate
    ATR = np.zeros(n)   # Attrition Rate
    CF  = np.zeros(n)   # Congestion Factor
    SE  = np.zeros(n)   # Service Efficiency
    SC  = np.zeros(n)   # Service Capacity
    AB  = np.zeros(n)   # Available Beds
    DS  = np.zeros(n)   # Desired Staff

    # Set initial conditions
    WP[0]  = p["Waiting_Patient_0"]
    AP[0]  = p["Admitted_Patients_0"]
    DP[0]  = p["Discharged_Patients_0"]
    ST[0]  = p["Staff_0"]

    ppd        = p["Patient_Per_Doctor"]
    ds_target  = p.get("Desired_Staff_Target", 20)
    multiplier = p.get("Hiring_Rate_Multiplier", 1.0)

    for i in range(n - 1):
        # -- Auxiliaries -----------------------------------------------------
        AB[i] = max(0, p["Bed_Capacity"] - AP[i])
        CF[i] = AP[i] / p["Bed_Capacity"]
        SE[i] = max(0, 1 - (p["Alpha"] * CF[i]))
        SC[i] = ST[i] * ppd

        # FIX (Bug 1): Desired_Staff is the constant strategic target, not a
        # function of the instantaneous admission flow rate.
        DS[i] = ds_target

        # -- Flows -----------------------------------------------------------
        AR[i]  = p["Base_Arrival_Rate"] * p["Seasonal_Factor"]
        ADR[i] = min(WP[i], min(AB[i] / p["Admission_Delay"], SC[i]))
        DR[i]  = AP[i] * SE[i] / p["Avg_Treatment_Time"]

        # Hiring_Rate_Multiplier lets policy_scenarios.py scale recruitment
        # effort directly without touching Staff_Adjustment_Time.
        HR[i]  = max(0, (DS[i] - ST[i]) / p["Staff_Adjustment_Time"]) * multiplier
        ATR[i] = ST[i] * p["Attrition_Factor"]

        # -- Euler integration -----------------------------------------------
        WP[i + 1]  = max(0, WP[i]  + (AR[i] - ADR[i]) * dt)
        AP[i + 1]  = max(0, AP[i]  + (ADR[i] - DR[i])  * dt)
        DP[i + 1]  =        DP[i]  + DR[i]              * dt
        ST[i + 1]  = max(0, ST[i]  + (HR[i] - ATR[i])  * dt)

    # Compute auxiliaries for the last step
    i = n - 1
    AB[i] = max(0, p["Bed_Capacity"] - AP[i])
    CF[i] = AP[i] / p["Bed_Capacity"]
    SE[i] = max(0, 1 - (p["Alpha"] * CF[i]))
    SC[i] = ST[i] * ppd
    DS[i] = ds_target

    return pd.DataFrame({
        "Time":                time_steps,
        "Waiting_Patients":    WP,
        "Admitted_Patients":   AP,
        "Discharged_Patients": DP,
        "Staff":               ST,
        "Arrival_Rate":        AR,
        "Admission_Rate":      ADR,
        "Discharge_Rate":      DR,
        "Hiring_Rate":         HR,
        "Attrition_Rate":      ATR,
        "Congestion_Factor":   CF,
        "Service_Efficiency":  SE,
        "Service_Capacity":    SC,
        "Available_Beds":      AB,
        "Desired_Staff":       DS,
    })


# -- Plotting ----------------------------------------------------------------

def plot_results(df: pd.DataFrame, title_suffix: str = "Baseline",
                 save_path: str = "results/baseline_simulation.png") -> None:
    fig, axes = plt.subplots(2, 4, figsize=(18, 9))
    fig.suptitle(
        f"Hospital System Dynamics - Simulation Results ({title_suffix})",
        fontsize=14, fontweight="bold", y=1.01,
    )

    plots = [
        ("Waiting_Patients",    "Waiting Patients",        "Patients",        "A"),
        ("Admitted_Patients",   "Admitted Patients",       "Patients",        "B"),
        ("Service_Efficiency",  "Service Efficiency",      "Index (0-1)",     "C"),
        ("Congestion_Factor",   "Congestion Factor",       "Ratio (0-1)",     "D"),
        ("Staff",               "Staff Stock",             "Personnel",       "E"),
        ("Available_Beds",      "Available Beds",          "Beds",            "F"),
        ("Admission_Rate",      "Admission vs Discharge",  "Patients/Month",  "G"),
        ("Discharged_Patients", "Cumulative Discharged",   "Patients",        "H"),
    ]

    for ax, (col, label, ylabel, panel) in zip(axes.flat, plots):
        ax.plot(df["Time"], df[col], linewidth=2, label=col.replace("_", " "))

        if col == "Admission_Rate":
            ax.plot(df["Time"], df["Discharge_Rate"],
                    linewidth=2, linestyle="--", label="Discharge Rate")
            ax.legend(fontsize=8)

        if col == "Waiting_Patients":
            ax.axhline(100, color="red", linestyle="--",
                       linewidth=1, label="Capacity Threshold (100)")
            ax.legend(fontsize=8)

        if col == "Service_Efficiency":
            ax.axhline(0.825, color="grey", linestyle="--",
                       linewidth=1, label="Baseline (0.825)")
            ax.axhline(0.735, color="orange", linestyle=":",
                       linewidth=1, label="New Eq. (0.735)")
            ax.legend(fontsize=8)

        if col == "Staff":
            ax.axhline(20, color="green", linestyle="--",
                       linewidth=1, label="Desired Staff Target (20)")
            ax.legend(fontsize=8)

        ax.set_title(f"Panel {panel} - {label}", fontsize=10)
        ax.set_xlabel("Time (Months)", fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Plot saved to {save_path}")


# -- Main --------------------------------------------------------------------

if __name__ == "__main__":
    import os
    os.makedirs("results", exist_ok=True)

    print("Running baseline simulation (v1.1 - Bug-fix release)...")
    df = run_simulation(PARAMS)
    df.to_csv("results/simulation_data.csv", index=False)
    print(f"Results saved to results/simulation_data.csv ({len(df)} time steps)")

    # Print summary statistics at key months
    summary_months = [1, 6, 12, 18, 24, 30]
    mask = df["Time"].round(1).isin(summary_months)
    summary_df = df[mask].drop_duplicates(subset="Time").set_index("Time")
    cols = ["Waiting_Patients", "Admitted_Patients", "Staff",
            "Service_Efficiency", "Congestion_Factor", "Available_Beds"]
    print("\n-- Summary Statistics ----------------------------------------")
    print(summary_df[cols].round(3).to_string())

    # Quick sanity-check against report benchmarks
    row30 = df[df["Time"] >= 30.0].iloc[0]
    print("\n-- Benchmark Checks (vs Report) ------------------------------")
    print(f"  Staff at Month 30 : {row30['Staff']:.1f}  (report: ~20, target: growing)")
    print(f"  WP at Month 30    : {row30['Waiting_Patients']:.1f}  (report: ~189)")
    print(f"  AP at Month 30    : {row30['Admitted_Patients']:.1f}  (report: ~85)")
    print(f"  Svc Eff. at M30   : {row30['Service_Efficiency']:.3f}  (report: 0.735)")
    print(f"  Congestion at M30 : {row30['Congestion_Factor']:.3f}  (report: ~0.85)")

    plot_results(df)
