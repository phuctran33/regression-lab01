"""Read-only views of fitted predictors and the published cross-validation experiment."""
import json

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from .analysis.comparison import ARTIFACT, experiment_fingerprint
from .analysis.uncertainty import LEVELS, conformal_rank
from .modeling import FEATURES, NUMERIC, TARGET, regression_metrics
from .prediction_figures import Mark, STYLES, finish, number, table

LABELS = {
    "flipper_length_mm": "Chiều dài cánh bơi (mm)",
    "bill_length_mm": "Chiều dài mỏ (mm)",
    "bill_depth_mm": "Độ sâu mỏ (mm)",
    "species": "Loài",
    "sex": "Giới tính",
    TARGET: "Khối lượng cơ thể (g)",
}


def demo_rows(train):
    complete = train.dropna(subset=[*FEATURES, TARGET])
    result = {}
    for species, group in complete.groupby("species"):
        scales = group[NUMERIC].std().replace(0, 1).fillna(1)
        distance = ((group[NUMERIC] - group[NUMERIC].median()) / scales).pow(2).sum(axis=1)
        result[f"{species} · gần trung vị"] = distance.idxmin()
    if len(complete):
        result["Cá thể nhẹ nhất train có đủ số đo"] = complete[TARGET].idxmin()
        result["Cánh bơi dài nhất train có đủ số đo"] = complete["flipper_length_mm"].idxmax()
    return result


def test_rows(test, prediction, radius=None):
    frame = pd.DataFrame({"actual": test[TARGET], "pred": prediction}, index=test.index)
    frame["species"] = test.get("species", "")
    frame["residual"] = frame.actual - frame.pred
    if radius is not None:
        frame["low"], frame["high"] = frame.pred - radius, frame.pred + radius
        frame["inside"] = frame.actual.between(frame.low, frame.high)
    return frame.sort_values("pred", kind="stable")


def comparison_rows(calibrated, performance, point, level):
    rows = []
    for name, model in calibrated.items():
        pred, lo, hi = (float(a[0]) for a in model.interval(point, level))
        summary = performance[name, level]
        rows.append(dict(model=name, pred=pred, low=lo, high=hi, width=hi-lo,
                         coverage=summary["coverage"], mae=summary["MAE (g)"]))
    return pd.DataFrame(rows).set_index("model")


def verified_benchmark(test, predictions, path=ARTIFACT):
    if not path.is_file() or test is None:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("experiment_sha256") != experiment_fingerprint():
        return None
    recorded = pd.DataFrame(data["test_predictions"]).set_index("row_id")
    if not recorded.index.equals(test.index) or not predictions.keys() <= set(recorded.columns):
        return None
    for name, values in predictions.items():
        if not np.allclose(recorded[name], values, rtol=0, atol=1e-6):
            return None
        actual = regression_metrics(test[TARGET], values)
        stored = data["benchmark"][name]
        if not all(np.isclose(value, stored[key], rtol=1e-10, atol=1e-8) for key, value in actual.items()):
            return None
    return data


def canvas():
    fig = Figure(figsize=(7.2, 3.35), layout="constrained")
    return fig, fig.subplots()


def legend(ax, columns=2):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncols=columns,
              frameon=False, fontsize=8.5, borderaxespad=0, handlelength=1.6)


def interval_plot(rows, level, selected):
    fig, ax = canvas()
    for y, (name, row) in enumerate(rows.iterrows()):
        color, _, marker = STYLES.get(name, ("#35577b", "-", "o"))
        ax.hlines(y, row.low, row.high, color=color, lw=3)
        ax.plot([row.low, row.high], [y, y], "|", color=color, ms=11)
        ax.plot(row.pred, y, marker=marker, color=color, ms=8)
        if name == selected:
            ax.axhspan(y-.33, y+.33, color="#ebf2ec", zorder=0)
            ax.plot(row.pred, y, "o", mfc="none", mec="#163b39", ms=13)
    ax.set_yticks(range(len(rows)), rows.index)
    ax.invert_yaxis()
    ax.margins(y=.26)
    ax.set_xlabel("Khối lượng cá thể (g)")
    name = rows.width.idxmin()
    alt = (f"Conformal {level:.0%}. {name} có khoảng hẹp nhất ({number(rows.width.min())} g). "
           f"Các dự đoán điểm cách nhau tối đa {number(rows.pred.max() - rows.pred.min())} g.")
    note = " Ký hiệu là dự đoán điểm, hai đầu là cận. Khoảng hẹp có thể bỏ sót nhiều cá thể hơn. Chênh lệch độ rộng chưa đủ để xếp hạng mô hình. Chọn chế độ Benchmark để đối chiếu CV và bootstrap."
    data = [[n, number(r.pred), number(r.low), number(r.high), number(r.width),
             number(100*r.coverage)+"%", number(r.mae)] for n, r in rows.iterrows()]
    marks = [Mark(r.pred, i, f"{n} · mục tiêu {level:.0%}", f"{number(r.pred)} g · Khoảng {number(r.low)}–{number(r.high)} g · Rộng {number(r.width)} g · Bao phủ {number(100*r.coverage)}% · MAE {number(r.mae)} g")
             for i, (n, r) in enumerate(rows.iterrows())]
    takeaway = (f"Điểm dự đoán chênh tối đa {number(rows.pred.max()-rows.pred.min())} g. "
                f"Độ rộng khoảng từ {number(rows.width.min())} đến {number(rows.width.max())} g.")
    return finish(fig, marks, categorical_y=True, selected=rows.index.get_loc(selected), takeaway=takeaway), alt, alt + note + table(
        ["Mô hình", "Điểm (g)", "Cận dưới (g)", "Cận trên (g)", "Rộng (g)", "Bao phủ test", "MAE (g)"], data)


def coverage_plot(names, performance, selected, active_level):
    fig, ax = canvas()
    data = []
    marks = []
    for level, style in zip(LEVELS, (":", "--")):
        ax.axhline(100*level, color="#657585", lw=1, ls=style)
        ax.annotate(f"Mục tiêu {level:.0%}", (.985, 100*level), xycoords=ax.get_yaxis_transform(),
                    xytext=(0, 3), textcoords="offset points", ha="right", va="bottom", fontsize=9,
                    color="#3d5052", bbox=dict(facecolor="#f4f2ea", edgecolor="none", pad=.6))
    for name in names:
        color, line, marker = STYLES.get(name, ("#35577b", "-", "o"))
        summaries = [performance[name, level] for level in LEVELS]
        ax.plot([s["width_g"] for s in summaries], [100*s["coverage"] for s in summaries],
                color=color, ls=line, marker=marker, ms=7 if name == selected else 5, lw=2 if name == selected else 1, label=name)
        for level, s in zip(LEVELS, summaries):
            marks.append(Mark(s["width_g"], 100*s["coverage"], f"{name} · mục tiêu {level:.0%}",
                              f"Bao phủ {number(100*s['coverage'])}% · Rộng {number(s['width_g'])} g · Ngoài {s['outside']}/{s['n']}"))
            data.append([name, f"{level:.0%}", number(100*s["coverage"])+"%", number(s["width_g"]),
                         s["outside"], s["n"]])
    ax.set(xlabel="Độ rộng khoảng (g)", ylabel="Bao phủ thực nghiệm (%)")
    legend(ax, 3)
    low, high = [performance[selected, level] for level in LEVELS]
    alt = (f"{selected}: từ 90% lên 95%, khoảng rộng thêm {number(high['width_g']-low['width_g'])} g. "
           f"Số cá thể ngoài khoảng lần lượt là {low['outside']} và {high['outside']} trên {high['n']} mẫu.")
    note = (" Mỗi đường nối hai mức của một mô hình, từ khoảng hẹp đến khoảng rộng. "
            "Hai đường ngang đánh dấu mục tiêu 90% và 95%. Bao phủ thực nghiệm là tỷ lệ của tập test.")
    selected_index = list(names).index(selected) * len(LEVELS) + LEVELS.index(active_level)
    return finish(fig, marks, selected=selected_index), alt, alt + note + table(
        ["Mô hình", "Mục tiêu", "Bao phủ test", "Rộng (g)", "Ngoài", "n"], data)


def heldout_plot(rows, name, level):
    fig, ax = canvas()
    x = np.arange(1, len(rows)+1)
    inside = rows.inside.to_numpy()
    ax.fill_between(x, rows.low, rows.high, color="#c4d9d9", label="Khoảng cá thể")
    ax.plot(x, rows.pred, color="#234d60", lw=1.6, label="Dự đoán")
    ax.scatter(x[inside], rows.actual[inside], s=13, facecolor="white", edgecolor="#245c65", label="Trong khoảng")
    ax.scatter(x[~inside], rows.actual[~inside], s=40, color="#994015", marker="x", label="Ngoài khoảng")
    ax.set(xlabel="Thứ tự theo dự đoán tăng dần", ylabel="Khối lượng (g)")
    legend(ax, 4)
    alt = (f"{name} · mục tiêu {level:.0%}. {inside.sum()}/{len(rows)} cá thể trong khoảng "
           f"({number(100*inside.mean())}%), {sum(~inside)} ngoài khoảng. "
           f"Độ rộng {number((rows.high-rows.low).mean())} g.")
    data = [[i, number(r.actual), number(r.pred), number(r.low), number(r.high),
             "Trong" if r.inside else "Ngoài"] for i, r in rows.iterrows()]
    note = " Dấu × đánh dấu cá thể ngoài khoảng. Thứ tự trên trục ngang và trong bảng xếp theo dự đoán, từ nhẹ đến nặng."
    marks = [Mark(j, r.actual, f"{name} · ID {idx} · {r.species}",
                  f"ID {idx} · {'Trong' if r.inside else 'Ngoài'} khoảng · Thực {number(r.actual)} g · "
                  f"Dự đoán {number(r.pred)} g · Khoảng {number(r.low)}–{number(r.high)} g")
             for j, (idx, r) in enumerate(rows.iterrows(), 1)]
    takeaway = f"{inside.sum()}/{len(rows)} trong khoảng · {sum(~inside)} ngoài khoảng ({name}, mục tiêu {level:.0%})."
    image = finish(fig, marks, takeaway=takeaway)
    image[2]["extra"] = [f"Phần dư {number(r.residual)} g · Sai số tuyệt đối {number(abs(r.residual))} g · "
                         f"Độ rộng {number(r.high-r.low)} g" for r in rows.itertuples()]
    image[2]["observations"] = [
        {"heading": f"ID {idx} · {r.species}", "status": "Trong khoảng" if r.inside else "Ngoài khoảng",
         "values": [(label, number(value) + " g") for label, value in (
             ("Thực tế", r.actual), ("Dự đoán", r.pred), ("Sai số tuyệt đối", abs(r.residual)),
             ("Cận dưới", r.low), ("Cận trên", r.high), ("Phần dư", r.residual))]}
        for idx, r in rows.iterrows()
    ]
    image[2]["outside"] = np.flatnonzero(~inside).tolist()
    caption = alt + note + table(["ID", "Thực (g)", "Dự đoán (g)", "Dưới (g)", "Trên (g)", "Vị trí"], data)
    counts = rows.inside.groupby(rows.species.fillna("Thiếu")).agg(["sum", "size"])
    groups = [("Adélie" if species == "Adelie" else species, f"{inside_n}/{n}", number(100*inside_n/n) + "%")
              for species, inside_n, n in counts.itertuples()]
    caption += table(["Loài", "Trong khoảng / n", "Bao phủ test"], groups, summary="Theo loài",
                     note="Mục tiêu conformal áp dụng chung. Tỷ lệ quan sát có thể khác ở từng loài, "
                          "đặc biệt khi nhóm có ít cá thể test.")
    return image, alt, caption


def actual_plot(rows, name, metrics, protocol):
    fig, ax = canvas()
    lo = min(rows.actual.min(), rows.pred.min())
    hi = max(rows.actual.max(), rows.pred.max())
    pad = max(1, (hi-lo)*.04)
    ax.plot([lo-pad, hi+pad], [lo-pad, hi+pad], "--", color="#936037", label="y = x")
    ax.scatter(rows.actual, rows.pred, color="#23646a", s=18, alpha=.8, label=name)
    ax.set(xlim=(lo-pad, hi+pad), ylim=(lo-pad, hi+pad), xlabel="Khối lượng thực tế (g)", ylabel="Khối lượng dự đoán (g)")
    ax.set_aspect("equal", adjustable="box")
    legend(ax)
    worst = rows.residual.abs().idxmax()
    alt = (f"{name} · {protocol}, {len(rows)} cá thể. MAE {number(metrics['MAE (g)'])} g, "
           f"RMSE {number(metrics['RMSE (g)'])} g, R² {number(metrics['R²'], 3)}. "
           f"Sai lệch lớn nhất {number(abs(rows.at[worst, 'residual']))} g ở ID {worst}.")
    data = [[i, number(r.actual), number(r.pred), number(r.residual)] for i, r in rows.iterrows()]
    marks = [Mark(r.actual, r.pred, f"{name} · ID {idx} · {r.species}",
                  f"Thực {number(r.actual)} g · Dự đoán {number(r.pred)} g · Phần dư {number(r.residual)} g · |Sai số| {number(abs(r.residual))} g")
             for idx, r in rows.iterrows()]
    return finish(fig, marks), alt, alt + " Điểm dưới đường chéo là dự đoán thấp. MAE tóm tắt trung bình trên cả tập." + table(
        ["ID", "Thực (g)", "Dự đoán (g)", "Phần dư (g)"], data)


def benchmark_plot(data, names, n):
    fig, ax = canvas()
    names = list(names)
    contrasts = [(name, data["paired_delta_mae"][name]) for name in names if name in data["paired_delta_mae"]]
    ax.axvline(0, color="#263c38", lw=2.2, ls="--", label="ΔMAE = 0")
    legend(ax, 1)
    for i, (name, c) in enumerate(contrasts):
        color, _, marker = STYLES.get(name, ("#23646a", "-", "o"))
        ax.hlines(i, c["ci_low_g"], c["ci_high_g"], color=color, lw=2.6)
        ax.plot([c["ci_low_g"], c["ci_high_g"]], [i,i], "|", color=color, ms=9)
        ax.plot(c["delta_g"], i, marker=marker, color=color, ms=7)
    ax.set_yticks(range(len(contrasts)), [name for name, _ in contrasts])
    ax.invert_yaxis()
    ax.margins(y=.3)
    ax.set_xlabel("ΔMAE so với OLS (g)")
    folds = pd.DataFrame(data["cv_folds"])
    headers = ["Mô hình", "MAE (g)", "MSE (g²)", "RMSE (g)", "R²", "CV cố định MAE (g)", "Nested CV MAE (g)"]
    rows = []
    for name in names:
        m = data["benchmark"][name]
        means = folds.loc[folds.model.eq(name)].groupby("protocol")["MAE (g)"].mean()
        rows.append([name, number(m["MAE (g)"]), number(m["MSE (g²)"]), number(m["RMSE (g)"]), number(m["R²"], 3),
                     number(means["fixed"]), number(means["nested"])])
    containing = sum(c["ci_low_g"] <= 0 <= c["ci_high_g"] for _, c in contrasts)
    alt = f"Benchmark trên {n} cá thể. {containing}/{len(contrasts)} khoảng bootstrap ghép cặp 95% của ΔMAE chứa 0."
    details = table(headers, rows, summary="Chỉ số test và MAE trung bình các fold")
    temporal = data["temporal_validation"]
    temporal_table = table(
        ["Mô hình", *(f'{period["year"]} · n={len(period["row_ids"]["test"])}' for period in temporal)],
        [[name, *(number(period["benchmark"][name]["MAE (g)"]) for period in temporal)] for name in names],
        summary="MAE (g) khi chỉ huấn luyện từ các năm trước",
    )
    paired = [[name, *[number(c[k], 2) for k in ("delta_g", "ci_low_g", "ci_high_g")]] for name, c in contrasts]
    marks = [Mark(c["delta_g"], i, f"{n} so với OLS", f"ΔMAE {number(c['delta_g'],2)} g · CI 95% [{number(c['ci_low_g'],2)}; {number(c['ci_high_g'],2)}] g")
             for i, (n, c) in enumerate(contrasts)]
    takeaway = ("Chưa thấy mô hình nào giảm MAE rõ rệt so với OLS." if contrasts and containing == len(contrasts) else alt)
    return finish(fig, marks, categorical_y=True, takeaway=takeaway), alt, (alt + " Δ âm là giảm MAE. "
        "CV cố định dùng cấu hình đã chọn trên toàn tập train. CV lồng nhau chọn lại bộ biến và cấu hình bên trong "
        "mỗi tập huấn luyện ngoài. Đánh giá theo năm dùng dữ liệu Palmer hồi cứu." + details + temporal_table +
        table(["So với OLS", "ΔMAE (g)", "CI dưới (g)", "CI trên (g)"], paired))


def method_plot(scores, name, level, n_train, n_test, *, feature_labels=()):
    fig, ax = canvas()
    scores = np.sort(scores)
    n = len(scores)
    k = conformal_rank(n, level)
    ax.plot(np.arange(1, n+1), scores, color="#285772", label="Sai số hiệu chỉnh")
    q = scores[k-1] if k <= n else np.inf
    if np.isfinite(q):
        ax.plot(k, q, "D", color="#994015", label=f"Hạng {k}")
        ax.axhline(q, color="#8b4c27", ls=":", lw=1)
    ax.set(xlabel="Hạng sai số tuyệt đối tăng dần", ylabel="Sai số tuyệt đối (g)")
    legend(ax)
    alt = f"{name} · mục tiêu {level:.0%}, hạng {k}/{n}, bán kính {number(q)} g."
    steps = [
        (f"Học trên {n_train-n} cá thể", f"Tách {n_train} mẫu train trước khi chọn biến, cấu hình và fit."),
        (f"Dự đoán {n} mẫu hiệu chỉnh", "Dùng chính predictor đã fit, giữ riêng nhãn hiệu chỉnh."),
        ("Đo độ lệch", "Lấy trị tuyệt đối của thực tế trừ dự đoán."),
        ("Xếp hạng", f"Sắp {n} sai số từ nhỏ đến lớn."),
        (f"Lấy hạng {k}", f"Làm tròn lên ({n} + 1) × {level:.0%}."),
        ("Lập khoảng cá thể", f"Dự đoán điểm ± {number(q)} g. Độ rộng cố định {number(2*q)} g."),
        (f"Đối chiếu {n_test} mẫu test", "Đếm số khối lượng thực tế nằm giữa hai cận, kể cả bằng cận."),
    ]
    flow = '<ol class="pg-method">' + ''.join(f"<li><strong>{title}</strong> {text}</li>" for title,text in steps) + "</ol>"
    fields = "Bộ biến chọn: " + ", ".join(feature_labels) + ". " if feature_labels else ""
    marks = [Mark(i, v, f"{name} · hạng {i}/{n}", f"Sai số hiệu chỉnh {number(v)} g" + (" · Bán kính đã chọn" if i == k else ""))
             for i, v in enumerate(scores, 1)]
    caption = (alt + "<details><summary>Bảy bước, công thức chọn hạng và giả định</summary>" + flow
               + "Bao phủ biên đòi hỏi tính trao đổi và quy trình dự đoán độc lập với nhãn hiệu chỉnh. Tỷ lệ có thể khác theo loài. "
               + fields + "Kết quả bao phủ dùng lại các ID test đã được nhóm xem trong quá trình phát triển. "
               "Đổi predictor cần hiệu chỉnh lại khoảng.</details>"
               + table(["Hạng", "|Phần dư| (g)"], [(i, number(v)) for i, v in enumerate(scores, 1)]))
    return finish(fig, marks, selected=min(k, n) - 1), alt, caption
