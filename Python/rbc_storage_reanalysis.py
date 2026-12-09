"""Re-analysis of RBC storage duration and biochemical recurrence (Python check of the SAS program).

Reproduces every number in the README and writes Figures/rbc_storage_km_forest.png.
Needs: pandas, numpy, statsmodels, lifelines, matplotlib.
Run from anywhere:  python Python/rbc_storage_reanalysis.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from statsmodels.duration.hazard_regression import PHReg
from statsmodels.duration.survfunc import survdiff

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "Data" / "Blood Storage.csv", encoding="utf-8-sig")
d.columns = [c.replace(" ", "").replace("+", "pos") for c in d.columns]
# Censor = 1 means censored, 0 means recurrence (see the data dictionary)
d["event"] = (d.Censor == 0).astype(int)
assert (d.event == d.Recurrence).all(), "event coding does not match Recurrence"
d["log2PSA"] = np.log2(d.PreopPSA)

print(f"n={len(d)}, recurrences={d.event.sum()}, mean age {d.Age.mean():.1f}, "
      f"mean PSA {d.PreopPSA.mean():.2f} ng/mL")


def cox(data, cat, num, label):
    c = data.dropna(subset=["TimeToRecurrence"] + cat + num).copy()
    X = pd.get_dummies(c.RBCAgeGroup.astype(int), prefix="g", drop_first=True).astype(float)
    for v in cat:
        X = X.join(pd.get_dummies(c[v].astype(int), prefix=v, drop_first=True).astype(float))
    for v in num:
        X[v] = c[v]
    r = PHReg(c.TimeToRecurrence, X, status=c.event, ties="breslow").fit()
    ci = np.exp(r.conf_int())
    print(f"\n{label}: n={len(c)}, events={int(c.event.sum())}")
    for i, name in enumerate(X.columns):
        print(f"  {name:10s} HR {np.exp(r.params[i]):.2f} ({ci[i, 0]:.2f}-{ci[i, 1]:.2f}) p={r.pvalues[i]:.3f}")
    return r, len(c), int(c.event.sum())


r1, n1, e1 = cox(d, ["bGS"], ["Age", "log2PSA"], "Primary model")
r2, n2, e2 = cox(d, ["bGS", "TStage"], ["Age", "log2PSA", "Units"], "Sensitivity model (+ T stage, units)")

k = d.dropna(subset=["TimeToRecurrence"])
_, p_lr = survdiff(k.TimeToRecurrence, k.event, k.RBCAgeGroup)
print(f"\nLog-rank across 3 groups: p = {p_lr:.2f}")

# ---- figure (plain matplotlib)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight"})
colors = {1: "#9ecae1", 2: "#4292c6", 3: "#08306b"}
names = {1: "Younger (≤13 d)", 2: "Middle (13–18 d)", 3: "Older (≥18 d)"}
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1.15, 1]})
for g in (1, 2, 3):
    s = k[k.RBCAgeGroup == g]
    sf = KaplanMeierFitter().fit(s.TimeToRecurrence, s.event).survival_function_
    a.step(sf.index, sf.iloc[:, 0], where="post", color=colors[g], lw=1.6,
           label=f"{names[g]}, n={len(s)}, {int(s.event.sum())} events")
a.set_ylim(0.4, 1.02); a.set_xlim(0, 105); a.set_xticks([0, 24, 48, 72, 96])
a.set_xlabel("Months after prostatectomy"); a.set_ylabel("Recurrence-free (proportion)")
a.set_title("Recurrence-free survival is similar\nacross storage-age groups", loc="left", fontsize=9)
a.legend(loc="lower left", fontsize=7, handlelength=1.2)
a.text(0.97, 0.97, f"log-rank p = {p_lr:.2f}", transform=a.transAxes, ha="right", va="top", fontsize=8)
a.text(-0.18, 1.02, "a", transform=a.transAxes, fontweight="bold", fontsize=10)

rows = [("Middle vs younger", r1, 0, True), ("Older vs younger", r1, 1, True),
        ("Middle vs younger", r2, 0, False), ("Older vs younger", r2, 1, False)]
ys = [3.2, 2.2, 1.0, 0.0]
for (lab, r, i, primary), y in zip(rows, ys):
    hr = np.exp(r.params[i]); lo, hi = np.exp(r.conf_int()[i])
    col = "#08306b" if primary else "#7f7f7f"
    b.plot([lo, hi], [y, y], color=col, lw=1.4); b.plot(hr, y, "o", color=col, ms=5)
    b.text(2.9, y, f"{hr:.2f} ({lo:.2f}–{hi:.2f})", va="center", fontsize=7, color=col)
b.axvline(1, color="black", lw=0.8, ls="--")
b.set_xscale("log"); b.set_xlim(0.35, 6.5)
b.set_xticks([0.5, 1, 2]); b.set_xticklabels(["0.5", "1", "2"]); b.minorticks_off()
b.set_yticks(ys); b.set_yticklabels([r[0] for r in rows]); b.set_ylim(-0.5, 3.6)
b.text(1.1, 2.7, f"Primary model\n(n={n1}, {e1} events)", fontsize=7, color="#08306b", va="center")
b.text(1.1, 0.5, f"+ T stage, units\n(n={n2}, {e2} events)", fontsize=7, color="#7f7f7f", va="center")
b.set_xlabel("Hazard ratio for recurrence (95% CI)")
b.set_title("No association with blood storage age\nafter adjustment", loc="left", fontsize=9)
b.text(-0.18, 1.02, "b", transform=b.transAxes, fontweight="bold", fontsize=10)
fig.tight_layout()
out = ROOT / "Figures" / "rbc_storage_km_forest.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out)
print(f"\nSaved {out.relative_to(ROOT)}")
