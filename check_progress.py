# Run from inside the icu-mortality-biostatistics folder:  python check_progress.py
# Then copy everything it prints and paste it to Claude.
import os, json, subprocess, sys, datetime, importlib.util

def ok(flag): return "DONE" if flag else "NOT YET"
print("=== ICU project progress check ===")
print("Folder:", os.getcwd())
print("Python:", sys.version.split()[0])

# 1. Data in place
raw = "data/raw/training_v2.csv"
print(f"\n[1] ICU data in data/raw/: {ok(os.path.exists(raw))}", f"({os.path.getsize(raw)//1_000_000} MB)" if os.path.exists(raw) else "")
india = ["srs_life_table_nqx_2016_20.csv", "srs_asfr_2020.csv", "census_population_1901_2011.csv", "tg_projections_2011_2036.csv"]
print(f"    India CSVs: {sum(os.path.exists('data/india/' + f) for f in india)} of 4 found")

# 2. Packages
missing = [m for m in ["numpy", "pandas", "scipy", "statsmodels", "sklearn", "matplotlib", "seaborn"] if importlib.util.find_spec(m) is None]
print(f"\n[2] Packages installed: {ok(not missing)}", f"missing: {missing}" if missing else "")
print("    Virtual environment active:", ok(sys.prefix != sys.base_prefix))

# 3. Notebooks run on this computer
for nb in ["notebooks/01_icu_mortality_units1to5.ipynb", "notebooks/02_india_demography_unit5.ipynb"]:
    if not os.path.exists(nb): print(f"\n[3] {nb}: FILE MISSING"); continue
    d = json.load(open(nb, encoding="utf-8"))
    code = [c for c in d["cells"] if c["cell_type"] == "code"]
    ran = sum(1 for c in code if c.get("execution_count")); errs = sum(1 for c in code for o in c.get("outputs", []) if o.get("output_type") == "error")
    mod = datetime.datetime.fromtimestamp(os.path.getmtime(nb)).strftime("%d %b %H:%M")
    print(f"\n[3] {os.path.basename(nb)}: {ran}/{len(code)} cells run, {errs} errors, last saved {mod}")

# 4. GitHub
def git(*a):
    try: return subprocess.run(["git", *a], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception: return ""
remote = git("remote", "get-url", "origin")
print(f"\n[4] Git repo set up: {ok(os.path.isdir('.git'))} | GitHub remote: {remote or 'none'}")
print("    Commits:", git("rev-list", "--count", "HEAD") or 0)

# 5. README dashboard link
readme = open("README.md", encoding="utf-8").read() if os.path.exists("README.md") else ""
print(f"\n[5] Dashboard link added to README: {ok('add your shared dashboard link here' not in readme and 'claude.ai' in readme)}")
print("\n=== Copy everything above and paste it to Claude ===")
