# Model Equations Reference

This document lists every equation extracted directly from
`hospital_patient_flow.stmx` (XMILE / STELLA format).

---

## Simulation Settings

| Property | Value |
|----------|-------|
| Start    | 1 Month |
| Stop     | 30 Months |
| DT       | 0.1 |
| Method   | Euler |
| Time units | Months |

---

## Stocks

```
Waiting_Patient(t)       = Waiting_Patient(t-dt) + (Arrival_Rate - Admission_Rate) * dt
                           INIT = 20

Admitted_Patients(t)     = Admitted_Patients(t-dt) + (Admission_Rate - Discharge_Rate) * dt
                           INIT = 60

Discharged_Patients(t)   = Discharged_Patients(t-dt) + Discharge_Rate * dt
                           INIT = 0

Staff(t)                 = Staff(t-dt) + (Hiring_Rate - Attrition_Rate) * dt
                           INIT = 12
```

---

## Flows

```
Arrival_Rate    = Base_Arrival_Rate * Seasonal_Factor

Admission_Rate  = MIN(Waiting_Patient,
                      MIN(Available_Bed / Admission_Delay,
                          Service_Capacity))

Discharge_Rate  = Admitted_Patients * Service_efficiency / Avg_Treatment_Time

Hiring_Rate     = MAX(0, (Desired_Staff - Staff) / Staff_Adjustment_Time)

Attrition_Rate  = Staff * Atrrition_Factor
```

---

## Auxiliaries

```
Available_Bed       = Bed_Capacity - Admitted_Patients

Congestion_Factor   = Admitted_Patients / Bed_Capacity

Service_efficiency  = MAX(0, 1 - (Alpha * Congestion_Factor))

Service_Capacity    = Staff * Patient_Per_Doctor

Desired_Staff       = Admission_Rate / Patient_Per_Doctor
```

---

## Constants

```
Base_Arrival_Rate     = 18          (patients/month)
Seasonal_Factor       = 1           (dimensionless multiplier)
Bed_Capacity          = 100         (beds)
Avg_Treatment_Time    = 5           (months)
Alpha                 = 0.3         (dimensionless)
Patient_Per_Doctor    = 2           (patients per staff member)
Staff_Adjustment_Time = 10          (months)
Atrrition_Factor      = 0.02        (per month)
Admission_Delay       = 1           (month)
```

---

## Dependency Map

```
Arrival_Rate        ← Base_Arrival_Rate, Seasonal_Factor
Admission_Rate      ← Waiting_Patient, Service_Capacity, Admission_Delay, Available_Bed
Discharge_Rate      ← Admitted_Patients, Service_efficiency, Avg_Treatment_Time
Hiring_Rate         ← Desired_Staff, Staff, Staff_Adjustment_Time
Attrition_Rate      ← Atrrition_Factor, Staff
Available_Bed       ← Bed_Capacity, Admitted_Patients
Congestion_Factor   ← Admitted_Patients, Bed_Capacity
Service_efficiency  ← Congestion_Factor, Alpha
Service_Capacity    ← Staff, Patient_Per_Doctor
Desired_Staff       ← Patient_Per_Doctor, Admission_Rate
```
