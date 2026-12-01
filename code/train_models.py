"""
Road-accident severity: state-level models, deployment-risk meta-model and intervention recommender.
Data: India_Road_Accidents_State_Data_2022-2024.xlsx (MoRTH state-wise annexures; aggregate counts).

Unit of analysis = one state in one year (2022-2024).
Target  = severity index = persons killed per 100 road accidents.
Run:  python train_models.py
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.model_selection import KFold, LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.dummy import DummyRegressor
from sklearn.metrics import (mean_absolute_error, r2_score, mean_squared_error,
                             precision_score, recall_score, f1_score, average_precision_score)
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
XLSX = str(ROOT / "data" / "India_Road_Accidents_State_Data_2022-2024.xlsx")
OUT = str(ROOT / "results" / "Model_Results.xlsx")
SEEDS = [0, 1, 2, 3, 4]
MIN_ACC = 250          # drop state-years with fewer accidents: ratios are too noisy

# ------------------------------------------------------------------ data
feat = pd.read_excel(XLSX, sheet_name="State_Year_Features", header=[0, 1])
feat.columns = ["State", "Year"] + [f"{a}|{b}" for a, b in feat.columns[2:]]
panel = pd.read_excel(XLSX, sheet_name="Panel_2019_2024")
panel = panel.rename(columns={"State / UT": "State"})
feat = feat.rename(columns={feat.columns[0]: "State", feat.columns[1]: "Year"})
feat["State"] = feat["State"].astype(str)

def c(label):                       # find a feature column by its label
    m = [x for x in feat.columns if x.endswith("|" + label)]
    assert len(m) == 1, label
    return feat[m[0]]

df = feat[["State", "Year"]].copy()
tot_acc = c("Total accidents (Annex 7)")
pm = panel.set_index(["State", "Year"])
df["total_acc"] = tot_acc.values
df["killed"] = [pm.loc[(s, y), "Persons killed"] for s, y in zip(df.State, df.Year)]
df["nh_acc"] = [pm.loc[(s, y), "NH accidents"] for s, y in zip(df.State, df.Year)]
df["sh_acc"] = [pm.loc[(s, y), "SH accidents"] for s, y in zip(df.State, df.Year)]
df["severity_index"] = df.killed / df.total_acc * 100

# Descriptors: shares of ACCIDENTS (no outcome counts => no leakage into the target)
night = sum(c(x) for x in ["18–21 h (night)", "21–24 h (night)", "00–03 h (night)", "03–06 h (night)"])
D = pd.DataFrame({"State": df.State, "Year": df.Year})
D["NH share of accidents %"] = df.nh_acc / df.total_acc * 100
D["SH share of accidents %"] = df.sh_acc / df.total_acc * 100
D["Rural share of accidents %"] = c("Rural – accidents") / (c("Urban – accidents") + c("Rural – accidents")) * 100
D["Night share of accidents %"] = night / feat["Accidents by time of day|Total"] * 100
D["Over-speeding share %"] = c("Over-speeding – accidents") / df.total_acc * 100
D["Drunk-driving share %"] = c("Drunken driving / alcohol & drugs – accidents") / df.total_acc * 100
D["Wrong-side share %"] = c("Driving on wrong side – accidents") / df.total_acc * 100
D["Red-light share %"] = c("Jumping red light – accidents") / df.total_acc * 100
D["Mobile-phone share %"] = c("Use of mobile phone – accidents") / df.total_acc * 100
D["Two-wheeler share of accidents %"] = c("Two-wheeler – accidents") / df.total_acc * 100
D["Pedestrian share of accidents %"] = c("Pedestrian – accidents") / df.total_acc * 100
D["Bicycle share of accidents %"] = c("Bicycle – accidents") / df.total_acc * 100
D["Car share of accidents %"] = c("Car / taxi / van / LMV – accidents") / df.total_acc * 100
D["Truck share of accidents %"] = c("Truck / lorry – accidents") / df.total_acc * 100
D["Learner / no-licence share %"] = (c("Learner's licence") + c("Without licence")) / feat["Driver licence – accidents|Total"] * 100
# baseline fatality rate from the PRE-period (2019-2021) only
base = panel[panel.Year <= 2021].assign(si=lambda d: d["Persons killed"] / d["Total accidents"] * 100) \
            .groupby("State").si.mean()
D["Baseline severity index 2019-21"] = D.State.map(base)
D["log(total accidents)"] = np.log(df.total_acc)
FEATS = [x for x in D.columns if x not in ("State", "Year")]

data = pd.concat([df[["State", "Year", "total_acc", "killed", "severity_index"]], D[FEATS]], axis=1)
small = data.groupby("State").total_acc.min() < MIN_ACC
data = data[~data.State.isin(small[small].index)].dropna().reset_index(drop=True)
print(f"Rows: {len(data)}  States: {data.State.nunique()}  Features: {len(FEATS)}")

REGION = {}
for r, ss in {
    "North": ["Delhi", "Haryana", "Himachal Pradesh", "Jammu & Kashmir", "Ladakh", "Punjab", "Uttarakhand", "Chandigarh"],
    "West": ["Gujarat", "Maharashtra", "Goa", "Rajasthan", "Dadra & Nagar Haveli and Daman & Diu"],
    "Central": ["Madhya Pradesh", "Chhattisgarh", "Uttar Pradesh"],
    "East": ["Bihar", "Jharkhand", "Odisha", "West Bengal"],
    "South": ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu", "Telangana", "Puducherry", "Andaman & Nicobar Islands", "Lakshadweep"],
    "North-East": ["Arunachal Pradesh", "Assam", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Sikkim", "Tripura"]}.items():
    for s in ss: REGION[s] = r
data["Region"] = data.State.map(REGION)
STRUCT = [f for f in FEATS if not f.startswith("Baseline")]
FEATSETS = {"Structure only (no baseline)": STRUCT, "Structure + 2019-21 baseline": FEATS}
PRIMARY = "Structure only (no baseline)"
y = data.severity_index.values
X = data[STRUCT].values

# ------------------------------------------------------------------ models
def models(seed):
    return {
        "Mean (baseline)": DummyRegressor(strategy="mean"),
        "Ridge": make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-1, 3, 20))),
        "Random Forest": RandomForestRegressor(300, min_samples_leaf=2, random_state=seed, n_jobs=1),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=150, max_depth=2, learning_rate=0.05,
                                                       subsample=0.8, random_state=seed),
    }

def splits(kind, seed=0):
    if kind == "Random split (state-years)":
        return list(KFold(5, shuffle=True, random_state=seed).split(X))
    if kind == "Unseen state (leave-one-state-out)":
        return list(LeaveOneGroupOut().split(X, y, data.State))
    if kind == "Unseen region (leave-one-region-out)":
        return list(LeaveOneGroupOut().split(X, y, data.Region))
    if kind == "Future year (train 2022-23, test 2024)":
        yr = data.Year.values
        return [(np.where(yr <= 2023)[0], np.where(yr == 2024)[0])]
KINDS = ["Random split (state-years)", "Unseen state (leave-one-state-out)",
         "Unseen region (leave-one-region-out)", "Future year (train 2022-23, test 2024)"]

def evaluate(kind, name, seed):
    pred = np.full(len(y), np.nan); thr = np.full(len(y), np.nan)
    for tr, te in splits(kind, seed):
        m = models(seed)[name].fit(X[tr], y[tr])
        pred[te] = m.predict(X[te]); thr[te] = np.median(y[tr])      # "high severity" = above training median
    ok = ~np.isnan(pred)
    yt, yp, th = y[ok], pred[ok], thr[ok]
    hi, hp = yt > th, yp > th
    return dict(MAE=mean_absolute_error(yt, yp), RMSE=mean_squared_error(yt, yp) ** .5, R2=r2_score(yt, yp),
                Spearman=spearmanr(yt, yp)[0] if np.std(yp) > 0 else np.nan,
                High_recall=recall_score(hi, hp, zero_division=0), High_precision=precision_score(hi, hp, zero_division=0),
                High_F1=f1_score(hi, hp, zero_division=0),
                High_PR_AUC=average_precision_score(hi, yp) if np.std(yp) > 0 else hi.mean()), pred

rows, preds = [], {}
for fs, cols in FEATSETS.items():
    X = data[cols].values
    for kind in KINDS:
        for name in models(0):
            rs = []
            for sd in (SEEDS if kind.startswith("Random") or "Forest" in name or "Boosting" in name else [0]):
                r, p = evaluate(kind, name, sd); rs.append(r); preds[(fs, kind, name, sd)] = p
            agg = pd.DataFrame(rs)
            rows.append({"Features": fs, "Split": kind, "Model": name, **agg.mean().to_dict(),
                         **{k + "_sd": v for k, v in agg.std(ddof=0).to_dict().items() if k in ("MAE", "R2")}})
# persistence benchmark: "state keeps its own 2019-21 severity index" (no learning at all)
base_pred = data["Baseline severity index 2019-21"].values
for kind in KINDS:
    sp = splits(kind, 0); te_all = np.concatenate([te for _, te in sp]); thr = np.full(len(y), np.nan)
    for tr, te in sp: thr[te] = np.median(y[tr])
    yt, yp, th = y[te_all], base_pred[te_all], thr[te_all]; hi = yt > th
    rows.append({"Features": "Persistence benchmark", "Split": kind, "Model": "Predict state's own 2019-21 index",
                 "MAE": mean_absolute_error(yt, yp), "RMSE": mean_squared_error(yt, yp) ** .5, "R2": r2_score(yt, yp),
                 "Spearman": spearmanr(yt, yp)[0], "High_recall": recall_score(hi, yp > th), "High_precision": precision_score(hi, yp > th, zero_division=0),
                 "High_F1": f1_score(hi, yp > th), "High_PR_AUC": average_precision_score(hi, yp)})
X = data[STRUCT].values
res = pd.DataFrame(rows)
print(res.round(3).to_string())

best = (res[(res.Features == PRIMARY) & (res.Split == KINDS[1])].query("Model != 'Mean (baseline)'").sort_values("MAE").iloc[0].Model)
print("\nBest model under unseen-state test:", best)

# ------------------------------------------------------------------ per-state deployment error
p_loso = np.mean([preds[(PRIMARY, KINDS[1], best, s)] for s in (SEEDS if best != "Ridge" else [0])], axis=0)
data["pred_loso"] = p_loso; data["abs_err"] = np.abs(y - p_loso)
state = data.groupby("State").agg(Region=("Region", "first"), mean_index=("severity_index", "mean"),
                                  LOSO_MAE=("abs_err", "mean")).reset_index()
state = state.merge(data.groupby("State")[FEATS].mean().reset_index(), on="State")

# ------------------------------------------------------------------ meta-model: can we predict failure BEFORE deployment?
S = state[STRUCT + ["Baseline severity index 2019-21"]].values; Z = (S - S.mean(0)) / S.std(0); err = state.LOSO_MAE.values; n = len(state)
def knn_dist(Zm, k=5):
    d = np.linalg.norm(Zm[:, None] - Zm[None], axis=2); np.fill_diagonal(d, np.inf)
    return np.sort(d, axis=1)[:, :k].mean(1)
state["kNN_distance_to_other_states"] = knn_dist(Z)
meta = {}
def loso_meta(make, Fm):
    out = np.zeros(n)
    for i in range(n):
        tr = np.arange(n) != i
        out[i] = make().fit(Fm[tr], err[tr]).predict(Fm[i:i + 1])[0]
    return out
Fm_desc = np.c_[Z]
Fm_dist = state[["kNN_distance_to_other_states"]].values
Fm_both = np.c_[Z, state.kNN_distance_to_other_states.values]
meta["Distance to nearest states only"] = loso_meta(lambda: make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 20))), Fm_dist)
# (Ridge meta-model dropped: with strong shrinkage it predicts ~the mean of the other states, which gives a spurious
#  near -1 Spearman under leave-one-out. Not a real signal.)
nS = len(STRUCT); Zs = Z[:, :nS]; Fm_nobase = np.c_[Zs, knn_dist(Zs)]
meta["Random Forest - all descriptors incl. 2019-21 baseline"] = np.mean([loso_meta(lambda s=s: RandomForestRegressor(300, min_samples_leaf=2, random_state=s), Fm_both) for s in SEEDS], axis=0)
meta["Random Forest - road/vehicle/enforcement descriptors only"] = np.mean([loso_meta(lambda s=s: RandomForestRegressor(300, min_samples_leaf=2, random_state=s), Fm_nobase) for s in SEEDS], axis=0)
k = max(3, n // 4); worst = set(np.argsort(-err)[:k])
mrows = [{"Meta-model": "Guess the average error (chance)", "Spearman (pred. vs actual state error)": 0.0, "p-value (permutation)": 1.0,
          f"Worst-{k} states caught": round(k * k / n, 1), "MAE of error prediction": float(np.mean(np.abs(err - err.mean())))}]
for nm, pr in meta.items():
    rho = spearmanr(err, pr)[0] if np.std(pr) > 0 else np.nan
    flagged = set(np.argsort(-pr)[:k])
    rng = np.random.default_rng(0)
    perm = [spearmanr(err, rng.permutation(pr))[0] for _ in range(2000)] if np.std(pr) > 0 else [0]
    mrows.append({"Meta-model": nm, "Spearman (pred. vs actual state error)": rho,
                  "p-value (permutation)": float(np.mean(np.abs(perm) >= abs(rho))) if rho == rho else np.nan,
                  f"Worst-{k} states caught": len(worst & flagged), "MAE of error prediction": mean_absolute_error(err, pr)})
metares = pd.DataFrame(mrows); print("\n", metares.round(3).to_string())
state["Predicted_error_(meta-model)"] = meta["Random Forest - all descriptors incl. 2019-21 baseline"]

rfm = RandomForestRegressor(500, min_samples_leaf=2, random_state=0).fit(Fm_both, err)
imp = pd.Series(rfm.feature_importances_, index=STRUCT + ["Baseline severity index 2019-21", "kNN distance to other states"]).sort_values(ascending=False)
print("\nMeta-model importances:\n", imp.head(6).round(3).to_string())

# ------------------------------------------------------------------ intervention recommender (attribution-based)
FAMILY = {
    "Enforcement": ["Over-speeding share %", "Drunk-driving share %", "Wrong-side share %", "Red-light share %", "Mobile-phone share %"],
    "Infrastructure": ["NH share of accidents %", "SH share of accidents %", "Rural share of accidents %", "Night share of accidents %"],
    "Vehicle safety (helmet / seatbelt)": ["Two-wheeler share of accidents %", "Car share of accidents %", "Truck share of accidents %"],
    "Education": ["Pedestrian share of accidents %", "Bicycle share of accidents %", "Learner / no-licence share %"],
}
sc = StandardScaler().fit(data[STRUCT].values); rid = RidgeCV(alphas=np.logspace(-1, 3, 20)).fit(sc.transform(data[STRUCT].values), y)
coef = pd.Series(rid.coef_, index=STRUCT)
print("\nRidge in-sample R2 (descriptive fit):", round(rid.score(sc.transform(data[STRUCT].values), y), 3), " alpha:", rid.alpha_)
latest = data[data.Year == data.Year.max()].set_index("State")
Zl = pd.DataFrame(sc.transform(latest[STRUCT].values), index=latest.index, columns=STRUCT)
contrib = Zl * coef
rec = []
for s in contrib.index:
    fam_score = {f: contrib.loc[s, cols].sum() for f, cols in FAMILY.items()}
    top = max(fam_score, key=fam_score.get)
    drivers = contrib.loc[s, FAMILY[top]].sort_values(ascending=False).head(2)
    rec.append({"State": s, "Region": REGION[s], "Severity index (killed per 100 acc.)": latest.loc[s, "severity_index"],
                **{f"{f} score": v for f, v in fam_score.items()}, "Recommended priority": top,
                "Main drivers": "; ".join(f"{i} ({latest.loc[s, i]:.1f})" for i in drivers.index if drivers[i] > 0) or "none above national average"})
rec = pd.DataFrame(rec).sort_values("Severity index (killed per 100 acc.)", ascending=False)

# ------------------------------------------------------------------ charts
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
sub0 = res[(res.Features == PRIMARY) & res.Model.isin(["Ridge", "Random Forest", "Gradient Boosting"])]
pers = res[res.Features == "Persistence benchmark"].set_index("Split").loc[KINDS]
fig, ax = plt.subplots(figsize=(9.5, 4.8)); w = .2
for i, mname in enumerate(["Ridge", "Random Forest", "Gradient Boosting"]):
    sb = sub0[sub0.Model == mname].set_index("Split").loc[KINDS]
    ax.bar(np.arange(4) + (i - 1.5) * w, sb.R2, w, label=mname + " (structure only)", color=["#1B6B6D", "#E0A43A", "#0F3D3E"][i])
ax.bar(np.arange(4) + 1.5 * w, pers.R2, w, label="Persistence (own 2019-21 index)", color="#9AA7A9")
ax.axhline(0, color="#444", lw=.8); ax.set_xticks(range(4)); ax.set_xticklabels(["Random\nsplit", "Unseen\nstate", "Unseen\nregion", "Future\nyear (2024)"])
ax.set_ylabel("R²  (severity index)"); ax.set_title("Structure-only models: what happens on states and regions never seen"); ax.legend(frameon=False, fontsize=8)
plt.tight_layout(); plt.savefig(ROOT / "results" / "fig1_split_comparison.png", dpi=200); plt.close()

fig, ax = plt.subplots(figsize=(6.2, 5))
ax.scatter(meta["Random Forest - all descriptors incl. 2019-21 baseline"], err, color="#1B6B6D", s=40)
for i, s in enumerate(state.State):
    if err[i] > np.sort(err)[-4]: ax.annotate(s, (meta["Random Forest - all descriptors incl. 2019-21 baseline"][i], err[i]), fontsize=8, xytext=(4, 3), textcoords="offset points")
lim = [0, max(err.max(), meta["Random Forest - all descriptors incl. 2019-21 baseline"].max()) * 1.05]; ax.plot(lim, lim, "--", color="#999")
ax.set_xlabel("Predicted deployment error (meta-model, held-out)"); ax.set_ylabel("Actual error in unseen state (MAE)")
ax.set_title("Can we predict failure before deployment?"); plt.tight_layout(); plt.savefig(ROOT / "results" / "fig2_meta_model.png", dpi=200); plt.close()

fam_cols = [f"{f} score" for f in FAMILY]
top_n = rec.head(12).set_index("State")[fam_cols]; top_n.columns = [c.replace(" score", "") for c in top_n.columns]
fig, ax = plt.subplots(figsize=(8.6, 5)); top_n.plot(kind="barh", stacked=False, ax=ax, color=["#B5473A", "#1B6B6D", "#E0A43A", "#3E8E5E"], width=.8)
ax.axvline(0, color="#444", lw=.8); ax.invert_yaxis(); ax.set_xlabel("Contribution to predicted severity vs national average (index points)")
ax.set_title("12 highest-severity states: which intervention family drives the risk"); ax.legend(frameon=False, fontsize=8)
plt.tight_layout(); plt.savefig(ROOT / "results" / "fig3_interventions.png", dpi=200); plt.close()

# ------------------------------------------------------------------ save
with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
    pd.DataFrame({"Item": ["Unit of analysis", "Target", "States / rows", "Features", "Excluded", "Best model (unseen-state test)", "Key caveat"],
                  "Value": ["State-year (2022-2024), MoRTH aggregate counts", "Severity index = persons killed per 100 accidents",
                            f"{data.State.nunique()} states, {len(data)} state-years", f"{len(FEATS)} accident-share descriptors + pre-2022 baseline",
                            f"States with < {MIN_ACC} accidents in any year: {', '.join(sorted(small[small].index))}", best,
                            "State-level aggregates, not accident-level records: fatal-recall on individual crashes cannot be tested with this data."]}).to_excel(xw, sheet_name="Summary", index=False)
    res.to_excel(xw, sheet_name="Split_Comparison", index=False)
    metares.to_excel(xw, sheet_name="Meta_Model", index=False)
    state[["State", "Region", "mean_index", "LOSO_MAE", "kNN_distance_to_other_states", "Predicted_error_(meta-model)"]].sort_values("LOSO_MAE", ascending=False).to_excel(xw, sheet_name="Per_State_Error", index=False)
    rec.to_excel(xw, sheet_name="Intervention_Recommender", index=False)
    imp.rename("Importance").reset_index().rename(columns={"index": "Descriptor"}).to_excel(xw, sheet_name="Meta_Importance", index=False)
    pd.DataFrame([{"Family": f, "Features": ", ".join(v)} for f, v in FAMILY.items()]).to_excel(xw, sheet_name="Family_Mapping", index=False)
    coef.rename("Ridge coefficient (standardised)").reset_index().rename(columns={"index": "Feature"}).to_excel(xw, sheet_name="Ridge_Coefficients", index=False)
    data[["State", "Year", "Region", "total_acc", "killed", "severity_index", "pred_loso", "abs_err"] + FEATS].to_excel(xw, sheet_name="Model_Data", index=False)
print("saved", OUT)
