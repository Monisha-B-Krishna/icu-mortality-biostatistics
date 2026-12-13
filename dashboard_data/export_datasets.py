# Turns results.json (written by ICU_Mortality_Study.ipynb) into the dashboard's data files.
import json, math, os
R = json.load(open("results.json"))
SRC = open(__file__).read()
os.makedirs("datasets", exist_ok=True)
def clean(v):
    if isinstance(v, float): return None if math.isnan(v) else v
    return v
def out(name, rows, note):
    rows = [{k: clean(v) for k, v in r.items()} for r in rows]
    meta = [{"label": "export_datasets.py", "value": SRC, "type": "code", "lang": "python"},
            {"label": "Analysis", "value": f"ICU_Mortality_Study.ipynb, {note}"},
            {"label": "Input", "value": "WiDS Datathon 2020 training_v2.csv (91,713 ICU stays, MIT GOSSIS)"}]
    json.dump({"rows": rows, "meta": meta}, open(f"datasets/{name}.json", "w"))

smr = R["smr"]
r1 = lambda x: round(x, 1); r3 = lambda x: round(x, 3)
d = R["diabetes"]
out("kpis", [{
    "patients": R["n"], "hospitals": R["hospitals"], "mortality_pct": r1(R["mortality"] * 100),
    "model_auc": r3(R["model_auc"]), "apache_auc": r3(R["apache_auc_test"]),
    "auc_diff_lo": r3(R["auc_diff_ci"][0]), "auc_diff_hi": r3(R["auc_diff_ci"][1]),
    "apache_overpredict_pct": round((1 - R["apache_oe"]) * 100),
    "mor_hospital": round(R["mor"], 2), "mor_icu": round(R["mor_icu"], 2),
    "hosp_assessed": len(smr), "hosp_higher": sum(s["flag"] == "Higher than expected" for s in smr),
    "hosp_lower": sum(s["flag"] == "Lower than expected" for s in smr),
    "bp_bias": r1(R["bp_bias"]), "bp_loa_lo": r1(R["bp_loa"][0]), "bp_loa_hi": r1(R["bp_loa"][1]),
    "diab_crude_or": round(d["crude"], 2), "diab_adj_or": round(d["adj_all"], 2),
    "lactate_measured_pct": r1(R["lactate_missing"]["measured"]), "lactate_not_pct": r1(R["lactate_missing"]["not"]),
}], "sections 1-5")
out("mort_age", [{"age_group": k, "mortality_pct": r1(v)} for k, v in R["mort_by_age"].items()], "section 1.2")
out("icu_rates", [{"icu_type": r["icu_type"], "crude_pct": r["Crude rate %"], "standardised_pct": r["Age-standardised rate %"]} for r in R["dsr"]], "section 5.1")
out("roc", [{"model": "Bedside model", "fpr": r3(a), "tpr": r3(b)} for a, b in R["roc_model"]] +
           [{"model": "APACHE IV", "fpr": r3(a), "tpr": r3(b)} for a, b in R["roc_apache"]], "section 3.4 (test set)")
out("calibration", [{"decile": i + 1, "predicted_pct": r1(c["pred"] * 100), "observed_pct": r1(c["obs"] * 100)} for i, c in enumerate(R["calibration"])], "section 3.4")
LAB = {"age": "Age (per year)", "gcs_total": "GCS (per point)", "d1_heartrate_max": "Max heart rate (per bpm)", "d1_sysbp_min": "Min systolic BP (per mmHg)",
       "d1_spo2_min": "Min SpO2 (per %)", "d1_resprate_max": "Max resp. rate (per breath/min)", "d1_temp_min": "Min temperature (per °C)",
       "ventilated_apache": "Ventilated", "elective_surgery": "Elective surgery", "sepsis": "Sepsis diagnosis", "cirrhosis": "Cirrhosis",
       "solid_tumor_with_metastasis": "Metastatic cancer", "immunosuppression": "Immunosuppressed"}
out("odds_ratios", [{"term": o["term"], "label": LAB[o["term"]], "odds_ratio": r3(o["OR"]), "ci_low": r3(o["2.5%"]), "ci_high": r3(o["97.5%"])}
                    for o in R["OR"] if o["term"] != "Intercept"], "section 3.3")
EL = {"ventilated_apache": "Mechanical ventilation", "sepsis": "Sepsis", "cirrhosis": "Cirrhosis", "solid_tumor_with_metastasis": "Metastatic cancer",
      "immunosuppression": "Immunosuppression", "hepatic_failure": "Hepatic failure", "elective_surgery": "Elective surgery", "diabetes_mellitus": "Diabetes"}
out("exposures", [{"exposure": EL[e["Exposure"]], "risk_exposed_pct": r1(e["Risk exposed %"]), "risk_unexposed_pct": r1(e["Risk unexposed %"]),
                   "relative_risk": round(e["RR"], 2), "rr_ci": f'{e["RR 95% CI"][0]:.2f}–{e["RR 95% CI"][1]:.2f}', "odds_ratio": round(e["OR"], 2)} for e in R["epi"]], "section 4.1")
out("smr", [{"hospital": f'H{s["hospital_id"]}', "admissions": s["n"], "observed": s["obs"], "expected": round(s["exp"], 1), "smr": round(s["SMR"], 2),
             "ci_low": round(s["lo95"], 2) if s["lo95"] == s["lo95"] else 0, "ci_high": round(s["hi95"], 2), "status": s["flag"]} for s in smr], "section 5.2 (APACHE IV recalibrated)")
out("model_coef", [{"term": k, "coef": v, "low": R["feat_ranges"].get(k, [0, 0, 1])[0], "typical": R["feat_ranges"].get(k, [0, 0, 1])[1],
                    "high": R["feat_ranges"].get(k, [0, 0, 1])[2]} for k, v in R["coef"].items()], "section 3.3 (logistic regression, 70% training split)")
out("apache_cutoffs", [{"cutoff": c["cut-off"], "sensitivity_pct": r1(c["Sensitivity"] * 100), "specificity_pct": r1(c["Specificity"] * 100),
                        "ppv_pct": r1(c["PPV"] * 100), "npv_pct": r1(c["NPV"] * 100), "flagged_pct": r1(c["Flagged %"] * 100)} for c in R["diag_table"]], "section 1.3")
print(sorted(os.listdir("datasets")))
