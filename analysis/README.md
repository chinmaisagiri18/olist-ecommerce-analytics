# Does late delivery lower review scores? A statistical test

**Question.** My descriptive analysis showed that late orders get much worse reviews. Here I test
whether that gap is statistically real, how big it is, and whether it survives once I control for
order size, freight cost, delivery time, region and seasonality.

**Data.** 95,560 delivered orders with a review, purchased Jan 2017 to Aug 2018 (the same window
as the rest of the project; the edge months have too few orders to model). An order is *late* if it
arrived after the estimated delivery date: 6,378 orders (6.7%).
Code: [`delivery_review_stats.py`](delivery_review_stats.py) (pandas, SciPy, statsmodels).

## Summary

Late delivery costs about **1.5 stars** on a 5-point scale even after controls, and it raises the odds
of a 1 or 2 star review about **8 times**. Every test I ran agrees, the effect is large rather than just
statistically significant, and it grows with each extra day of delay. Being early barely helps.

## 1. Welch t-test: late vs on-time

| | n | Mean score | SD |
|---|---:|---:|---:|
| On time or early | 89,182 | 4.29 | 1.15 |
| Late | 6,378 | 2.27 | 1.57 |

- **Difference: -2.02 stars** (95% CI -2.06 to -1.98), Welch t(6,873) = -100.8, p < 0.001.
- **Effect size: Hedges' g = -1.71**, a very large effect (0.8 is the usual "large" threshold).

**Assumption checks.**
- *Equal variances:* rejected (Levene W = 1,346, p < 0.001; late SD is 1.57 vs 1.15). That is why I used
  Welch's t-test, which does not assume equal variances, rather than Student's.
- *Normality:* review scores are 1 to 5 integers and clearly not normal (on-time skew -1.74, late
  skew +0.73). With thousands of orders per group, the sampling distribution of the mean is still
  close to normal, so the t-test holds. As a check that does not rely on this, I also ran a
  **Mann-Whitney U test**: p < 0.001, rank-biserial r = -0.64 (large).
- *Independence:* one review per order. A few customers have several orders, but 97% are one-time
  buyers, so this has little effect.

## 2. One-way ANOVA across delay buckets

![Review score by delivery timing](figures/anova_delay_buckets.png)

| Delivery timing | n | Mean | SD | % 1-2 star |
|---|---:|---:|---:|---:|
| 10+ days early | 61,270 | 4.32 | 1.13 | 8.9% |
| 5-9 days early | 20,027 | 4.26 | 1.16 | 9.6% |
| 0-4 days early | 7,885 | 4.12 | 1.22 | 11.4% |
| 1-3 days late | 1,851 | 3.29 | 1.59 | 32.1% |
| 4-7 days late | 1,748 | 2.10 | 1.51 | 67.7% |
| 8+ days late | 2,779 | 1.70 | 1.23 | 79.3% |

- **Classic ANOVA:** F(5, 95,554) = 4,041, p < 0.001.
- **Effect size: eta squared = 0.175, omega squared = 0.174.** Delivery timing alone explains about
  17% of the variation in review scores, a large effect for one variable.
- *Equal variances* rejected (Levene W = 206, p < 0.001), so I also ran **Welch's ANOVA**:
  F(5, 7,416) = 3,255, p < 0.001. The non-parametric **Kruskal-Wallis** test agrees:
  H(5) = 10,404, p < 0.001, epsilon squared = 0.11.
- **Post-hoc** (Welch t-tests between neighbouring buckets, Holm-corrected; Tukey HSD agrees):
  every step is significant, but the steps are very uneven. Going from "10+ days early" to
  "0-4 days early" costs only 0.20 stars in total. Crossing the deadline (0-4 days early to 1-3 days
  late) costs **0.83 stars**, and moving from 1-3 to 4-7 days late costs another **1.19**.
  The damage is concentrated just after the promised date, not spread evenly over delivery time.

## 3. Regression with controls

The t-test and ANOVA can't rule out confounding. Late orders might be bigger, heavier, cheaper to ship
or concentrated in certain regions or months. I fitted an OLS model:

`review_score ~ late + delivery_days + log(order_value) + freight_share + item_count + region + purchase_month`

with heteroskedasticity-robust (HC3) standard errors. Southeast is the reference region.

| Term | Coefficient | 95% CI | p |
|---|---:|---:|---:|
| **Late (vs on time)** | **-1.52** | -1.57 to -1.46 | < 0.001 |
| Delivery days (per day) | -0.022 | -0.024 to -0.020 | < 0.001 |
| Items in order (per item) | -0.305 | -0.329 to -0.281 | < 0.001 |
| log(order value) | -0.019 | -0.035 to -0.004 | 0.015 |
| Freight share of order value | -0.139 | -0.237 to -0.042 | 0.005 |
| Region: North / Northeast / Central-West / South | +0.15 / +0.09 / +0.06 / +0.09 | | all < 0.01 |
| 19 month dummies | (not shown) | | |

R² = 0.188 (adjusted 0.188), n = 95,560. Late status alone gives R² = 0.154, so the controls add
little explanatory power.

**What it says.**
- Controls shrink the late penalty from 2.02 to **1.52 stars**, so about a quarter of the raw gap is
  explained by other factors (mostly longer total delivery time), but most of it remains. The
  promise being broken matters on its own, on top of how long the customer waited.
- Among late orders only, each extra day late costs another **0.014 stars** (95% CI 0.010 to 0.018),
  with the same controls. This is a dose-response pattern.
- Multi-item orders score worse (-0.31 per extra item), probably because items from different
  sellers arrive separately.
- Once delivery is accounted for, customers outside the Southeast score slightly *higher*. The
  Northeast's lower average rating in my descriptive work is explained by its slower, more often
  late deliveries, not by the customers themselves.

**Assumption checks.**
- *Multicollinearity:* all VIFs are below 2.2 (late 1.61, delivery days 1.74), so late and
  delivery days can be estimated separately.
- *Heteroskedasticity:* Breusch-Pagan LM = 3,672, p < 0.001. This is why I used HC3 robust standard errors.
- *Residual normality and linearity:* residuals are skewed (-1.30) and show the banded pattern
  you get from a 1-to-5 outcome, and a linear model can predict below 1 for extreme delays
  ([diagnostic plots](figures/regression_diagnostics.png)). With n near 96k, the coefficient estimates
  are still reliable, but I checked them with models built for this kind of outcome:
  - **Ordered logit** (treats the score as ordered categories; same controls except month): late orders have an odds ratio of
    **0.18** (95% CI 0.16 to 0.19) for a higher score, so each step up the scale is about 5.7 times less likely.
  - **Logistic regression for a 1-2 star review**, same controls: odds ratio **8.1** (95% CI 7.3 to 8.9).

## Limitations

- This is observational data, so the regression shows a strong association after controls, not
  proof of cause. Unmeasured factors (seller quality, product defects) could explain part of it.
  The sharp jump right at the promised date does support the reading that the broken promise
  itself is what customers react to.
- Delivered orders without a review (0.7%) are excluded. If unhappy customers are less likely to leave a
  review, the true effect could differ slightly.
- With this many orders, almost any difference is statistically significant. That is why I report
  effect sizes and confidence intervals and lean on them, not on p-values.

## What I'd do with this

Every late order costs about 1.5 stars, and most of the damage is in the first week past the
promise. The most valuable fix is to stop orders from crossing the promised date, either through
faster fulfilment where lateness is concentrated or by setting realistic delivery estimates. Getting
orders there even earlier is worth very little.

## Reproduce

```bash
python run_pipeline.py                       # builds data/tableau/orders.csv
pip install -r requirements.txt
python analysis/delivery_review_stats.py     # prints results, writes analysis/figures/
```
