"""Regenerate the report tables and plots, or compile the checked-in Markdown."""

import argparse
from hashlib import sha256
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from source.modeling import ROOT


REPORT = ROOT / "report"
SOURCE = REPORT / "integration.md"
FIGURES = REPORT / "figures" / "final"
MODELS = ("OLS", "M1", "M2", "M3", "M4")
MEASURES = ("Cánh bơi", "Dài mỏ", "Sâu mỏ")
SPECIES = {"Adelie": "#25677c", "Chinstrap": "#9b4b31", "Gentoo": "#377354"}
LINES = {"OLS": "#273746", "M1": "#7b61a8", "M2": "#a44b29", "M3": "#207862", "M4": "#295a97"}
BLOCK = re.compile(r"^(<!-- RESULTS ([\w-]+) -->)\n.*?^(<!-- END RESULTS -->)$", re.S | re.M)


def number(value, decimals=2):
    return f"{value:,.{decimals}f}".translate(str.maketrans({",": ".", ".": ",", "-": "−"}))


def probability(value):
    if value >= 0.0001:
        return number(value, 4)
    mantissa, exponent = f"{value:.2e}".split("e")
    return "$" + rf"{mantissa.replace('.', '{,}')}\times 10^{{{int(exponent)}}}" + "$"


def bounds(low, high, decimals=2):
    return f"[{number(low, decimals)} đến {number(high, decimals)}]"


def table(identifier, caption, columns, rows, numeric=(), *, widths=None):
    widths = widths or [3] * len(columns)
    divider = ["-" * width + (":" if index in numeric else "") for index, width in enumerate(widths)]
    rows = [columns, divider, *rows]
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in rows) + (
        f"\n\nTable: {caption} {{#tbl-{identifier}}}"
    )


def comparison_tables(results, test_n):
    metrics = ("MAE (g)", "MSE (g²)", "RMSE (g)", "R²")
    baseline_labels = {"mean": "Trung bình train", "median": "Trung vị train"}
    rows = [
        [baseline_labels.get(name, name), *(number(results["benchmark"][name][key], 4 if key == "R²" else 2)
                                          for key in metrics)]
        for name in ("mean", "median", *MODELS)
    ]
    yield "benchmark", table("benchmark", f"Hiệu năng trên {test_n} mẫu kiểm tra, mô hình fit trên 273 mẫu.",
                             ("Mô hình", *metrics), rows, (1, 2, 3, 4))
    deltas = [
        (name, number(row["delta_g"]), bounds(row["ci_low_g"], row["ci_high_g"]))
        for name, row in results["paired_delta_mae"].items()
    ]
    yield "bootstrap", table("bootstrap", "Chênh lệch MAE so với OLS trên cùng mẫu kiểm tra.",
                             ("Mô hình", "ΔMAE (g)", "CI percentile 95% (g)"), deltas, (1,))

    import pandas as pd

    folds = pd.DataFrame(results["cv_folds"])
    rows = []
    ols = folds[folds.model.eq("OLS")].pivot(index="fold", columns="protocol", values=list(metrics))
    same_ols = ols.xs("fixed", axis=1, level=1).equals(ols.xs("nested", axis=1, level=1))
    for protocol in ("fixed", "nested"):
        for name in MODELS:
            if protocol == "nested" and name == "OLS" and same_ols:
                continue
            scores = folds[(folds.model == name) & (folds.protocol == protocol)][list(metrics)]
            summary = []
            for key in metrics:
                digits = {"MSE (g²)": 0, "R²": 4}.get(key, 2)
                summary.append(f"{number(scores[key].mean(), digits)} ± {number(scores[key].std(ddof=1), digits)}")
            rows.append(("Cả hai" if name == "OLS" and same_ols else {"fixed": "Cố định", "nested": "Lồng nhau"}[protocol],
                         name, *summary))
    yield "cv", table("cv", "Trung bình ± độ lệch chuẩn mẫu giữa năm fold ngoài trên tập huấn luyện.",
                      ("Quy trình", "Mô hình", *metrics), rows, (2, 3, 4, 5))

    periods = results["temporal_validation"]
    sizes = [len(period["row_ids"]["test"]) for period in periods]
    rows = []
    for name in ("Trung vị", *MODELS):
        row = [name]
        for period in periods:
            if name == "Trung vị":
                row.extend([number(period["median_baseline"]["MAE (g)"]), "–"])
            else:
                interval = next(r for r in period["conformal_intervals"] if r["model"] == name and r["level"] == 0.95)
                row.extend([number(period["benchmark"][name]["MAE (g)"]),
                            f"{interval['n'] - interval['outside']}/{interval['n']}"])
        rows.append(row)
    yield "temporal", table(
        "temporal", f"Kiểm tra theo năm. Tập năm sau có {sizes[0]} mẫu (2008) và {sizes[1]} mẫu (2009).",
        ("Mô hình", "MAE 2008 (g)", "Trong PI 95%", "MAE 2009 (g)", "Trong PI 95%"),
        rows, (1, 2, 3, 4),
    )

    intervals = {(r["model"], r["level"]): r for r in results["conformal_intervals"] if r["group"] == "all"}
    rows = []
    for name in MODELS:
        row = [name, number(results["conformal_metrics"][name]["MAE (g)"])]
        for level in (0.90, 0.95):
            r = intervals[name, level]
            row.extend([f"{r['n'] - r['outside']}/{r['n']} ({number(100 * r['coverage'], 1)}%)",
                        r["outside"], number(r["width_g"])])
        rows.append(row)
    yield "intervals", table(
        "intervals", "Khoảng trên test của predictor fit trên 218 mẫu, hiệu chỉnh bằng 55 mẫu.",
        ("Mô hình", "MAE (g)", "Trong 90%", "Ngoài", "Rộng (g)", "Trong 95%", "Ngoài", "Rộng (g)"),
        rows, (1, 2, 3, 4, 5, 6, 7),
    )


def data_tables(raw, train, test):
    from source.eda_statistics import correlation_tables, feature_cv, group_analysis
    from source.modeling import NUMERIC, TARGET

    schema = [
        ("Loài (species)", "Danh mục", "species"),
        ("Đảo (island)", "Danh mục", "island"),
        ("Chiều dài mỏ (bill_length_mm)", "Số, mm", "bill_length_mm"),
        ("Độ sâu mỏ (bill_depth_mm)", "Số, mm", "bill_depth_mm"),
        ("Chiều dài cánh bơi (flipper_length_mm)", "Số, mm", "flipper_length_mm"),
        ("Khối lượng (body_mass_g)", "Số, g", TARGET),
        ("Giới tính (sex)", "Danh mục", "sex"),
        ("Năm (year)", "Số nguyên", "year"),
    ]
    yield "missing", table("missing", "Từ điển dữ liệu và số giá trị thiếu trước khi điền khuyết.",
                           ("Thuộc tính", "Kiểu, đơn vị", f"Gốc ({len(raw)})",
                            f"Train ({len(train)})", f"Test ({len(test)})"), [
                               (label, unit, *(frame[key].isna().sum() for frame in (raw, train, test)))
                               for label, unit, key in schema
                           ], (2, 3, 4))

    pearson, _ = correlation_tables(train)
    rows = []
    for label, group in pearson.groupby("Nhóm", sort=False):
        by_measure = group.set_index("Số đo").loc[NUMERIC]
        rows.append((label, by_measure["n"].iloc[0], *[
            f"{number(r)} {bounds(lo, hi)}"
            for r, lo, hi in by_measure[["Pearson r", "CI 95% dưới", "CI 95% trên"]].to_numpy()
        ]))
    yield "pearson", table("pearson", "Pearson r [CI bootstrap 95%] của số đo với khối lượng trên train.",
                           ("Nhóm", "n", *MEASURES), rows, (1, 2, 3, 4), widths=(14, 5, 23, 23, 25))

    summary, _, sex, _, _, _ = group_analysis(train)
    rows = []
    for label, row in sex.iterrows():
        name = row["So sánh"].split(":")[0]
        overall = summary.loc[(name, "Tất cả")]
        rows.append((name, overall["n"].astype(int),
                     f"{number(overall['mean_g'], 1)} ± {number(overall['sd_g'], 1)}",
                     f"{row['n1']}/{row['n2']}", number(row["Chênh lệch (g)"], 1),
                     bounds(row["CI 95% dưới"], row["CI 95% trên"], 1)))
    yield "eda-groups", table("eda-groups", "Khối lượng và chênh lệch trung bình đực − cái trên train.",
                              ("Loài", "n", "TB ± SD (g)", "n đực/cái", "Chênh (g)", "CI 95% (g)"),
                              rows, (1, 2, 3, 4))

    scores = feature_cv(train)
    labels = {"Bỏ flipper_length_mm": "Bỏ chiều dài cánh bơi", "Bỏ bill_length_mm": "Bỏ chiều dài mỏ",
              "Bỏ bill_depth_mm": "Bỏ độ sâu mỏ", "Bỏ species": "Bỏ loài", "Bỏ sex": "Bỏ giới tính"}
    yield "ablation", table("ablation", "Ablation bằng OLS trên năm fold phát triển chung.",
                            ("Bộ đầu vào", "MAE TB ± SD (g)", "ΔMAE TB (g)"), [
                                (labels.get(label, label),
                                 f"{number(row['MAE TB'])} ± {number(row['MAE SD'])}",
                                 number(row["Δ MAE so với đủ 5 biến (g)"])) for label, row in scores.iterrows()
                            ], (1, 2))


def inference_tables(terms, assessments):
    names = dict(zip(terms.index, ("Chặn", *MEASURES, "Chinstrap", "Gentoo", "Đực"), strict=True))
    for kind, suffix in (("classical", ""), ("hc3", " HC3")):
        ci_prefix = "CI HC3" if suffix else "CI"
        rows = [
            (names[key], number(row["Coefficient"]), number(row["SE" + suffix]), number(row["t" + suffix], 3),
             probability(row["p" + suffix]), bounds(row[ci_prefix + " low"], row[ci_prefix + " high"]))
            for key, row in terms.iterrows()
        ]
        title = "OLS với sai số chuẩn HC3" if suffix else "OLS với sai số chuẩn cổ điển"
        yield kind, table(kind, f"{title} trên tập huấn luyện.",
                          ("Hệ số", "Ước lượng (g)", "SE (g)", "t", "p", "CI 95% (g)"),
                          rows, (1, 2, 3, 4, 5), widths=(14, 13, 10, 10, 17, 31))

    rows = [
        (name, row["df"], number(row["Statistic"], 3), probability(row["p"]))
        for name, (_, row) in zip(("RESET F (HC3)", "Jarque–Bera χ²", "Koenker LM χ²"),
                                  assessments.iterrows(), strict=True)
    ]
    yield "diagnostics", table("diagnostics", "Kiểm định chẩn đoán trên phần dư OLS của tập huấn luyện.",
                                ("Kiểm định", "Bậc tự do", "Thống kê", "p"), rows, (2, 3))


def model_tables(train, test, results, fitted, regression, ridge, m2_results):
    import numpy as np
    import pandas as pd
    from source.analysis.uncertainty import fit_calibrated, proper_calibration_split
    from source.modeling import FEATURES, NUMERIC, TARGET, fit_fixed
    from source.ols_intervals import ols_prediction_intervals

    path_labels = {"flipper_length_mm": MEASURES[0], "bill_length_mm": MEASURES[1], "bill_depth_mm": MEASURES[2],
                   "species_Chinstrap": "Chinstrap", "species_Gentoo": "Gentoo", "sex_male": "Đực"}
    coefficients = ridge["coefficients"]
    generated_path = ridge["coefficient_path"]
    spread = ridge["coefficient_stability"].pivot(index="feature", columns="model", values="sd")
    yield "ridge-stability", table(
        "ridge-stability", "Độ lệch chuẩn hệ số qua năm fold (g), quy về cùng thang train.",
        ("Mô hình", *(path_labels[key] for key in coefficients.feature)),
        [(name, *(number(spread.loc[key, name]) for key in coefficients.feature)) for name in ("OLS", "M1")],
        (1, 2, 3, 4, 5, 6),
    )

    sensitivity = []
    scale = fitted["OLS"].named_steps["preprocess"].named_transformers_["numeric"].named_steps["scaler"].scale_
    influence = regression.get_influence()
    for label, ids in (
        ("Phần dư student hóa lớn nhất", [train.index[np.argmax(np.abs(influence.resid_studentized_external))]]),
        ("Ba Cook lớn nhất", pd.Series(influence.cooks_distance[0], index=train.index).nlargest(3).index.tolist()),
    ):
        rest = train.drop(ids)
        for name in ("OLS", "M4"):
            original = getattr(fitted[name], "best_estimator_", fitted[name])
            model = fit_fixed(original, rest[FEATURES], rest[TARGET])
            delta_prediction = np.abs(model.predict(rest[FEATURES]) - original.predict(rest[FEATURES]))
            new_scale = model.named_steps["preprocess"].named_transformers_["numeric"].named_steps["scaler"].scale_
            new_coef = model.named_steps["regression"].coef_.copy()
            new_coef[:len(NUMERIC)] *= scale / new_scale
            max_coef = np.max(np.abs(new_coef - original.named_steps["regression"].coef_))
            sensitivity.append((label, ", ".join(map(str, ids)), name,
                                number(delta_prediction.mean()), number(delta_prediction.max()), number(max_coef)))
    yield "sensitivity", table("sensitivity", "Độ nhạy khi fit lại cùng cấu hình và bỏ các ID trên train.",
                               ("Kịch bản", "ID bỏ", "Mô hình", r"TB \|Δŷ\| (g)",
                                r"Max \|Δŷ\| (g)", r"Max \|Δβ\| (g)"),
                               sensitivity, (3, 4, 5), widths=(28, 13, 10, 14, 14, 14))

    curve = m2_results.set_index(["biến", "mô hình"])
    rows = [
        (label, *(number(curve.loc[(feature, model), "biên độ lệch khỏi đường thẳng (g)"])
                  for model in ("M2", "M3"))) for label, feature in zip(MEASURES, NUMERIC, strict=True)
    ]
    yield "curvature", table("curvature", "Độ lệch lớn nhất khỏi đường thẳng riêng trong miền P5–P95 của train.",
                             ("Số đo", "M2 (g)", "M3 (g)"), rows, (1, 2))

    predictions = pd.DataFrame(results["test_predictions"]).set_index("row_id")[list(MODELS)]
    residuals = predictions.rsub(test[TARGET], axis=0)
    rows = []
    for feature, order in (("species", SPECIES), ("sex", ("female", "male", "thiếu"))):
        groups = test[feature].fillna("thiếu")
        for label in order:
            errors = residuals.loc[groups.eq(label)]
            rows.append(({"female": "Cái", "male": "Đực", "thiếu": "Thiếu giới tính"}.get(label, label),
                         len(errors), *[number(errors[name].abs().mean()) for name in MODELS]))
    yield "group-errors", table("group-errors", "MAE (g) theo từng nhóm trên cùng tập kiểm tra.",
                                ("Nhóm", "n", *MODELS), rows, (1, 2, 3, 4, 5, 6))

    example = pd.DataFrame([[190, 38.5, 17.9, "Adelie", "female"]], columns=FEATURES)
    classical = ols_prediction_intervals(fitted["OLS"], regression, example).iloc[0]
    yield "classical-example", (
        f"Với Adelie cái, cánh bơi 190 mm, mỏ dài 38,5 mm và sâu 17,9 mm, OLS fit trên 273 mẫu "
        f"ước lượng {number(classical['mean'])} g. CI 95% của kỳ vọng là "
        f"{bounds(classical['mean_ci_lower'], classical['mean_ci_upper'])} g. PI 95% cho cá thể là "
        f"{bounds(classical['obs_ci_lower'], classical['obs_ci_upper'])} g."
    )

    calibrated = fit_calibrated(*proper_calibration_split(train))
    wider = example.assign(flipper_length_mm=200)
    rows = []
    for name, frame in [("OLS", example), ("OLS", wider), ("M2", wider)]:
        pred, low, high = (float(x[0]) for x in calibrated[name].interval(frame, 0.95))
        rows.append((int(frame.flipper_length_mm.iloc[0]), name, number(pred, 1), bounds(low, high, 1)))
    yield "web-example", table("web-example", "Ba lượt thử ở chế độ Khoảng cá thể, mức mục tiêu 95%.",
                               ("Cánh bơi (mm)", "Mô hình", "Dự đoán (g)", "Khoảng (g)"), rows, (0, 2, 3))

    plots(train, test, predictions, fitted, regression, generated_path, example)


def plots(train, test, predictions, fitted, regression, ridge_path, example):
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import statsmodels.api as sm
    from matplotlib.ticker import FuncFormatter, MaxNLocator, NullLocator
    from source.modeling import NUMERIC, TARGET

    mpl.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "text.color": "#273746", "axes.labelcolor": "#273746",
        "axes.edgecolor": "#c7d1d6", "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": "#273746", "ytick.color": "#273746", "axes.axisbelow": True, "pdf.fonttype": 42,
        "legend.frameon": False, "legend.fontsize": 8,
    })
    FIGURES.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.savefig(FIGURES / f"{name}.pdf", bbox_inches="tight", pad_inches=0.05,
                    metadata={"Creator": "Lab 01 – Palmer Penguins", "CreationDate": None})
        fig.savefig(FIGURES / f"{name}.png", dpi=155, bbox_inches="tight", pad_inches=0.05)
        plt.close(fig)

    def axes(count, height):
        fig, panels = plt.subplots(1, count, figsize=(7.4, height), layout="constrained")
        for ax in panels:
            ax.grid(axis="y", color="#e2e8eb", linewidth=0.6)
            ax.xaxis.set_major_locator(MaxNLocator(5))
            ax.yaxis.set_major_locator(MaxNLocator(5))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: number(x, int(x != round(x)))))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda y, p: number(y, int(y != round(y)))))
        return fig, panels

    fig, (hist, groups) = axes(2, 1.8)
    bins = np.arange(2600, 6610, 250)
    hist.hist([train.loc[train.species.eq(name), TARGET] for name in SPECIES], bins=bins, stacked=True,
              color=list(SPECIES.values()), label=list(SPECIES), alpha=0.86)
    hist.set(xlabel="Khối lượng (g)", ylabel="Số cá thể")
    hist.legend(loc="upper right", fontsize=7)
    positions = np.array([0, 1, 3, 4, 6, 7])
    subsets = [train.loc[train.species.eq(name) & train.sex.eq(sex), TARGET]
               for name in SPECIES for sex in ("female", "male")]
    boxes = groups.boxplot(subsets, positions=positions, widths=0.7, patch_artist=True,
                          medianprops={"color": "#273746"}, flierprops={"markersize": 2.5})
    for patch, color, is_male in zip(boxes["boxes"], np.repeat(list(SPECIES.values()), 2), [False, True] * 3):
        patch.set(facecolor=color if is_male else "white", alpha=0.55 if is_male else 1, edgecolor=color)
    groups.set_xticks(np.arange(3) * 3 + 0.5, list(SPECIES))
    groups.set(ylabel="Khối lượng (g)", xlabel="Cái (trái), đực (phải) trong mỗi loài")
    save(fig, "eda-mass")

    fig, panels = axes(3, 1.82)
    for ax, feature, label in zip(panels, NUMERIC, MEASURES, strict=True):
        for species, color in SPECIES.items():
            part = train.loc[train.species.eq(species)]
            ax.scatter(part[feature], part[TARGET], c=color, s=8, alpha=0.46, linewidths=0)
            line = sm.nonparametric.lowess(part[TARGET], part[feature], frac=0.65)
            ax.plot(*line.T, color=color, lw=1.15)
        if feature == "bill_depth_mm":
            x = np.array([train[feature].min(), train[feature].max()])
            ax.plot(x, np.polyval(np.polyfit(train[feature], train[TARGET], 1), x),
                    color="#273746", ls="--", lw=1)
        ax.set_xlabel(f"{label} (mm)")
    panels[0].set_ylabel("Khối lượng (g)")
    save(fig, "eda-measurements")

    fig, (resid, qq) = axes(2, 2.25)
    resid.scatter(regression.fittedvalues, regression.resid, c=LINES["OLS"], s=10, alpha=0.51, linewidths=0)
    curve = sm.nonparametric.lowess(regression.resid, regression.fittedvalues, frac=0.55)
    resid.plot(*curve.T, color=LINES["M2"], lw=1.5)
    resid.axhline(0, color="#84929b", linestyle="--")
    resid.set(xlabel="Giá trị khớp (g)", ylabel="Phần dư (g)")
    qq_plot = sm.ProbPlot(regression.get_influence().resid_studentized_internal)
    qq.scatter(qq_plot.theoretical_quantiles, qq_plot.sample_quantiles, s=10, color=LINES["OLS"], alpha=0.6)
    qq.plot([-3.1, 3.1], [-3.1, 3.1], ls="--", color="#84929b")
    qq.set(xlabel="Phân vị chuẩn lý thuyết", ylabel="Phần dư student hóa nội bộ")
    save(fig, "ols-diagnostics")

    fig, panels = axes(2, 2.0)
    terms = (*NUMERIC, "species_Chinstrap", "species_Gentoo", "sex_male")
    for j, (feature, label) in enumerate(zip(terms, (*MEASURES, "Chinstrap", "Gentoo", "Đực"), strict=True)):
        ax = panels[j // 3]
        path = ridge_path.loc[ridge_path.feature.eq(feature)].sort_values("alpha")
        ax.plot(path.alpha, path.coefficient, label=label, marker="o", ms=2.6, color=list(SPECIES.values())[j % 3])
    for ax in panels:
        ax.set(xscale="log", xlabel="α (thang log)", ylabel="Hệ số (g)")
        ax.axvline(0.1, color="#86929a", linestyle="--", linewidth=0.9)
        ax.set_xticks([0.01, 0.1, 1, 10, 100], ["0,01", "0,1", "1", "10", "100"])
        ax.xaxis.set_minor_locator(NullLocator())
        ax.legend(ncol=3, loc="upper center", fontsize=7.2, handlelength=1.2)
        ax.margins(y=0.22)
    save(fig, "ridge-path")

    fig, panels = axes(3, 2.1)
    for ax, feature, label in zip(panels, NUMERIC, MEASURES, strict=True):
        observed = train[feature]
        grid = np.linspace(observed.min(), observed.max(), 201)
        inputs = pd.concat([example] * len(grid), ignore_index=True).assign(**{feature: grid})
        ax.axvspan(observed.quantile(0.05), observed.quantile(0.95), color="#edf3f4")
        for name, dash in zip(("OLS", "M2", "M3"), ("--", "-", "-."), strict=True):
            model = fitted[name]
            offset = model.predict(example)[0]
            ax.plot(grid, model.predict(inputs) - offset, linestyle=dash, label=name, color=LINES[name], lw=1.45)
        ax.plot(observed, np.full(len(observed), 0.025), "|", color="#526874", alpha=0.22, ms=4,
                transform=ax.get_xaxis_transform())
        ax.set(xlabel=f"{label} (mm)", ylim=(-780, 720))
    panels[0].set_ylabel("Thay đổi dự đoán (g)")
    panels[2].legend(loc="upper left", fontsize=7.5)
    save(fig, "conditional-effects")

    residuals = predictions.rsub(test[TARGET], axis=0)
    fig, (actual, hist, resid) = axes(3, 2.1)
    for species, color in SPECIES.items():
        valid = test.species.eq(species)
        actual.scatter(test.loc[valid, TARGET], predictions.loc[valid, "OLS"], s=13, c=color, alpha=0.7, linewidths=0)
    actual.plot([2700, 6000], [2700, 6000], "--", color="#84929b", lw=1)
    actual.set(xlabel="Thực tế (g)", ylabel="Dự đoán OLS (g)", xlim=(2650, 6100), ylim=(2650, 6100))
    for name, dash in zip(("OLS", "M2", "M4"), ("--", "-", "-."), strict=True):
        hist.hist(residuals[name], bins=np.arange(-800, 901, 200), histtype="step",
                  color=LINES[name], linestyle=dash, linewidth=1.4, label=name)
    hist.legend()
    hist.set(xlabel="Phần dư (g)", ylabel="Số cá thể")
    resid.scatter(predictions["OLS"], residuals["OLS"], s=15, color=LINES["OLS"], alpha=0.6, linewidths=0)
    resid.axhline(0, ls="--", color="#84929b", lw=1)
    resid.set(xlabel="Dự đoán OLS (g)", ylabel="Phần dư OLS (g)")
    save(fig, "test-residuals")

def refresh(comparison, m2_directory):
    import matplotlib
    matplotlib.use("Agg")
    import pandas as pd
    from source.analysis.comparison import experiment_fingerprint
    from source.evaluation import ols_tables
    from source.modeling import load_penguins, split_penguins
    from source.ols_intervals import fit_ols_inference
    from source.ridge_evaluation import analyze
    from source.training import fit_models

    results = json.loads(comparison.read_text(encoding="utf-8"))
    if results["experiment_sha256"] != experiment_fingerprint():
        raise ValueError("The comparison artifact does not match the training code, data and dependencies.")
    raw = load_penguins()
    train, test = split_penguins(raw)
    if results["row_ids"]["test"] != test.index.tolist():
        raise ValueError("The comparison artifact has different test IDs.")
    fitted = fit_models(train)
    regression, _ = fit_ols_inference(fitted["OLS"], train)
    ols = ols_tables(regression, train)
    ridge = analyze(train, test)
    curves = pd.read_csv(m2_directory / "tables" / "C_curvature_summary.csv")
    blocks = dict([
        *data_tables(raw, train, test),
        *comparison_tables(results, len(test)),
        *inference_tables(ols["OLS coefficients"], ols["OLS train diagnostics"]),
        *model_tables(train, test, results, fitted, regression, ridge, curves),
    ])
    source = SOURCE.read_text(encoding="utf-8")
    if sorted(match[1] for match in BLOCK.findall(source)) != sorted(blocks):
        raise ValueError("Report result blocks and evidence blocks differ.")
    updated = BLOCK.sub(lambda match: f"{match[1]}\n{blocks[match[2]]}\n{match[3]}", source)
    SOURCE.write_text(updated, encoding="utf-8")


def compile_pdf(comparison):
    pandoc = shutil.which("pandoc")
    if not pandoc:
        from pypandoc import get_pandoc_path
        pandoc = get_pandoc_path()
    engine = shutil.which("xelatex")
    if not engine:
        raise RuntimeError("Install a TeX distribution with XeLaTeX and add it to PATH.")
    env = {**os.environ, "SOURCE_DATE_EPOCH": "1796428800", "TZ": "UTC"}
    with TemporaryDirectory(prefix="lab01-report-") as work:
        draft = Path(work)
        tex = draft / "integration.tex"
        markdown = SOURCE.read_text(encoding="utf-8")
        markdown = markdown.replace("<!-- PAGE -->", r"\clearpage").replace("<!-- CONTENTS -->", r"\tableofcontents")
        markdown = markdown.replace("# Tài liệu tham khảo {.unnumbered #tai-lieu}",
                                    "\\phantomsection\n\n# Tài liệu tham khảo {.unnumbered #tai-lieu}"
                                    "\n\n\\markright{Tài liệu tham khảo}")
        markdown = re.sub(r" (?=\[\\\[\d+\\\]\]\(#ref-)", "\N{NO-BREAK SPACE}", markdown)
        markdown = re.sub(r"(?<=[\d\]]) (?=(?:g|kg|mm)\b)", "\N{NO-BREAK SPACE}", markdown)
        markdown = re.sub(r'<a id="((?!ref-)[\w-]+)"></a>\n\n(#{1,3} [^\n]+)', r"\2 {#\1}", markdown)
        markdown = re.sub(r'<a id="(ref-[\w-]+)"></a>',
                          lambda m: rf"\phantomsection\label{{{m[1]}}}", markdown)
        markdown = re.sub(r"figures/final/[\w-]+\.png",
                          lambda m: str(Path(m[0]).with_suffix(".pdf"))
                          if (REPORT / m[0]).with_suffix(".pdf").is_file() else m[0], markdown)
        comparison_hash = sha256(comparison.read_bytes()).hexdigest()
        source_hash = sha256(SOURCE.read_bytes()).hexdigest()
        subprocess.run([pandoc, "--from=markdown", "--to=latex", "--standalone", "--number-sections",
                        f"--metadata=reporthash:{source_hash}", f"--metadata=comparisonhash:{comparison_hash}",
                        "--template=layout.tex", "--output", tex],
                       cwd=REPORT, env=env, input=markdown, text=True, check=True)
        for _ in range(3):
            result = subprocess.run([engine, "-halt-on-error", "-interaction=nonstopmode",
                                     f"-output-directory={draft}", tex], cwd=REPORT, env=env,
                                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError(result.stdout[-12000:])
        log = (draft / "integration.log").read_text(encoding="utf-8", errors="replace")
        problems = [line for line in log.splitlines() if "Overfull" in line or "Missing character" in line
                    or "undefined" in line or "Warning: Float too large" in line]
        if problems:
            raise RuntimeError("\n".join(problems))
        shutil.copyfile(draft / "integration.pdf", REPORT / "integration.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Regenerate Markdown tables and vector figures.")
    parser.add_argument("--comparison", type=Path, default=REPORT / "comparison.json")
    parser.add_argument("--m2-directory", type=Path, default=REPORT / "m2_week2")
    args = parser.parse_args()
    if args.refresh:
        refresh(args.comparison, args.m2_directory)
    compile_pdf(args.comparison)
    print(SOURCE.with_suffix(".pdf"))


if __name__ == "__main__":
    main()
