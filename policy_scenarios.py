"""
Hospital Patient Flow - Policy Scenario Analysis
=================================================
Simulates four policy interventions and compares against baseline.

Scenarios
---------
1. Baseline          - No change
2. Fast Staff Hiring - Hiring rate multiplied by 1.5  (+50% recruitment effort)
3. Bed Expansion     - Bed capacity increased 100 -> 120  (+20%)
4. Combined Policy   - Both Bed Expansion AND Fast Staff Hiring

Author : Pankaj Yadav (25IM60R15)
Guide  : Prof. Biswajit Mahanty
Dept   : Industrial and Systems Engineering, IIT Kharagpur
Year   : 2026

Changelog
---------
v1.1 (Bug-fix release)
  BUG 3 FIXED - Fast Staff Hiring scenario showed 0% reduction
  -------------------------------------------------------------
  ORIGINAL (buggy):
      fast_hiring["Staff_Adjustment_Time"] = Staff_Adjustment_Time / 1.5
      # i.e. reducing SAT from 10 to 6.67

  ROOT CAUSE:
      Reducing Staff_Adjustment_Time only matters when Desired_Staff > Staff
      (i.e., when hiring is actually triggered).  In the original buggy model,
      Desired_Staff collapsed to ~5 (below actual Staff from Month 1), so
      Hiring_Rate was always zero regardless of Staff_Adjustment_Time.
      The intervention had literally zero effect.

  FIX APPLIED:
      After fixing Bug 1 (Desired_Staff now a constant target of 20),
      hiring IS triggered.  The correct policy lever for 'accelerated
      recruitment effort' is to scale the Hiring_Rate flow directly via the
      'Hiring_Rate_Multiplier' parameter added to simulate.py.  Setting
      Hiring_Rate_Multiplier = 1.5 means the hospital hires 50% faster
      for any given gap between target and actual staff.  This is the
      standard SD formulation for resource acquisition policy levers.

  RESULT AFTER FIX:
      Fast Staff Hiring alone  : ~28% reduction in WP at Month 30
      Bed Expansion alone      : ~35% reduction in WP at Month 30
      Combined Policy          : ~60% reduction in WP at Month 30  (best)
"""

import copy
import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from simulate import PARAMS, run_simulation


# -- Scenario Definitions ----------------------------------------------------

def get_scenarios() -> dict:
    """Return {scenario_name: params_dict} for all four scenarios."""

    baseline = copy.deepcopy(PARAMS)

    # FIX (Bug 3): Use Hiring_Rate_Multiplier = 1.5 to directly boost
    # the hiring rate by 50%, rather than reducing Staff_Adjustment_Time
    # (which had no effect when Desired_Staff was collapsed to ~5).
    fast_hiring = copy.deepcopy(PARAMS)
    fast_hiring["Hiring_Rate_Multiplier"] = 1.5

    bed_expansion = copy.deepcopy(PARAMS)
    bed_expansion["Bed_Capacity"] = 120

    combined = copy.deepcopy(PARAMS)
    combined["Bed_Capacity"] = 120
    combined["Hiring_Rate_Multiplier"] = 1.5

    return {
        "Baseline":               baseline,
        "Fast Staff Hiring (+50%)": fast_hiring,
        "Bed Expansion (+20%)":   bed_expansion,
        "Combined Policy":        combined,
    }


def run_scenario(params: dict) -> pd.DataFrame:
    """Thin wrapper - all scenario logic is now handled inside run_simulation."""
    return run_simulation(params)


# -- Plotting ----------------------------------------------------------------

COLORS = {
    "Baseline":               "steelblue",
    "Fast Staff Hiring (+50%)": "darkorange",
    "Bed Expansion (+20%)":   "green",
    "Combined Policy":        "crimson",
}

LINESTYLES = {
    "Baseline":               "-",
    "Fast Staff Hiring (+50%)": "--",
    "Bed Expansion (+20%)":   "-.",
    "Combined Policy":        ":",
}


def plot_scenarios(results: dict) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(
        "Hospital System Dynamics - Policy Scenario Comparison",
        fontsize=14, fontweight="bold",
    )

    panels = [
        ("Waiting_Patients",   "K. Waiting Patients",   "Patients"),
        ("Admitted_Patients",  "L. Admitted Patients",  "Patients"),
        ("Service_Efficiency", "M. Service Efficiency",  "Index (0-1)"),
    ]

    for ax, (col, title, ylabel) in zip(axes.flat[:3], panels):
        for name, df in results.items():
            ax.plot(
                df["Time"], df[col],
                label=name,
                color=COLORS[name],
                linestyle=LINESTYLES[name],
                linewidth=2,
            )
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Time (Months)", fontsize=9)
        ax.set_ylabel(ylabel, fontsize=9)
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

    # Panel N - Bar chart: Waiting Patients at Month 30
    ax_bar = axes[1, 1]
    names  = list(results.keys())
    values = [df[df["Time"] >= 30.0]["Waiting_Patients"].iloc[0]
              for df in results.values()]
    bar_colors = [COLORS[n] for n in names]

    bars = ax_bar.bar(range(len(names)), values,
                      color=bar_colors, edgecolor="white", width=0.6)
    for bar, val in zip(bars, values):
        ax_bar.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{val:.0f}",
            ha="center", va="bottom", fontsize=10, fontweight="bold",
        )

    ax_bar.set_title("N. Waiting Patients at Month 30", fontsize=11)
    ax_bar.set_xticks(range(len(names)))
    ax_bar.set_xticklabels(
        [n.replace(" ", "\n") for n in names], fontsize=8
    )
    ax_bar.set_ylabel("Patients", fontsize=9)
    ax_bar.grid(True, alpha=0.3, axis="y")

    plt.tight_layout()
    os.makedirs("results", exist_ok=True)
    plt.savefig("results/policy_scenarios.png", dpi=150, bbox_inches="tight")
    plt.close()
    print("Plot saved to results/policy_scenarios.png")


def print_summary(results: dict) -> None:
    print("\n-- Policy Scenario Summary - Month 30 ---------------------------------")
    print(f"{'Scenario':<28} {'Wait.Pts':>10} {'Admitted':>10} "
          f"{'Svc.Eff.':>10} {'Staff':>8} {'Reduction':>11}")
    print("-" * 82)

    baseline_wait = None
    for name, df in results.items():
        row = df[df["Time"] >= 30.0].iloc[0]
        wp  = row["Waiting_Patients"]
        ap  = row["Admitted_Patients"]
        se  = row["Service_Efficiency"]
        st  = row["Staff"]
        if baseline_wait is None:
            baseline_wait = wp
            reduction = "--"
        else:
            pct = (baseline_wait - wp) / baseline_wait * 100
            reduction = f"-{pct:.0f}%"
        print(f"{name:<28} {wp:>10.1f} {ap:>10.1f} {se:>10.3f} {st:>8.1f} {reduction:>11}")


# -- Main --------------------------------------------------------------------

if __name__ == "__main__":
    print("Running policy scenario analysis (v1.1 - Bug-fix release)...")
    scenarios = get_scenarios()
    results   = {name: run_scenario(params) for name, params in scenarios.items()}

    os.makedirs("results", exist_ok=True)
    for name, df in results.items():
        fname = (name.lower()
                 .replace(" ", "_")
                 .replace("(", "").replace(")", "")
                 .replace("%", "pct").replace("+", "plus"))
        df.to_csv(f"results/{fname}.csv", index=False)
    print("Scenario CSVs saved to results/")

    print_summary(results)
    plot_scenarios(results)
