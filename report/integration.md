---
title: "Predicting Penguin Body Mass"
subtitle: "Linear Regression and Extensions on Palmer Penguins"
course: "Introduction to Machine Learning"
instructors:
  - "Bùi Tiến Lên, Ph.D."
  - "Võ Nhật Tân, M.Sc."
group: 4
members:
  - name: Tiết Trọng Khiêm
    id: "24127058"
  - name: Nguyễn Khang Hy
    id: "24127280"
  - name: Nguyễn Đức Hưng
    id: "24127174"
  - name: Trần Thiên Phúc
    id: "24127506"
date: "November–December 2026"
lang: en
---

> Detailed evidence for the project report. The PDF is built from the HCMUS LaTeX source. [LaTeX source](latex/main.tex) · [English PDF](integration.pdf)

# Abstract {.unnumbered .unlisted}

We use three measurements, species, and sex to estimate individual body mass on Palmer Penguins. After removing two rows with missing targets, we split the 342 observations into 273 training and 69 test cases. We fit ordinary least squares (OLS), Ridge, cubic B-spline regression, additive natural cubic smoothing splines, and Huber regression. We compare them with a paired bootstrap on the same test cases, nested cross-validation with predictor selection, and evaluations that train on earlier years and predict the following year.

On the test set, OLS reaches MAE 256.68 g and RMSE 307.01 g, compared with MAE 620.29 g for the training-median baseline. M2 has the lowest MAE (252.93 g), and Huber has the lowest RMSE (304.67 g). All four 95% confidence intervals for the MAE differences from OLS include zero. Ridge slightly reduces coefficient variation across folds. After removing the same three training cases with the highest Cook's distances, predictions change by an average of 7.57 g for Huber and 13.72 g for OLS. Conformal intervals are about 1.02–1.36 kg wide, depending on the model and target coverage.

The five predictors substantially improve on the constant baseline, while the differences between variants are small on these data. OLS gives an interpretable reference, and the prediction intervals show the uncertainty for an individual. Rankings and coverage describe this retrospective evaluation.

<!-- CONTENTS -->

<!-- PAGE -->

<a id="bai-toan"></a>

# Problem and Motivation

## Prediction Objective

When measurements are available, a prediction in grams can help estimate an individual penguin's body mass. Its usefulness depends on the error and the width of the prediction interval. We build and interpret supervised regression models for a continuous response and use the fitted models in an application that accepts new inputs. [\[1\]](#ref-brief)

Each row represents an individual. The target $Y$ is body mass, stored as `body_mass_g` in grams. The inputs are flipper length, bill length, and bill depth in millimeters, along with species and sex. The sample contains Adelie, Chinstrap, and Gentoo. Recorded sex is female or male, with some values missing. The model estimates $\hat y$ using information available at prediction time. [\[2\]](#ref-palmer)

The dataset varies both within and between species. We can therefore examine how flipper length relates to body mass within a species and how fitted mass shifts between species at fixed measurements. Linear regression describes conditional relationships through coefficients. The variants each modify an aspect of OLS to examine shrinkage, curvature, or sensitivity to large residuals. [\[3\]](#ref-gorman), [\[4\]](#ref-islp)

## Research Questions

1. How much do the three measurements, species, and sex improve prediction over a constant?
2. How does L2 regularization affect coefficient stability and prediction error?
3. Does curvature in the two spline models reduce out-of-sample error?
4. How do Huber and OLS predictions respond when the same influential observations are removed from training?
5. How wide are individual prediction intervals, and how many test cases do they cover?

## Team Contributions

| Member | Contribution to the analysis |
| --- | --- |
| Tiết Trọng Khiêm | M1 Ridge, multicollinearity, coefficient paths, and coefficient stability. [Ridge analysis](ridge-m1-week2.md) |
| Nguyễn Khang Hy | M2 B-splines, model comparisons, and tests for curvature. [M2 analysis](m2_week2/M2_week2_report.md) |
| Nguyễn Đức Hưng | OLS and M3 smoothing splines, inference, prediction intervals, and the web application. [OLS and M3 analysis](section-3-3-evaluation.md) · [Deployment](static-deployment.md) |
| Trần Thiên Phúc | Exploratory analysis and data tests, M4 Huber, sensitivity analysis, and notebook integration. [EDA](eda-week1.md) · [Huber analysis](huber-m4-week2.md) |

Table: Contributions are supported by the team's source code, issues, and pull requests. {#tbl-team}

<!-- PAGE -->

<a id="du-lieu"></a>

# Data and Exploratory Analysis

## Source and Data Quality

Horst, Hill, and Gorman packaged Palmer Penguins from data collected by the Palmer Station Long-Term Ecological Research program. The simplified CSV has 344 rows and eight variables from three collection years, 2007–2009, at Biscoe, Dream, and Torgersen islands. The data are released under CC0. The original paper describes the collection, and our findings come from the experiments on this CSV. [\[2\]](#ref-palmer), [\[3\]](#ref-gorman)

<!-- RESULTS missing -->
| Variable | Type and unit | Raw (344) | Train (273) | Test (69) |
| --- | --- | ---: | ---: | ---: |
| Species (species) | Categorical | 0 | 0 | 0 |
| Island (island) | Categorical | 0 | 0 | 0 |
| Bill length (bill_length_mm) | Numeric, mm | 2 | 0 | 0 |
| Bill depth (bill_depth_mm) | Numeric, mm | 2 | 0 | 0 |
| Flipper length (flipper_length_mm) | Numeric, mm | 2 | 0 | 0 |
| Body mass (body_mass_g) | Numeric, g | 2 | 0 | 0 |
| Sex (sex) | Categorical | 11 | 5 | 4 |
| Year (year) | Integer | 0 | 0 | 0 |

Table: Data dictionary and missing values before imputation. {#tbl-missing}
<!-- END RESULTS -->

CSV row IDs 3 and 271 lack the target and all three measurements. We remove them before splitting. Row IDs are zero-based and exclude the header. A random 80/20 split at seed 42 gives 273 training and 69 test cases, without stratification. Nine labeled cases lack sex, five in training and four in test. All 342 labeled cases have complete measurements.

## Preprocessing Within Each Fit

The numeric branches of OLS, M1, M3, and M4 impute medians and standardize values as $z_j=(x_j-\bar x_j)/s_j$. Here $s_j$ is the population standard deviation of the imputed measurements in the fitting subset. Numeric imputation lets supported prediction APIs handle missing measurements. M2 retains median imputation and uses a B-spline basis learned from the measurement range in the fitting subset. [\[4\]](#ref-islp), [\[5\]](#ref-sklearn)

The categorical branch imputes the mode, one-hot encodes levels, and drops the first level. The reference levels are Adelie and female, and the full training set's sex mode is female. An unseen level produces an all-zero indicator block and receives the same fitted effect as the reference level. Predictions for species outside the dataset therefore require particular care. [\[5\]](#ref-sklearn)

Within each fold, the pipeline learns medians, modes, scaling statistics, category levels, and spline knots from the fitting subset. The held-out data use the fitted transformations. This applies to the folds used for hyperparameter selection as well. The five M2 fold checks confirm that medians and boundary knots come from the fitting subset even when validation measurements exceed its range.

<!-- PAGE -->

## Body Mass Distributions and Correlations

The training median body mass is 4,000 g, the interquartile range is 1,300 g, and the sample standard deviation is 814.24 g. Median mass is 5,050 g for Gentoo and 3,700 g for Adelie and Chinstrap. Pooled comparisons can therefore mix within-species measurement relationships with differences between species.

![Training body mass by species (left) and by species and recorded sex (right). Boxes cover the interquartile range, with the median marked inside.](figures/final/eda-mass.png){#fig-mass width=99%}

<!-- RESULTS pearson -->
| Group | n | Flipper length | Bill length | Bill depth |
| -------------- | -----: | -----------------------: | -----------------------: | -------------------------: |
| Pooled | 273 | 0.87 [0.84 to 0.89] | 0.58 [0.50 to 0.66] | -0.47 [-0.54 to -0.41] |
| Adelie | 116 | 0.42 [0.28 to 0.54] | 0.52 [0.39 to 0.64] | 0.59 [0.48 to 0.69] |
| Chinstrap | 57 | 0.63 [0.48 to 0.76] | 0.50 [0.32 to 0.65] | 0.60 [0.40 to 0.75] |
| Gentoo | 100 | 0.69 [0.59 to 0.78] | 0.66 [0.56 to 0.74] | 0.71 [0.62 to 0.80] |

Table: Pearson correlation with body mass and 95% bootstrap intervals on the training set. {#tbl-pearson}
<!-- END RESULTS -->

The [correlation table](#tbl-pearson) uses percentile confidence intervals from 2,000 paired resamples of measurement and mass. Two-sided tests use 9,999 permutations under the null of no association for that permutation scheme. All 12 observed $p$-values are 0.0002, the smallest attainable value under the two-sided convention used here. The intervals and tests describe individual exploratory comparisons. Spearman correlation shows the same bill-depth reversal, with $\rho=-0.435$ in the pooled data and values from $0.564$ to $0.751$ within species. [\[4\]](#ref-islp), [\[6\]](#ref-scipy)

![Measurements and body mass on the training set, colored by species. LOWESS shows within-species trends. The dashed line in the bill-depth panel shows the pooled linear fit.](figures/final/eda-measurements.png){#fig-measurements width=99%}

Bill depth has $r=-0.475$ when pooled and $r>0$ within all three species. Among 268 complete cases, Gentoo have a shallower mean bill depth (15.02 mm versus 18.29 and 18.40 mm) and a higher mean mass. Between-species differences pull the pooled slope downward while each within-species slope is positive, a Simpson's reversal. Across all 273 training rows with measurements, the auxiliary regressions give a slope of −197.52 g/mm in the pooled model and +253.44 g/mm after adjusting for species. The HC3 test for the bill-depth-by-species interaction gives $p=0.0030$, so a common slope simplifies the observed pattern. The correlations remain negative when stratifying only by sex. Island provides different information from species in this sample. Biscoe includes Gentoo and Adelie, while among complete cases Torgersen includes only Adelie.

<!-- PAGE -->

## Group Differences and Predictor Selection

Welch's ANOVA on the training data tests equal mean mass across the three species while allowing unequal variances. It gives $F(2,155.73)=274.07$ and $p=9.74\times10^{-52}$. Gentoo averaged 1,405 g more than Adelie in the training sample (pairwise 95% Welch CI, 1,277 to 1,534 g). This comparison remained significant after Holm correction across the three species comparisons. The Chinstrap minus Adelie difference is 18.67 g with a 95% CI from −111.64 to 148.98 g and Holm-adjusted $p=0.777$. The raw comparisons reflect all differences between groups, including measurements and sex composition. [\[7\]](#ref-statsmodels)

<!-- RESULTS eda-groups -->
| Species | n | Mean ± SD (g) | Male/female n | Difference (g) | 95% CI (g) |
| --- | ---: | ---: | ---: | ---: | --- |
| Adelie | 116 | 3,689.2 ± 448.3 | 54/59 | 690.8 | [581.6 to 800.1] |
| Chinstrap | 57 | 3,707.9 ± 385.3 | 26/31 | 416.9 | [239.5 to 594.2] |
| Gentoo | 100 | 5,094.5 ± 500.9 | 52/46 | 811.6 | [692.1 to 931.0] |

Table: Training body mass and mean differences between males and females. {#tbl-eda-groups}
<!-- END RESULTS -->

The male minus female difference is positive in all three within-species Welch comparisons (maximum Holm-adjusted $p=2.00\times10^{-5}$). The [group mass table](#tbl-eda-groups) gives separate confidence intervals for each difference. An HC3 Wald test on the 268 cases with recorded sex gives $F(2,262)=6.62$ and $p=0.0016$ for the species-by-sex interaction. These are unadjusted group differences. The main models use a common sex shift to compare methods on the same additive design. An independent dataset would allow us to assess the interaction further.

The $1.5\times$ IQR rule flags no training cases in the pooled sample. Within Chinstrap, row 313 weighs 4,800 g, above that group's 4,700 g upper fence. Flagging depends on the group used to compute the fence and identifies observations for inspection. The main fits retain all labeled observations.

<!-- RESULTS ablation -->
| Predictor set | Mean MAE ± SD (g) | Mean ΔMAE (g) |
| --- | ---: | ---: |
| All five predictors | 225.59 ± 17.19 | 0.00 |
| Measurements only | 321.81 ± 11.30 | 96.22 |
| Drop flipper length | 233.90 ± 20.70 | 8.32 |
| Drop bill length | 228.17 ± 16.11 | 2.58 |
| Drop bill depth | 233.39 ± 12.76 | 7.81 |
| Drop species | 284.03 ± 8.51 | 58.44 |
| Drop sex | 251.93 ± 15.97 | 26.34 |
| Add island | 227.47 ± 16.45 | 1.88 |
| Add year | 227.44 ± 11.82 | 1.86 |
| Add island and year | 229.64 ± 11.18 | 4.05 |

Table: OLS ablation on the same five development folds. {#tbl-ablation}
<!-- END RESULTS -->

Removing species or sex increases cross-validation MAE by 58.44 or 26.34 g. Removing any measurement increases MAE, with bill length having the smallest effect. Adding island or year also raises MAE in this comparison. Because island reflects the sampled species composition and year has only three levels, we retain the five predictors for the development benchmark. The nested and conformal protocols select among seven subsets of those five predictors using the fitting data available to them. Island and year enter only the initial ablation. All candidate inputs can be supplied through the same prediction form.

<!-- PAGE -->

<a id="thiet-ke"></a>

# Model Design

Let $x_i$ be the three raw measurements, $z_i$ their standardized values, and $d_i$ the three indicators for Chinstrap, Gentoo, and male. Every model uses the same indicators and intercept $\beta_0$. Species and sex contribute additive shifts. The models differ in the terms for the measurements and how their parameters are fitted. The design choices below address prediction and interpretation with the five selected predictors. [\[4\]](#ref-islp)

## OLS

Ordinary least squares uses an affine predictor and estimates coefficients by minimizing the residual sum of squares (RSS).

$$
\hat y_i=\beta_0+z_i^\top\beta+d_i^\top\gamma,\qquad
\mathrm{RSS}=\sum_{i=1}^{n}(y_i-\hat y_i)^2.
$$

The intercept predicts mass for a female Adelie at the three means used for standardization. Each measurement coefficient is the change in prediction per training standard deviation with other inputs fixed. An indicator coefficient is the corresponding change from its reference level. The constant measurement slopes also provide a reference for assessing curvature.

Full column rank gives unique OLS coefficients. If errors have conditional mean zero, OLS is unbiased under the specified linear mean model. Equal error variances and zero error covariances give the classical variance formula. With independent normal errors, classical $t$ and $F$ tests and intervals have their finite-sample reference distributions under the model. Because the data are observational and the mean function may be misspecified, we interpret the coefficients as conditional descriptions. [\[4\]](#ref-islp)

## M1 · Ridge Regression

Ridge retains the OLS predictor and minimizes $\mathrm{RSS}+\alpha(\|\beta\|_2^2+\|\gamma\|_2^2)$. The intercept is unpenalized. We standardize measurements before penalization and retain 0/1 indicators. In the eigenbasis of the centered design's cross-product matrix, Ridge changes the denominator from $s_k^2$ to $s_k^2+\alpha$. This reduces noise amplification in directions where predictors are nearly dependent, at the cost of bias. The L2 norm decreases with larger $\alpha$, while individual coefficients in the original basis can move in either direction. [\[8\]](#ref-ridge), [\[5\]](#ref-sklearn)

We try $\alpha\in\{0.01,0.1,1,10,100\}$ and select $\alpha=0.1$ by mean five-fold MAE (225.579 g). At $0.01$, MAE is 225.585 g. The difference is small relative to variation across folds.

## M2 · Cubic B-Spline Regression

M2 replaces $z_i^\top\beta$ with $\sum_j\sum_k b_{jk}B_{jk}(x_{ij})$. Knots are equally spaced from the minimum to maximum of each measurement in the fitting subset. Cubic splines allow smooth bends between knots. With $K$ knots, the full cubic basis has $K+2$ functions per measurement. They sum to one, so we omit the last basis function (`include_bias=False`) to avoid redundancy with the intercept. Cross-validation selects $K=3$ from $\{3,4,5,6\}$. There are 12 spline columns and three indicators, giving rank 16 with the intercept. We estimate the coefficients by least squares. The slope per millimeter is a weighted sum of basis derivatives, so a single $b_{jk}$ cannot be read as a slope. Beyond the fitting range, the spline contribution stays at the boundary value. [\[4\]](#ref-islp), [\[5\]](#ref-sklearn)

<!-- PAGE -->

## M3 · Additive Natural Cubic Smoothing Splines

M3 uses $\hat y_i=\beta_0+d_i^\top\gamma+\sum_{j=1}^3 f_j(z_{ij})$. Each $f_j$ is smoothed on the standardized scale of one measurement, with a shared $\lambda$. The objective balances fit against curvature.

$$
\sum_{i=1}^{n}\left[y_i-\beta_0-d_i^\top\gamma-\sum_{j=1}^3 f_j(z_{ij})\right]^2
+\lambda\sum_{j=1}^3\int \{f_j''(t)\}^2\,\mathrm dt .
$$

The integral penalizes changes in slope. As $\lambda$ increases, the components approach affine functions. Natural cubic splines have zero second derivatives at both ends of the fitting range. The implementation extrapolates along the tangent at the nearest endpoint. The data provide direct support within the observed measurement range. [\[4\]](#ref-islp), [\[9\]](#ref-additive), [\[6\]](#ref-scipy)

### Backfitting

We initialize the three functions to zero and the linear part to the mean of $y$. In each sweep, we update component $j$ using the partial residual

$$
r_i^{(j)}=y_i-\beta_0-d_i^\top\gamma-\sum_{k\ne j}f_k(z_{ik}),
$$

with the most recent updates to the other components. If $z_{ij}=u$ occurs $m_u$ times, we fit the spline to mean residual $\bar r_u$ with weight $m_u$. The resulting term $m_u(\bar r_u-f_j(u))^2$ preserves the part of RSS that depends on the spline because the sum of squares around $\bar r_u$ is constant in $f_j$. Each measurement requires at least five distinct values. [\[9\]](#ref-additive), [\[6\]](#ref-scipy)

After each update, we subtract the mean spline value over all fitting rows, counting repetitions, to impose $\sum_i f_j(z_{ij})=0$. After updating the three splines, we fit the intercept and indicators by least squares on $y_i-\sum_j f_j(z_{ij})$. Centering assigns the baseline level to the intercept and indicators. With the design and $\lambda$ fixed, each residual update is linear in $y$, and the converged fit is a linear smoother in the response. It can still be curved as a function of the predictors. Selecting $\lambda$ and stopping the iterations depend on $y$, making the full fitting procedure data-dependent. [\[9\]](#ref-additive)

### Convergence and Smoothing Selection

The iteration stops when the maximum absolute change in the centered spline values and linear component on the fitting rows is at most 0.01 g. Each fit allows up to 300 iterations. The $\lambda$ grid is 0.1, 1, 10, 100, 300, 1,000, and 3,000. Candidates must converge on all five folds to be ranked by MAE. If the best candidate fails to converge on refit, selection continues with the next eligible candidate.

The replay includes 245 candidate fits across the benchmark, five outer folds, and proper training subset. All converge, with at most 190 iterations. The benchmark selects $\lambda=100$ at CV MAE 225.24 g and stops after 88 iterations ($\Delta=0.00954$ g). The proper training fit selects $\lambda=10$ and stops after 103 iterations ($\Delta=0.00976$ g). With these $\lambda$ values fixed, tightening the stopping tolerance to $10^{-8}$ g changes test predictions by less than 0.04 g at most and lowers the objective by less than $5\times10^{-9}$ in relative terms. This checks the effect of the stopping tolerance on the two fitted configurations. [\[10\]](#ref-repo)

<!-- PAGE -->

## M4 · Huber Regression

M4 retains the affine OLS predictor. Let $r_i=y_i-\hat y_i$ and $u_i=r_i/\sigma$, where the scale $\sigma>0$ is estimated with the coefficients. The Huber loss on scaled residuals is

$$
\rho_\epsilon(u)=
\begin{cases}
u^2, & |u|\leq\epsilon,\\
2\epsilon |u|-\epsilon^2, & |u|>\epsilon.
\end{cases}
$$

The library minimizes $n\sigma+\sigma\sum_i\rho_\epsilon(r_i/\sigma)+\alpha(\|\beta\|_2^2+\|\gamma\|_2^2)$. In the quadratic region, sensitivity increases with the residual magnitude. In the linear region, the derivative with respect to $r_i$ has magnitude $2\epsilon$ for a given $\sigma$. Large residuals therefore affect optimization less strongly than under RSS. Observations at high-leverage positions in the design can still affect the fit. [\[5\]](#ref-sklearn), [\[11\]](#ref-huber)

The grid has eight $\epsilon$ values (1.1, 1.2, 1.35, 1.5, 1.75, 2, 2.5, and 3) and six $\alpha$ values (0, $10^{-5}$, $10^{-4}$, $10^{-3}$, $10^{-2}$, and $10^{-1}$). Of the 48 combinations, $\epsilon=1.2$ and $\alpha=0.001$ give the lowest cross-validation MAE (225.15 g). The optimizer allows 1,000 steps with tolerance $10^{-6}$. The benchmark fit stops after 23 steps at $\hat\sigma=123.70$ g, giving a loss cutoff of about 148.44 g.

A large residual indicates a large prediction error for that observation. An observation can be unusual on a single predictor, a combination of predictors, or body mass within a group. Influence measures how much a fit changes when a row is removed, and Cook's distance provides an approximation for OLS. Whether M4 scores a residual in the linear region depends on the fitted scale and cutoff.

## Roles of the Five Models

| Model | Predictor and objective | Tuning and interpretation | Main limitation |
| --- | --- | --- | --- |
| OLS | Affine, RSS | Measurement slopes and categorical shifts | Sensitive to multicollinearity and misspecification |
| M1 | Affine, RSS plus L2 penalty | $\alpha$ controls coefficient shrinkage | Penalization biases the coefficients |
| M2 | Additive B-splines, RSS | $K$ controls the basis size. Interpret the prediction curves. | Curvature is sensitive in sparse regions |
| M3 | Additive natural splines, RSS plus curvature penalty | $\lambda$ controls smoothness. Inspect the component functions. | Requires convergence checks and tangent extrapolation |
| M4 | Affine, Huber loss plus L2 penalty | $\epsilon$ and $\alpha$ control residual influence and shrinkage | High-leverage cases can still be influential |

Table: The models use common inputs and different objectives to address distinct questions. {#tbl-design}

<!-- PAGE -->

<a id="phuong-phap"></a>

# Experimental Methods

## Role of Each Data Split

**Benchmark.** The two constant baselines use the mean or median of the 273 training targets. OLS and M1–M4 use the same five predictors and the same 69 test IDs in the same order. We select the M1–M4 hyperparameters by mean MAE across five development folds, then refit on 273 rows. All K-fold splits are shuffled at seed 42. The test set evaluates the fitted predictors.

**Fixed-configuration cross-validation.** We retain the configuration selected on the full training set, then refit preprocessing and the model in each fold and evaluate its held-out rows. With the same five folds and MAE, this is also the development score of the selected configuration. The estimate can be optimistic because those folds contributed to selection. The fitting subsets overlap, so the sample standard deviation $s$ across five folds describes the observed variation. [\[4\]](#ref-islp)

**Nested cross-validation.** Within each outer training fold, OLS evaluates seven predictor sets on five inner folds. The options are all five predictors, dropping one at a time, and retaining only the three measurements. All five models use the subset with lowest MAE, with ties broken by grid order. M1–M4 then select hyperparameters for that subset and refit on the outer training rows. The outer holdout is used for evaluation. [\[12\]](#ref-nested)

**Split conformal prediction.** We use seed 42 to divide the 273 training cases into 218 proper training and 55 calibration cases. Predictor and hyperparameter selection and fitting use only the 218 cases. Absolute residuals on the 55 calibration cases set the radius around that predictor's output. Both modes evaluate on the same 69 IDs, using predictions and errors from their respective fitted models. [\[13\]](#ref-conformal)

**Temporal evaluation.** The first run trains on 2007 and tests on 2008. The second trains on 2007–2008 and tests on 2009. Predictor selection, tuning, and calibration are repeated using the earlier years available to each run. This simulates prediction for the next collection within the same study. [\[14\]](#ref-blocked)

## Metrics and Comparison Rules

For $m$ evaluation cases, let $e_i=y_i-\hat y_i$ and $\bar y$ be the mean target on that set.

$$
\mathrm{MAE}=\frac1m\sum_i |e_i|,
\qquad \mathrm{MSE}=\frac1m\sum_i e_i^2,
\qquad \mathrm{RMSE}=\sqrt{\mathrm{MSE}},
\qquad R^2=1-\frac{\sum_i e_i^2}{\sum_i (y_i-\bar y)^2}.
$$

MAE measures average absolute error in grams. RMSE is also in grams and gives more weight to large errors through squaring. MSE is in g². $R^2$ compares squared error with that of predicting the mean of the evaluation set. On test, a constant prediction equal to the training mean can give negative $R^2$ because the two means differ. We compute each cross-validation metric within each fold and report the unweighted mean across folds, including for RMSE and $R^2$.

## Reproducibility

The shared training code provides the same configuration selection for the notebook, nested comparison, application, and predictor export. The notebook reads the CSV from a clean kernel and reproduces test metrics, coefficients, and coverage. The evidence file records IDs by split, per-row predictions, fold parameters, M3 iteration counts, and intervals. Codex assisted with cross-checking results, editing, translation, and typesetting. The replay used Python 3.12 and the pinned dependencies, including scikit-learn 1.8.0, SciPy 1.16.3, and statsmodels 0.14.6. [\[10\]](#ref-repo)

<!-- PAGE -->

<a id="ket-qua"></a>

# Results and Interpretation

<a id="hieu-nang"></a>

## Predictive Performance and Uncertainty

<!-- RESULTS benchmark -->
| Model | MAE (g) | MSE (g²) | RMSE (g) | R² |
| --- | ---: | ---: | ---: | ---: |
| Training mean | 623.99 | 565,017.30 | 751.68 | -0.0016 |
| Training median | 620.29 | 595,615.94 | 771.76 | -0.0559 |
| OLS | 256.68 | 94,252.10 | 307.01 | 0.8329 |
| M1 | 256.35 | 93,790.88 | 306.25 | 0.8337 |
| M2 | 252.93 | 95,009.74 | 308.24 | 0.8316 |
| M3 | 256.19 | 94,240.19 | 306.99 | 0.8329 |
| M4 | 255.74 | 92,825.88 | 304.67 | 0.8354 |

Table: Performance on 69 test observations after fitting on 273 training cases. {#tbl-benchmark}
<!-- END RESULTS -->

OLS reduces MAE by 363.61 g, or 58.6%, from the median baseline on this split. M2 has the smallest MAE and the highest RMSE of the five models. Seven M2 absolute errors exceed 500 g, compared with six for OLS. The largest errors are 678.88 g for M2 and 660.53 g for OLS. A model can lower the sum of absolute errors while increasing the sum of squared errors.

<!-- RESULTS cv -->
| Protocol | Model | MAE (g) | MSE (g²) | RMSE (g) | R² |
| --- | --- | ---: | ---: | ---: | ---: |
| Both | OLS | 225.59 ± 17.19 | 84,043 ± 11,683 | 289.29 ± 21.08 | 0.8662 ± 0.0228 |
| Fixed | M1 | 225.58 ± 17.15 | 84,035 ± 11,695 | 289.27 ± 21.12 | 0.8662 ± 0.0232 |
| Fixed | M2 | 234.40 ± 24.89 | 88,278 ± 17,200 | 295.87 ± 30.33 | 0.8587 ± 0.0372 |
| Fixed | M3 | 225.24 ± 17.84 | 83,662 ± 11,914 | 288.60 ± 21.61 | 0.8668 ± 0.0235 |
| Fixed | M4 | 225.15 ± 18.34 | 83,378 ± 12,011 | 288.09 ± 21.84 | 0.8675 ± 0.0217 |
| Nested | M1 | 226.15 ± 15.90 | 84,008 ± 11,611 | 289.23 ± 20.96 | 0.8663 ± 0.0228 |
| Nested | M2 | 238.95 ± 28.29 | 90,875 ± 18,597 | 300.04 ± 32.61 | 0.8541 ± 0.0409 |
| Nested | M3 | 228.08 ± 19.47 | 85,032 ± 12,959 | 290.86 ± 23.30 | 0.8645 ± 0.0264 |
| Nested | M4 | 225.70 ± 17.01 | 83,723 ± 11,462 | 288.76 ± 20.70 | 0.8668 ± 0.0215 |

Table: Mean ± sample standard deviation across five outer folds on the training set. {#tbl-cv}
<!-- END RESULTS -->

All five nested runs select the full set of predictors. M2 reaches MAE $238.95\pm28.29$ g, above $225.59\pm17.19$ g for OLS. M3 rises from 225.24 to 228.08 g when $\lambda$ is selected separately in each run. The selected values are 10, 10, 100, 300, and 10. M1 and M4 stay close to OLS in nested MAE. Model rankings change between cross-validation and the test set.

<!-- RESULTS bootstrap -->
| Model | ΔMAE (g) | 95% percentile CI (g) |
| --- | ---: | --- |
| M1 | -0.33 | [-1.04 to 0.42] |
| M2 | -3.75 | [-16.51 to 8.41] |
| M3 | -0.50 | [-2.61 to 1.61] |
| M4 | -0.94 | [-6.11 to 4.49] |

Table: Paired MAE differences from OLS on the same test set. {#tbl-bootstrap}
<!-- END RESULTS -->

We define $\Delta\mathrm{MAE}=\mathrm{MAE}(\mathrm{M}j)-\mathrm{MAE}(\mathrm{OLS})$. Each bootstrap resample draws 69 IDs with replacement and includes both predictions for each ID, preserving the pairing. The 95% intervals use the 2.5th and 97.5th percentiles of 2,000 resamples at seed 42. All four intervals include zero, so evidence for the direction of a change in MAE is weak. An equivalence analysis would need a prespecified practical margin and a suitable design. The bootstrap holds the predictors fixed and reuses one test set, so it measures variation on this set rather than variation from retraining or changing data sources. [\[4\]](#ref-islp), [\[6\]](#ref-scipy)

<!-- PAGE -->

<a id="he-so"></a>

## OLS Coefficients and Inference

The OLS prediction pipeline and statsmodels inference use the same training design matrix, including the intercept. Their fitted predictions differ by at most $8.19\times10^{-12}$ g. With 273 observations and seven coefficients, training $R^2$ is 0.8800, adjusted $R^2$ is 0.8773, and residual standard error is $\hat\sigma=\sqrt{\mathrm{RSS}/266}=285.23$ g. Both tables use the same coefficient estimates and different covariance estimators. [\[7\]](#ref-statsmodels)

<!-- RESULTS classical -->
| Term | Estimate (g) | SE (g) | t | p | 95% CI (g) |
| -------------- | -------------: | ----------: | ----------: | -----------------: | -------------------------------: |
| Intercept | 3,643.31 | 74.10 | 49.170 | $1.58\times 10^{-135}$ | [3,497.42 to 3,789.20] |
| Flipper length | 183.85 | 44.94 | 4.091 | $5.71\times 10^{-5}$ | [95.36 to 272.34] |
| Bill length | 89.52 | 42.02 | 2.130 | 0.0341 | [6.79 to 172.26] |
| Bill depth | 147.70 | 41.13 | 3.591 | 0.0004 | [66.72 to 228.68] |
| Chinstrap | -227.57 | 88.63 | -2.568 | 0.0108 | [-402.08 to -53.07] |
| Gentoo | 1,128.31 | 142.14 | 7.938 | $5.77\times 10^{-14}$ | [848.45 to 1,408.16] |
| Male | 411.12 | 50.74 | 8.102 | $1.97\times 10^{-14}$ | [311.21 to 511.03] |

Table: OLS with classical standard errors on the training set. {#tbl-classical}
<!-- END RESULTS -->

<!-- RESULTS hc3 -->
| Term | Estimate (g) | SE (g) | t | p | 95% CI (g) |
| -------------- | -------------: | ----------: | ----------: | -----------------: | -------------------------------: |
| Intercept | 3,643.31 | 70.93 | 51.362 | $4.37\times 10^{-140}$ | [3,503.64 to 3,782.97] |
| Flipper length | 183.85 | 41.73 | 4.406 | $1.53\times 10^{-5}$ | [101.68 to 266.01] |
| Bill length | 89.52 | 39.05 | 2.292 | 0.0227 | [12.63 to 166.41] |
| Bill depth | 147.70 | 41.09 | 3.594 | 0.0004 | [66.80 to 228.61] |
| Chinstrap | -227.57 | 87.65 | -2.596 | 0.0099 | [-400.15 to -54.99] |
| Gentoo | 1,128.31 | 136.03 | 8.295 | $5.49\times 10^{-15}$ | [860.48 to 1,396.13] |
| Male | 411.12 | 51.30 | 8.014 | $3.51\times 10^{-14}$ | [310.11 to 512.13] |

Table: OLS with HC3 standard errors on the training set. {#tbl-hc3}
<!-- END RESULTS -->

Holding species, sex, and the other two measurements fixed, a one-SD increase in flipper length is associated with an increase of 183.85 g. Dividing by the standardization SD gives 12.97 g/mm. The bill-length and bill-depth slopes are 16.20 and 75.62 g/mm. In the adjusted model, the Gentoo prediction is 1,128.31 g above Adelie and the male prediction is 411.12 g above female. Matching all measurements across species may have limited support, so the adjusted differences should be read in light of the observed ranges. The coefficients describe conditional associations in observational data.

**Whole-model test.** The null sets all six slope and indicator coefficients to zero. The alternative allows at least one to differ from zero. The classical test gives $F(6,266)=325.11$ and $p=2.39\times10^{-119}$. The HC3 Wald test gives $F(6,266)=369.35$ and $p=7.20\times10^{-126}$. Under the stated assumptions, both support the full design over an intercept-only model on the training set.

**Joint test for species.** The null sets the Chinstrap and Gentoo coefficients to zero conditional on measurements and sex. The alternative allows at least one species coefficient to differ from zero. The partial test gives $F(2,266)=65.55$ ($p=7.16\times10^{-24}$), and the HC3 Wald test gives $F(2,266)=80.19$ ($p=5.56\times10^{-28}$). Both support the joint contribution of species. The coefficient tables use separate $t$-tests. Their confidence intervals are conditional on the specified model and omit adjustment for predictor selection. [\[4\]](#ref-islp), [\[15\]](#ref-hc3), [\[7\]](#ref-statsmodels)

<!-- PAGE -->

<a id="chan-doan"></a>

## Assumptions and Influence

![OLS diagnostics on 273 training cases. Left, residuals against fitted values and LOWESS. Right, an internally studentized residual Q–Q plot with the normal reference line.](figures/final/ols-diagnostics.png){#fig-ols-diagnostics width=99%}

The LOWESS curve crosses above and below zero along the range of fitted values. The Q–Q plot follows the reference most closely in the middle and diverges at the ends. These plots show where to inspect the fit alongside the tests on the same data.

<!-- RESULTS diagnostics -->
| Test | Degrees of freedom | Statistic | p |
| --- | --- | ---: | ---: |
| RESET F (HC3) | 2, 264 | 3.408 | 0.0346 |
| Jarque–Bera χ² | 2 | 1.600 | 0.4494 |
| Koenker LM χ² | 6 | 7.631 | 0.2664 |

Table: Diagnostics for OLS residuals on the training set. {#tbl-diagnostics}
<!-- END RESULTS -->

**RESET.** We add the squared and cubed fitted values and use an HC3 $F$ test of the joint null that both coefficients equal zero. The result $p=0.0346$ suggests possible missing mean structure such as curvature or interactions. It applies to the added terms tested here.

**Jarque–Bera.** The null concerns agreement with normal skewness and kurtosis, using a $\chi^2_2$ approximation. At $p=0.4494$, the test provides little evidence against normality through these two moments. The Q–Q tails remain relevant to classical prediction intervals.

**Koenker.** We use the robust Breusch–Pagan implementation (`robust=True`), which gives Koenker's LM test. The null is constant error variance with respect to the auxiliary regressors. At $p=0.2664$, this test gives little evidence against that null. HC3 adjusts coefficient variance for heteroskedasticity, increasing the adjustment at high-leverage points. Mean specification, dependence, model selection, and classical prediction intervals require their own assumptions. [\[15\]](#ref-hc3), [\[7\]](#ref-statsmodels)

**Multicollinearity and influence.** We compute $\mathrm{VIF}_j=1/(1-R_j^2)$ using the regression of column $j$ on the other columns. The VIFs for flipper length, bill length, and bill depth are 6.78, 5.93, and 5.68. The Gentoo indicator has VIF 15.74, corresponding to $R_j^2\approx0.936$ in its auxiliary regression. Its overlap with measurement predictors increases individual coefficient uncertainty even when the model predicts well. Six cases exceed leverage $2(7)/273$, 16 exceed Cook's distance $4/273$, and one has an absolute externally studentized residual above 3. Leverage measures position in the design. Cook's distance combines leverage and residual size to assess sensitivity of the fit. These thresholds identify measurements worth inspecting. [\[4\]](#ref-islp), [\[7\]](#ref-statsmodels)

<!-- PAGE -->

<a id="on-dinh"></a>

## Ridge and Huber Stability

### M1 Variation Across Folds

![Ridge coefficient paths on the standardized training design. The dashed line marks the selected alpha. Measurement terms appear on the left and indicators on the right.](figures/final/ridge-path.png){#fig-ridge width=98%}

At the selected configuration, the Gentoo coefficient falls from 1,128.31 to 1,103.18 g and the flipper-length coefficient rises from 183.85 to 189.02 g on the same scale. Shrinkage acts on the full coefficient vector and can redistribute weight among correlated predictors.

<!-- RESULTS ridge-stability -->
| Model | Flipper length | Bill length | Bill depth | Chinstrap | Gentoo | Male |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| OLS | 14.97 | 28.94 | 18.71 | 60.08 | 72.85 | 15.67 |
| M1 | 14.62 | 28.46 | 18.28 | 58.53 | 69.96 | 15.03 |

Table: Coefficient standard deviations across five folds (g), on a common training scale. {#tbl-ridge-stability}
<!-- END RESULTS -->

Before computing variation across the same five folds, we express the measurement coefficients per full-training-set SD. All six SDs fall, including a 2.89 g reduction for Gentoo. The smaller variation accompanies test $\Delta$MAE of −0.33 g with 95% CI from −1.04 to 0.42 g. The fitting subsets overlap, so these differences describe stability across the observed folds. Confirmation on another population would require new data. [\[8\]](#ref-ridge), [\[10\]](#ref-repo)

### M4 Sensitivity to Influential Rows

The three largest Cook's distances belong to IDs 324, 9, and 292. ID 169 has the largest absolute externally studentized residual. We drop the same IDs for both models, refit preprocessing and coefficients at fixed configurations, and compare predictions on the remaining 270 or 272 training cases. The table also gives the largest non-intercept coefficient change on a common full-training SD scale.

<!-- RESULTS sensitivity -->
| Scenario | Removed IDs | Model | Mean \|Δŷ\| (g) | Max \|Δŷ\| (g) | Max \|Δβ\| (g) |
| ---------------------------- | ------------- | ---------- | --------------: | --------------: | --------------: |
| Largest absolute studentized residual | 169 | OLS | 5.60 | 16.72 | 9.27 |
| Largest absolute studentized residual | 169 | M4 | 2.02 | 5.93 | 3.80 |
| Three largest Cook's distances | 324, 9, 292 | OLS | 13.72 | 45.23 | 47.79 |
| Three largest Cook's distances | 324, 9, 292 | M4 | 7.57 | 25.06 | 25.44 |

Table: Sensitivity when refitting the same configuration after removing training IDs. {#tbl-sensitivity}
<!-- END RESULTS -->

Huber changes less than OLS in both scenarios. Dropping the three highest-Cook observations changes predictions by 13.72 g for OLS and 7.57 g for Huber on average. The linear part of Huber loss contains 149 of 273 residuals. This count records crossings of its fitted cutoff, while IQR and Cook's distance summarize other diagnostic properties. Both refits describe sensitivity on the observed training data using influential rows identified by OLS. The test results give little evidence that M4 improves MAE. [\[10\]](#ref-repo)

<!-- PAGE -->

<a id="do-cong"></a>

## Evidence of Curvature in M2 and M3

![Conditional effects when changing one measurement. Zero is each model's prediction for the same female Adelie with measurements 190, 38.5, and 17.9 mm. Shading marks training P5–P95 and rug marks show observed measurements.](figures/final/conditional-effects.png){#fig-splines width=99%}

Each curve in the [spline comparison](#fig-splines) changes one measurement and holds the remaining inputs at the same reference individual. The vertical axis gives the change from that model's reference prediction, allowing comparison across intercepts. Rug marks use the full training set. A well-populated value on one axis can still be rare for the selected species and fixed measurements.

<!-- RESULTS curvature -->
| Measurement | M2 (g) | M3 (g) |
| --- | ---: | ---: |
| Flipper length | 94.65 | 9.53 |
| Bill length | 82.03 | 5.11 |
| Bill depth | 65.61 | 12.70 |

Table: Largest departure from a fitted line in the P5–P95 training range. {#tbl-curvature}
<!-- END RESULTS -->

Between P5 and P95, M2 curves more than M3 for all three measurements. For example, M2's average bill-length slope changes from +29.1 g/mm in the low segment to −6.1 g/mm in the high segment. M3 changes from +16.9 to +14.5 g/mm. For bill depth, the M2 slope falls sharply but remains positive, while M3 stays close to OLS. These curves describe the fitted functions. The endpoints have fewer observations, and different knot choices could change the shape. Beyond the fitting range, M2 keeps the boundary contribution fixed and M3 follows the boundary tangent. [\[4\]](#ref-islp), [\[10\]](#ref-repo)

On the training data and within the fitting range, matrix checks confirm that the OLS column space is contained in the M2 design. M2 adds nine degrees of freedom, three nonlinear components per measurement. The nested test sets all nine additional terms to zero under the null. It gives $F(9,257)=1.502$ ($p=0.147$), or $F(9,257)=1.596$ ($p=0.117$) with the HC3 Wald test. AIC and BIC are 3,093.60 and 3,118.87 for OLS and 3,097.61 and 3,155.36 for M2 under the same implementation convention. Both criteria favor the simpler design on training. [\[4\]](#ref-islp), [\[7\]](#ref-statsmodels), [\[10\]](#ref-repo)

A residual bootstrap under the linear null (1,000 resamples) gives exploratory $p$-values of 0.145, 0.104, and 0.350 for flipper length, bill length, and bill depth. The procedure assumes residuals can be reused on the fixed design. The diagnostics and information criteria use the M2 configuration selected on the same training set. Evidence for M2's nonlinear terms is weak, and small departures from linearity remain plausible. RESET tests a different set of departures. Nested cross-validation and test errors address predictive value more directly. [\[10\]](#ref-repo)

<!-- PAGE -->

<a id="sai-so"></a>

## Residuals and Group Errors

![Results for 69 test cases. The panels show OLS observed versus predicted mass by species, OLS/M2/M4 residual distributions in common bins, and OLS residuals versus predictions.](figures/final/test-residuals.png){#fig-test width=99%}

Residuals are observed minus predicted mass. All five models overpredict the three lightest individuals (IDs 64, 58, and 47) and underpredict the three heaviest (269, 267, and 273). IDs 178, 109, and 119 have the three largest absolute errors for every model. On ID 178, the residual is −660.53 g for OLS and −678.88 g for M2. The models share the same predictors and additive structure. Unusual combinations or noise can contribute to large errors on individual rows.

<!-- RESULTS group-errors -->
| Group | n | OLS | M1 | M2 | M3 | M4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Adelie | 35 | 262.73 | 262.50 | 263.02 | 264.21 | 261.72 |
| Chinstrap | 11 | 286.24 | 285.68 | 253.10 | 282.42 | 277.96 |
| Gentoo | 23 | 233.35 | 232.96 | 237.51 | 231.43 | 236.03 |
| Female | 29 | 224.74 | 224.70 | 214.07 | 224.68 | 220.52 |
| Male | 36 | 278.67 | 278.10 | 279.38 | 277.85 | 280.51 |
| Unknown sex | 4 | 290.36 | 290.10 | 296.66 | 289.63 | 288.16 |

Table: MAE (g) by subgroup on the same test set. {#tbl-group-errors}
<!-- END RESULTS -->

All five models have higher MAE for males than females. We impute the training mode for four cases with unrecorded sex. OLS overpredicts on all four, with a mean residual of −290.36 g. A single error can materially change results for a group of four. Chinstrap has only 11 test cases and higher MAE than Gentoo for all five models. The table describes two overlapping ways of grouping the same test set. [\[10\]](#ref-repo)

### Evaluation by Year

<!-- RESULTS temporal -->
| Model | MAE 2008 (g) | In 95% PI | MAE 2009 (g) | In 95% PI |
| --- | ---: | ---: | ---: | ---: |
| Median | 688.60 | – | 698.11 | – |
| OLS | 254.11 | 107/114 | 225.42 | 111/119 |
| M1 | 251.99 | 104/114 | 226.24 | 110/119 |
| M2 | 255.58 | 112/114 | 236.43 | 111/119 |
| M3 | 253.24 | 109/114 | 228.11 | 111/119 |
| M4 | 253.35 | 104/114 | 227.81 | 110/119 |

Table: Evaluation by year, with 114 cases in 2008 and 119 in 2009. {#tbl-temporal}
<!-- END RESULTS -->

The point prediction MAEs use models fit on all earlier years. Predictor selection drops flipper length for 2008 and retains all five predictors for 2009, when OLS has the lowest MAE. Prediction intervals use separate calibration data from the earlier years. At the 95% target, OLS covers 107 of 114 cases and 111 of 119, below nominal coverage in both runs. These results describe year-to-year changes within Palmer Penguins.

<!-- PAGE -->

<a id="khoang"></a>

## Confidence and Prediction Intervals

**Classical OLS intervals.** The 95% CI for the mean uses the standard error $s\sqrt{h_0}$ of $\hat y_0$, where $h_0=x_0^\top(X^\top X)^{-1}x_0$, $x_0$ is the new design vector, and $s$ is the residual standard error. The 95% PI for an individual uses $s\sqrt{1+h_0}$ to include the variance of an unobserved individual error. Both multiply by $t_{266,\,0.975}$ to obtain the half-width. The classical PI relies on correct mean specification and normal, independent, homoskedastic errors. [\[4\]](#ref-islp), [\[7\]](#ref-statsmodels)

<!-- RESULTS classical-example -->
For a female Adelie with a 190 mm flipper, 38.5 mm bill length, and 17.9 mm bill depth, OLS fit on 273 rows predicts 3,469.93 g. The 95% mean CI is [3,402.96 to 3,536.90] g. The 95% individual PI is [2,904.36 to 4,035.50] g.
<!-- END RESULTS -->

**Split conformal intervals.** The selection procedure retains all five predictors on 218 proper training rows. For the fitted $\hat f$, we compute $a_i=|y_i-\hat f(x_i)|$ on the 55 calibration cases. At target coverage $c$, we set $q_c=a_{(k)}$ using rank $k=\lceil(55+1)c\rceil$ in ascending order. The ranks are 51 and 54 for 90% and 95%. If $k$ exceeds the calibration sample size, the radius is infinite. The interval $[\hat f(x)-q_c,\hat f(x)+q_c]$ has fixed width $2q_c$ for a predictor and target level. M3 uses $\lambda=10$, M1 uses $\alpha=0.1$, M2 uses three knots, and M4 uses $(\epsilon,\alpha)=(1.2,0.001)$. [\[13\]](#ref-conformal), [\[10\]](#ref-repo)

<!-- RESULTS intervals -->
| Model | MAE (g) | In 90% interval | Outside | Width (g) | In 95% interval | Outside | Width (g) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| OLS | 259.09 | 66/69 (95.7%) | 3 | 1,164.93 | 67/69 (97.1%) | 2 | 1,272.58 |
| M1 | 258.41 | 66/69 (95.7%) | 3 | 1,168.82 | 67/69 (97.1%) | 2 | 1,280.39 |
| M2 | 259.31 | 62/69 (89.9%) | 7 | 1,016.15 | 68/69 (98.6%) | 1 | 1,360.08 |
| M3 | 258.24 | 66/69 (95.7%) | 3 | 1,118.01 | 68/69 (98.6%) | 1 | 1,314.66 |
| M4 | 256.12 | 64/69 (92.8%) | 5 | 1,103.42 | 68/69 (98.6%) | 1 | 1,295.73 |

Table: Test intervals after fitting on 218 cases and calibrating on 55 cases. {#tbl-intervals}
<!-- END RESULTS -->

At 90%, M2 has the narrowest interval (1,016.15 g) and leaves seven cases outside. These are five of 36 males, one of 29 females, and one of four cases with unrecorded sex. At 95%, M2's interval widens by 343.92 g, leaving one of 69 cases outside. One test case changes coverage by 1.45 percentage points. Coverage above target on this split gives limited evidence about coverage on new data.

Marginal split conformal coverage requires exchangeability of the calibration cases and the new observation, with the prediction procedure fixed independently of calibration labels. Marginal coverage averages over random data. Coverage for a species or individual can differ. The fitting procedure allocates calibration rows before predictor or hyperparameter selection. The group developed the design on Palmer Penguins and inspected results on these test IDs, so the [interval table](#tbl-intervals) reports retrospective coverage. Exchangeability also requires care when predicting later years. [\[13\]](#ref-conformal)

<!-- PAGE -->

<a id="ung-dung"></a>

# Prediction Application

[Group 4's live web application](https://palmer-penguins-lab01.vercel.app/) · [Recorded group demonstration](https://drive.google.com/file/d/1Xoy28Eo-tf4dKJQ5IrZA2FfyYbU5_crm/view?usp=sharing) · [Notebook](../source/lab01.ipynb)

The app accepts species, sex, the three measurements, and a choice of OLS or M1–M4. It offers five example individuals, a photograph showing measurement locations, and sliders. The notebook and Voilà use Python predictors. The static website exports fitted parameters for ten predictors (five models in two modes) to JSON. JavaScript applies the same preprocessing, prediction, and interval calculations in the browser. M2 uses its fitted B-spline basis. M3 uses its fitted splines, centering offsets, and tangent extrapolation. A fully loaded tab can predict and export CSV offline. [\[10\]](#ref-repo)

![The web application in Chromium for a female Adelie with measurements 190, 38.5, and 17.9 mm at 95% in Individual Intervals. The photograph is credited in the references.](figures/final/web-example.png){#fig-web width=99%}

<!-- RESULTS web-example -->
| Flipper length (mm) | Model | Prediction (g) | Interval (g) |
| ---: | --- | ---: | ---: |
| 190 | OLS | 3,455.1 | [2,818.8 to 4,091.3] |
| 200 | OLS | 3,580.5 | [2,944.2 to 4,216.8] |
| 200 | M2 | 3,577.4 | [2,897.3 to 4,257.4] |

Table: Three predictions in Individual Intervals at the 95% target level. {#tbl-web-example}
<!-- END RESULTS -->

Choose a female Adelie and enter flipper length 190 mm, bill length 38.5 mm, and bill depth 17.9 mm. In **Individual Intervals** at 95%, select **Predict** to see the OLS point estimate, bounds, and test statistics for the fit on 218 rows. Increasing flipper length to 200 mm changes one input while leaving the other four fixed. Switching to M2 on the same inputs changes the point estimate and the bounds. In **Benchmark**, all five models fit 273 rows and return a point prediction. OLS also provides classical intervals.

- **Individual Prediction** (*Dự đoán cá thể*) has Trend, Residuals, Error by Species, and Observed vs. Predicted. Trend can overlay all five prediction curves and display the M3 minus OLS difference for a measurement.
- **Model Comparison** (*So sánh mô hình*) shows five individual intervals on the same scale or four bootstrap intervals for $\Delta$MAE in Benchmark. It also provides test scores, fixed and nested cross-validation results, and MAE by year. [Benchmark screenshot](figures/final/web-compare-benchmark.png)
- **Interval Validation** (*Kiểm chứng khoảng*) lets users select a test ID or compare coverage and interval width across ten model-level combinations.
- **Method** (*Phương pháp*) shows the 218/55/69 split, the 55 ranked calibration errors, and the selected radius. [Calibration screenshot](figures/final/web-calibration-rank.png)

Users can pin points, expand plots, and export predictions and diagnostics to CSV. [Application guide](section-3-4-application.md) · [\[16\]](#ref-photo)

The integration checks include 53 unit tests and a notebook run from a clean kernel. In 175,410 Python and JavaScript comparisons across 4,480 inputs, the largest absolute difference was 3.64 × 10⁻¹² g. Browser checks cover mobile interaction, 200% zoom, CSV, concurrent sessions, and offline prediction. The deployment documentation describes the Voilà version on Render, including caching and connection recovery, and the public Vercel application. [Deployment and reproduction](static-deployment.md)

<!-- PAGE -->

<a id="ket-luan"></a>

# Conclusions and Limitations

## Answers to the Research Questions

**Predictive value of the inputs.** On 69 test cases, the three measurements, species, and sex allow OLS to reduce MAE by 363.61 g from the training-median baseline. The training ablation shows the largest contribution when species and sex are retained. OLS provides interpretable slopes and group shifts in the common design, with test MAE of 256.68 g and test $R^2$ of 0.8329.

**Coefficient stability.** Ridge at $\alpha=0.1$ slightly reduces the across-fold SDs of all six coefficients. The Gentoo SD falls from 72.85 to 69.96 g. Test MAE falls by 0.33 g, with the paired interval including zero.

**Value of curvature.** M2 shows more curvature than M3 and ranks behind OLS in nested MAE and test RMSE. The nonlinear tests provide limited evidence that M2 needs the extra dimensions. With $\lambda=100$, the M3 curves are nearly linear and its test error is close to OLS.

**Sensitivity to influential observations.** Dropping the three largest-Cook IDs changes predictions by 7.57 g for Huber compared with 13.72 g for OLS on the remaining training rows. This result pertains to the refit examined. The paired bootstrap gives weak evidence for a Huber advantage in MAE.

**Individual uncertainty.** The conformal intervals are about 1.02–1.36 kg wide. The counts outside the intervals depend on the fitted predictor and target level. Benchmark point predictions have mean absolute errors of about 253–257 g. For an individual estimate, consider the prediction interval and where the inputs lie in the observed data.

## Scope of Generalization

The observational sample covers three species, three islands, and three years. The random split evaluates predictions within the same data source, and the two temporal splits evaluate the following year within Palmer Penguins. Several test subgroups are small. Their errors and coverage can shift with a single observation. Multicollinearity and different measurement ranges across species make individual coefficients less stable and limit comparisons at rare combinations. We interpret the fitted relationships as adjusted associations in the observed data.

Nested cross-validation and temporal evaluation keep evaluation targets out of selection and fitting within each run. The evaluations still draw on Palmer Penguins, which informed development. The specification tests are exploratory, and the paired bootstrap reflects uncertainty on one split. A prospective evaluation needs an independent collection. The group can prespecify the procedure, use a separate calibration set, and evaluate by collection period or site.

<!-- PAGE -->

# References {.unnumbered #tai-lieu}

<a id="ref-brief"></a>

**[1]** *Linear Regression Project*. Introduction to Machine Learning assignment brief, Sections 1–5, 3 pages. Course handout.

<a id="ref-palmer"></a>

**[2]** A. M. Horst, A. P. Hill, and K. B. Gorman, *palmerpenguins: Palmer Archipelago (Antarctica) penguin data*, 2020. [DOI 10.5281/zenodo.3960218](https://doi.org/10.5281/zenodo.3960218) · [Data and CC0 license](https://allisonhorst.github.io/palmerpenguins/)

<a id="ref-gorman"></a>

**[3]** K. B. Gorman, T. D. Williams, and W. R. Fraser, “Ecological sexual dimorphism and environmental variability within a community of Antarctic penguins (genus *Pygoscelis*),” *PLOS ONE*, vol. 9, no. 3, e90081, 2014. [DOI 10.1371/journal.pone.0090081](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0090081)

<a id="ref-islp"></a>

**[4]** G. James, D. Witten, T. Hastie, R. Tibshirani, and J. Taylor, *An Introduction to Statistical Learning with Applications in Python*. Springer, 2023, Chapters 3 and 5–7. [DOI 10.1007/978-3-031-38747-0](https://link.springer.com/book/10.1007/978-3-031-38747-0)

<a id="ref-sklearn"></a>

**[5]** Scikit-learn, version 1.8 documentation. [Linear Models](https://scikit-learn.org/1.8/modules/linear_model.html) · [SplineTransformer](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.SplineTransformer.html) · [OneHotEncoder](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.OneHotEncoder.html)

<a id="ref-scipy"></a>

**[6]** SciPy, interpolation and statistics reference. [Smoothing splines](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.make_smoothing_spline.html) · [Pearson correlation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html) · [Bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)

<a id="ref-statsmodels"></a>

**[7]** Statsmodels, version 0.14.6, regression inference and tests. [Welch ANOVA](https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.oneway.anova_oneway.html) · [Koenker](https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.diagnostic.het_breuschpagan.html) · [RESET](https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.diagnostic.linear_reset.html) · [OLS intervals](https://www.statsmodels.org/v0.14.6/generated/statsmodels.regression.linear_model.OLSResults.get_prediction.html)

<a id="ref-ridge"></a>

**[8]** A. E. Hoerl and R. W. Kennard, “Ridge regression: biased estimation for nonorthogonal problems,” *Technometrics*, vol. 12, no. 1, pp. 55–67, 1970. [DOI 10.1080/00401706.1970.10488634](https://doi.org/10.1080/00401706.1970.10488634)

<a id="ref-additive"></a>

**[9]** A. Buja, T. Hastie, and R. Tibshirani, “Linear smoothers and additive models,” *The Annals of Statistics*, vol. 17, no. 2, pp. 453–510, 1989. [DOI 10.1214/aos/1176347115](https://doi.org/10.1214/aos/1176347115)

<a id="ref-repo"></a>

**[10]** Group 4, *Palmer Penguins Regression*, 2026. [Repository and deployment history](https://github.com/phuctran33/regression-lab01) · [Verified study revision](https://github.com/phuctran33/regression-lab01/tree/bf95216395746d2ae93c02461c54d0f82967e4cf) · [Results by fold, configuration, and row ID](https://github.com/phuctran33/regression-lab01/blob/bf95216395746d2ae93c02461c54d0f82967e4cf/report/comparison.json)

<a id="ref-huber"></a>

**[11]** P. J. Huber, “Robust estimation of a location parameter,” *The Annals of Mathematical Statistics*, vol. 35, no. 1, pp. 73–101, 1964. [DOI 10.1214/aoms/1177703732](https://doi.org/10.1214/aoms/1177703732)

<a id="ref-nested"></a>

**[12]** S. Varma and R. Simon, “Bias in error estimation when using cross-validation for model selection,” *BMC Bioinformatics*, vol. 7, article 91, 2006. [DOI 10.1186/1471-2105-7-91](https://doi.org/10.1186/1471-2105-7-91)

<a id="ref-conformal"></a>

**[13]** J. Lei, M. G’Sell, A. Rinaldo, R. J. Tibshirani, and L. Wasserman, “Distribution-free predictive inference for regression,” *Journal of the American Statistical Association*, vol. 113, no. 523, pp. 1094–1111, 2018. [DOI 10.1080/01621459.2017.1307116](https://doi.org/10.1080/01621459.2017.1307116)

<a id="ref-blocked"></a>

**[14]** D. R. Roberts et al., “Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure,” *Ecography*, vol. 40, no. 8, pp. 913–929, 2017. [DOI 10.1111/ecog.02881](https://doi.org/10.1111/ecog.02881)

<a id="ref-hc3"></a>

**[15]** J. G. MacKinnon and H. White, “Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties,” *Journal of Econometrics*, vol. 29, no. 3, pp. 305–325, 1985. [DOI 10.1016/0304-4076(85)90158-7](https://doi.org/10.1016/0304-4076(85)90158-7)

<a id="ref-photo"></a>

**[16]** The application uses cropped versions of C. Michel's Adélie photograph (CC BY 2.0), lwolfartist's Chinstrap photograph (CC BY 2.0), and Andrew Shiva / Wikipedia's Gentoo photograph (CC BY-SA 4.0). [Adélie](https://commons.wikimedia.org/wiki/File:Ad%C3%A9lie_penguin_%2815193636494%29.jpg) · [Chinstrap](https://commons.wikimedia.org/wiki/File:Chinstrap_penguin_half_moon_island_1.17.25_DSC_8717-topaz-rawdenoise.jpg) · [Gentoo](https://commons.wikimedia.org/wiki/File:Brown_Bluff-2016-Tabarin_Peninsula%E2%80%93Gentoo_penguin_(Pygoscelis_papua)_03.jpg)
