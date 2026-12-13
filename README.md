# ICU Mortality & Hospital Quality Study

**Who dies in the ICU, can a simple bedside model match the APACHE IV score, how fairly do hospitals compare, and what does India's ageing mean for future ICU demand?**

A full biostatistics project on 91,713 real ICU stays from 147 hospitals (WiDS Datathon 2020, MIT GOSSIS), plus official Indian demographic data (SRS, Census of India, Technical Group projections). Built for MDS531C Biostatistics, MSc Data Science, CHRIST University. It covers every syllabus unit: descriptive and diagnostic statistics, parametric and non-parametric tests, GLMs and mixed models, epidemiology and demography.

**Interactive dashboard with a mortality risk calculator:** [open the live app](https://icu-mortality-biostatistics.streamlit.app) (`app.py`, built with Streamlit + Plotly)

![India demography](results/figures/08_india_demography.png)

## Key findings

| Question | Answer |
|---|---|
| How accurate is APACHE IV? | AUC 0.863, but it **over-predicts deaths by 27%** in this population (calibration drift). |
| Can 13 bedside variables match it? | Yes: logistic model AUC 0.861 vs APACHE 0.865 on held-out patients; the 95% bootstrap CI of the difference (−0.009 to 0.003) crosses zero, and the model is well calibrated. |
| Strongest risk factors | Ventilation (OR 2.2), metastatic cancer (2.5), cirrhosis (2.5), each GCS point lower (+15% odds); elective surgery is protective (OR 0.28). |
| Do hospitals differ? | After case-mix adjustment (SMR, funnel plot), 9 of 115 hospitals have more deaths than expected and 13 fewer. Variation sits between ICUs (median odds ratio 1.41), not hospitals (1.06). |
| Methods lessons | Cuff and arterial BP agree on average but differ by ±46 mmHg for a single patient; the "diabetes paradox" (OR 0.81 adjusted) survives adjustment, so it points to bias, not protection; lactate is measured in sicker patients (17.2% vs 5.7% mortality). |
| India | Life expectancy 70.0 (urban 73.2, rural 68.6); more girls than boys die in infancy; TFR 2.0 (NRR 0.92); ICU demand projected to rise **~42% by 2036** vs 12% population growth, driven by the 60+ population (+65%). |

## Repository structure

```
icu-mortality-biostatistics/
├── data/
│   ├── raw/                     # put training_v2.csv here (not included, see data/README.md)
│   └── india/                   # official Indian demographic inputs (SRS, Census, Technical Group)
├── notebooks/
│   ├── 01_icu_mortality_units1to5.ipynb   # Units 1–4 + hospital standardisation (Unit 5a) + lab extras
│   └── 02_india_demography_unit5.ipynb    # Indian life tables, fertility, growth models, ICU demand (Unit 5b)
├── results/
│   ├── figures/                 # all charts exported from the notebooks
│   └── tables/                  # life tables, projections, ICU demand index, key numbers
├── app.py                       # interactive Streamlit dashboard (risk calculator, SMR funnel plot, India charts)
├── dashboard_data/              # result files the dashboard reads + the script that makes them
├── requirements.txt
└── README.md
```

## Methods by syllabus unit

| Unit | Methods |
|---|---|
| 1. Introduction | Variable types and levels of measurement, descriptives, skewness, sensitivity, specificity, PPV, NPV, accuracy, ROC/AUC, Youden's J |
| 2. Parametric & non-parametric | One-sample, Welch and paired t; Z tests; F and Bartlett tests; one-way ANOVA + Tukey; two-way ANOVA; ANCOVA; two-factor repeated-measures ANOVA; Pearson, Spearman, chi-square; Wilcoxon, Mann-Whitney, Kruskal-Wallis, Friedman, sign and median tests; Bland-Altman |
| 3. GLMs | Simple and multiple regression with VIF; logistic regression (logit, probit, cloglog links); calibration and bootstrap CI; Poisson vs negative binomial with offset; hierarchical mixed logistic model (patients in ICUs in hospitals) |
| 4. Epidemiology | Cohort risk measures (RR, OR, risk difference, attributable fraction); nested case-control; Mantel-Haenszel; Breslow-Day; ecological correlation; case series; selection, information and confounding bias |
| 5. Demography | Direct and indirect standardisation (SMR, exact Poisson CIs, funnel plot); life tables; IMR; age-standardised death rates; ASFR, TFR, GRR, NRR; arithmetic, geometric, exponential and logistic growth; Pearl-Reed test; demand projection |

## How to run

1. Download `training_v2.csv` from the Kaggle competition **widsdatathon2020** into `data/raw/`.
2. `pip install -r requirements.txt jupyter`
3. Run `notebooks/01_...` then `notebooks/02_...` (a few minutes each).
4. Dashboard: `streamlit run app.py` (opens in your browser).

In Colab, upload the notebook and `training_v2.csv` (and the `data/india/` files for notebook 02) to the same folder.

## Limitations

Retrospective data from mainly US hospitals (about 77% Caucasian); first-24-hour data only; no treatment information and no follow-up time (so no incidence rates). Associations are not causal. The model is a teaching tool and needs external validation (e.g. MIMIC-IV, Indian ICU data) before any clinical use. The India ICU-demand projection borrows the ICU age mix from US data and assumes constant age-specific ICU use.

## Data sources

- WiDS Datathon 2020 / MIT GOSSIS ICU data (Kaggle, competition rules apply; not redistributed here).
- Office of the Registrar General & Census Commissioner, India: SRS Abridged Life Tables 2016–20; SRS age-specific fertility rates 2020 (via MoSPI, *Women and Men in India 2023*); Census of India 1901–2011.
- MoHFW, Report of the Technical Group on Population Projections for India and States 2011–2036 (via MoSPI, *Women and Men in India 2022*).

**Author:** Monisha, MSc Data Science, CHRIST (Deemed to be University), Bengaluru.