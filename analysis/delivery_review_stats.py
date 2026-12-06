"""Statistical tests: does late delivery lower review scores?

Reads the order-level export produced by src/04_export_tableau.py
(data/tableau/orders.csv) and runs:
  1. Welch t-test, late vs on-time (+ Mann-Whitney U as a non-parametric check)
  2. One-way ANOVA across delay buckets (+ Welch ANOVA, Kruskal-Wallis, post-hoc)
  3. OLS regression with controls, HC3 robust errors (+ ordered logit check)

Usage: python analysis/delivery_review_stats.py [path/to/orders.csv]
"""
import sys
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.miscmodels.ordinal_model import OrderedModel
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.oneway import anova_oneway
from statsmodels.stats.outliers_influence import variance_inflation_factor

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "tableau" / "orders.csv"

BUCKETS = ["10+ days early", "5-9 days early", "0-4 days early",
           "1-3 days late", "4-7 days late", "8+ days late"]

# ---------------------------------------------------------------- data
df = pd.read_csv(SRC)
d = df[(df.is_delivered == 1) & df.review_score.notna() & df.delay_days.notna()
       & df.order_value.gt(0)
       # Same trend window as the main pipeline (src/config.py): the edge months hold only a
       # handful of orders, which makes their month dummies unstable in the regression.
       & df.purchase_month.between("2017-01", "2018-08")].copy()
d["late"] = (d.delay_days > 0).astype(int)
d["log_value"] = np.log(d.order_value)
d["freight_share"] = d.freight_value / d.order_value
d["delay_bucket"] = pd.Categorical(d.delay_bucket, BUCKETS, ordered=True)
d = d[d.delay_bucket.notna()]
print(f"Delivered orders with a review: {len(d):,}  (late: {d.late.mean():.1%})")

res = {}

# ---------------------------------------------------------------- 1. t-test
on, lt = d.loc[d.late == 0, "review_score"], d.loc[d.late == 1, "review_score"]
lev = stats.levene(on, lt, center="median")
t = stats.ttest_ind(lt, on, equal_var=False)
sp = np.sqrt(((len(on) - 1) * on.var() + (len(lt) - 1) * lt.var()) / (len(on) + len(lt) - 2))
d_cohen = (lt.mean() - on.mean()) / sp
g = d_cohen * (1 - 3 / (4 * (len(on) + len(lt)) - 9))
diff = lt.mean() - on.mean()
se = np.sqrt(on.var() / len(on) + lt.var() / len(lt))
ci = t.confidence_interval(0.95)
mw = stats.mannwhitneyu(lt, on, alternative="two-sided")
rbc = 2 * mw.statistic / (len(on) * len(lt)) - 1  # rank-biserial
res["ttest"] = dict(n_on=len(on), n_late=len(lt), mean_on=on.mean(), mean_late=lt.mean(),
                    sd_on=on.std(), sd_late=lt.std(), diff=diff, ci=(ci.low, ci.high),
                    t=t.statistic, df=t.df, p=t.pvalue, levene_W=lev.statistic, levene_p=lev.pvalue,
                    hedges_g=g, mw_U=mw.statistic, mw_p=mw.pvalue, rank_biserial=rbc,
                    skew_on=stats.skew(on), skew_late=stats.skew(lt))

# ---------------------------------------------------------------- 2. ANOVA
groups = [d.loc[d.delay_bucket == b, "review_score"] for b in BUCKETS]
f = stats.f_oneway(*groups)
lev_a = stats.levene(*groups, center="median")
welch = anova_oneway(groups, use_var="unequal")
kw = stats.kruskal(*groups)
grand = d.review_score.mean()
ss_between = sum(len(x) * (x.mean() - grand) ** 2 for x in groups)
ss_total = ((d.review_score - grand) ** 2).sum()
k, N = len(groups), len(d)
ms_within = (ss_total - ss_between) / (N - k)
eta2 = ss_between / ss_total
omega2 = (ss_between - (k - 1) * ms_within) / (ss_total + ms_within)
eps2_kw = kw.statistic / (N - 1)
# Post-hoc: Welch t-tests between adjacent buckets, Holm-corrected; Tukey HSD as reference
pairs = []
for a, b in zip(BUCKETS[:-1], BUCKETS[1:]):
    xa, xb = d.loc[d.delay_bucket == a, "review_score"], d.loc[d.delay_bucket == b, "review_score"]
    tt = stats.ttest_ind(xb, xa, equal_var=False)
    pairs.append((a, b, xb.mean() - xa.mean(), tt.pvalue))
holm = multipletests([p[3] for p in pairs], method="holm")[1]
tukey = pairwise_tukeyhsd(d.review_score, d.delay_bucket.astype(str))
bucket_tbl = d.groupby("delay_bucket", observed=True).review_score.agg(
    n="size", mean="mean", sd="std",
    pct_1_2=lambda s: (s <= 2).mean() * 100)
res["anova"] = dict(F=f.statistic, p=f.pvalue, df1=k - 1, df2=N - k,
                    levene_W=lev_a.statistic, levene_p=lev_a.pvalue,
                    welch_F=welch.statistic, welch_df=welch.df, welch_p=welch.pvalue,
                    kw_H=kw.statistic, kw_p=kw.pvalue, eta2=eta2, omega2=omega2, eps2=eps2_kw,
                    table=bucket_tbl, pairs=[(a, b, dm, ph) for (a, b, dm, _), ph in zip(pairs, holm)])

# ---------------------------------------------------------------- 3. Regression
formula = ("review_score ~ late + delivery_days + log_value + freight_share + item_count"
           " + C(customer_region, Treatment('Southeast')) + C(purchase_month)")
ols = smf.ols(formula, data=d).fit(cov_type="HC3")
base = smf.ols("review_score ~ late", data=d).fit(cov_type="HC3")
bp = het_breuschpagan(ols.resid, ols.model.exog)
Xv = d[["late", "delivery_days", "log_value", "freight_share", "item_count"]].assign(const=1.0)
vif = {c: variance_inflation_factor(Xv.values, i) for i, c in enumerate(Xv.columns) if c != "const"}
# Robustness 1: dose-response, delay days among late orders only
dose = smf.ols("review_score ~ delay_days + log_value + freight_share + item_count"
               " + C(customer_region, Treatment('Southeast')) + C(purchase_month)",
               data=d[d.late == 1]).fit(cov_type="HC3")
# Robustness 2: ordered logit (review score is ordinal)
ord_exog = pd.get_dummies(d[["late", "delivery_days", "log_value", "freight_share", "item_count",
                             "customer_region"]], columns=["customer_region"], drop_first=True,
                          dtype=float)
ologit = OrderedModel(d.review_score.astype(int), ord_exog, distr="logit").fit(
    method="bfgs", disp=False, maxiter=500)
# Robustness 3: logit on a 1-2 star review
d["bad"] = (d.review_score <= 2).astype(int)
logit = smf.logit(formula.replace("review_score", "bad"), data=d).fit(disp=False, cov_type="HC3")

def coef(m, name):
    lo, hi = m.conf_int().loc[name]
    return dict(b=m.params[name], lo=lo, hi=hi, p=m.pvalues[name])

res["reg"] = dict(n=int(ols.nobs), r2=ols.rsquared, adj_r2=ols.rsquared_adj, base_r2=base.rsquared,
                  late=coef(ols, "late"), late_raw=coef(base, "late"),
                  delivery_days=coef(ols, "delivery_days"), log_value=coef(ols, "log_value"),
                  freight_share=coef(ols, "freight_share"), item_count=coef(ols, "item_count"),
                  bp_LM=bp[0], bp_p=bp[1], vif=vif, resid_skew=stats.skew(ols.resid),
                  dose=coef(dose, "delay_days"), dose_n=int(dose.nobs),
                  ologit_late_or=np.exp(ologit.params["late"]),
                  ologit_ci=np.exp(ologit.conf_int().loc["late"]).tolist(),
                  logit_late_or=np.exp(logit.params["late"]),
                  logit_ci=np.exp(logit.conf_int().loc["late"]).tolist(),
                  region={k.split("]")[0].split(".")[-1]: coef(ols, k)
                          for k in ols.params.index if "customer_region" in k})

# ---------------------------------------------------------------- figures
fig, ax = plt.subplots(figsize=(8, 4.2))
m, s = bucket_tbl["mean"], bucket_tbl["sd"] / np.sqrt(bucket_tbl["n"])
colors = ["#4a7ebb"] * 3 + ["#d1495b"] * 3
ax.bar(range(len(m)), m, yerr=1.96 * s, color=colors, capsize=4)
ax.set_xticks(range(len(m)), BUCKETS, rotation=20, ha="right")
ax.set_ylim(1, 5); ax.set_ylabel("Mean review score (95% CI)")
ax.set_title("Review score by delivery timing")
for i, (v, n) in enumerate(zip(m, bucket_tbl["n"])):
    ax.text(i, v + 1.96 * s.iloc[i] + 0.05, f"{v:.2f}\nn={n:,}", ha="center", va="bottom", fontsize=8)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(FIG / "anova_delay_buckets.png", dpi=150); plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(10, 4))
smp = np.random.default_rng(0).choice(len(ols.resid), 5000, replace=False)
axes[0].scatter(ols.fittedvalues.iloc[smp], ols.resid.iloc[smp], s=3, alpha=0.3, color="#4a7ebb")
axes[0].axhline(0, color="k", lw=0.8)
axes[0].set_xlabel("Fitted value"); axes[0].set_ylabel("Residual")
axes[0].set_title("Residuals vs fitted (5k sample)")
stats.probplot(ols.resid.iloc[smp], dist="norm", plot=axes[1])
axes[1].set_title("Q-Q plot of residuals")
for a in axes: a.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(FIG / "regression_diagnostics.png", dpi=150); plt.close(fig)

# ---------------------------------------------------------------- dump
pd.to_pickle(res, OUT / "results.pkl")  # gitignored
print(ols.summary().tables[1])
print(tukey.summary())
import pprint; pprint.pprint({k: v for k, v in res.items()}, width=120)
