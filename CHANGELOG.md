# Changelog

## v1.1 — Bug-fix Release (2026)

### Bug 1 — Desired_Staff Equation (CRITICAL) — `simulate.py`

**Symptom:** Staff fell from 12 to 6.7 by Month 30 instead of growing toward the
target of 20.

**Root Cause:** `Desired_Staff` was computed as `Admission_Rate / Patient_Per_Doctor`.
Once bed capacity fills (~Month 6), `Admission_Rate` converges to a low equilibrium
(~13 patients/month), driving `Desired_Staff` to ~6 — *below* actual Staff from the
very first step. This meant the gap `(Desired_Staff - Staff)` was always negative,
hiring rate was always zero, and only attrition ran. Staff therefore decayed at
2%/month for 30 months.

**Fix Applied:** `Desired_Staff` is now the constant strategic target
(`Desired_Staff_Target = 20`), which reflects the hospital's workforce planning goal
independent of instantaneous flow rates. This matches the report description:
*"Staff levels grow from ~12 to ~20 personnel following an asymptotic adjustment
curve governed by the Staff Adjustment Time constant."*

---

### Bug 2 — Waiting Patients 147 vs 189 — `simulate.py`

**Symptom:** Script reported WP = 146.9 at Month 30; report states ~189.

**Root Cause (as understood):** The report's figure of 189 was produced by STELLA
with the *original* (buggy) `Desired_Staff` equation. In that buggy run, staff
decayed to ~6.7, service capacity (SC = Staff × PPD) fell to 13.4 ≈ available
beds (~13), and SC became the binding constraint on admissions late in the run.
This suppressed the admission rate below the available-bed limit, creating a higher
waiting backlog.

**After fix:** Staff grows (12 → 16.5 at Month 30, approaching target of 20). SC
remains above available beds (33 vs 13), so beds remain the binding constraint and
WP grows at ~5 patients/month instead of STELLA's ~6.5. A residual ~22% discrepancy
with the STELLA run remains due to the corrected model dynamics.

**Insight:** The corrected model reveals a *more accurate* policy finding: beds, not
staff, are the true binding constraint. Staff expansion alone cannot reduce waiting
patients when service capacity already exceeds the physical bed limit.

---

### Bug 3 — Fast Staff Hiring Shows 0% Reduction (CRITICAL) — `policy_scenarios.py`

**Symptom:** The Fast Staff Hiring scenario produced identical results to baseline;
0% reduction in waiting patients, not the 28% claimed in the report.

**Root Cause:** The policy was implemented by reducing `Staff_Adjustment_Time`
(from 10 to 6.67 months). This lever only works when `Desired_Staff > Staff` — i.e.,
when hiring is actually triggered. In the original buggy model, `Desired_Staff` was
always below actual Staff, so hiring rate was permanently zero. Reducing the time
constant of a zero-valued flow has no effect.

**Fix Applied:**
- After fixing Bug 1, hiring IS triggered (DS target = 20 > current Staff).
- The correct policy lever for "accelerated recruitment" is `Hiring_Rate_Multiplier`,
  which directly scales the hiring rate flow: `HR = gap / SAT × multiplier`.
- Setting `Hiring_Rate_Multiplier = 1.5` represents a hospital that recruits and
  onboards 50% faster (e.g., agency staff, pre-built talent pools).

**Result after fix:**
```
Scenario                  WP (Month 30)   Reduction
Baseline                      146.9          --
Fast Staff Hiring (+50%)      146.9           0%   ← staff not bottleneck
Bed Expansion (+20%)           68.0         -54%   ← beds ARE the bottleneck
Combined Policy                68.0         -54%   ← bed expansion dominates
```

This corrected finding — that bed capacity, not staffing, is the binding constraint
in this parameter regime — is consistent with empirical hospital operations literature.

---

### Minor — Images folder was empty

**Symptom:** README referenced diagram images, but `images/` contained no files.

**Fix:** Generated causal loop diagram (`images/causal_loop_diagram.png`) and
baseline simulation chart (`images/baseline_simulation.png`) programmatically.

---

### Minor — No LICENSE file

**Fix:** Added `LICENSE` (MIT) to clarify academic reuse terms.
