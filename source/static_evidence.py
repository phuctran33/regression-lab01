"""Publish read-only evidence derived from the original fitted Lab01 estimators."""
import ast
import json
from math import ceil

import numpy as np
from matplotlib.cbook import boxplot_stats

from .analysis.uncertainty import LEVELS, interval_summary
from .modeling import FEATURES, TARGET, regression_metrics
from .prediction_evidence import demo_rows, verified_benchmark
from .static_export import NUMERIC, ROOT, SCHEMA


def notebook_labels():
    notebook = json.loads((ROOT / "source/lab01.ipynb").read_text(encoding="utf-8"))
    imports = next(cell["source"] for cell in notebook["cells"] if cell["id"] == "imports-and-data")
    labels = next(ast.literal_eval(node.value) for node in ast.parse("".join(imports)).body
                  if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == "LABELS" for target in node.targets))
    return {key: labels[key] for key in FEATURES}


def plain(frame):
    return frame.astype(object).where(frame.notna(), None)


def rows(frame):
    return [[index, *values] for index, values in
            zip(frame.index, plain(frame[[*FEATURES, TARGET]]).values.tolist(), strict=True)]


def support_ranges(sample):
    return {
        species: {"n": len(group), "fields": {
            feature: {"min": float(series.min()), "max": float(series.max()), "n": int(series.count())}
            for feature in NUMERIC if not (series := group[feature]).dropna().empty
        }} for species, group in sample.groupby("species")
    }


def model_statistics(test, point):
    residuals = test[TARGET] - point
    counts, edges = np.histogram(residuals, bins="sturges")
    boxes = {}
    for species, errors in residuals.abs().groupby(test.species.fillna("Thiếu"), sort=True):
        stats, = boxplot_stats(errors)
        boxes[species] = {"n": len(errors), **{
            key: float(stats[key]) for key in ("q1", "med", "q3", "whislo", "whishi")
        }, "fliers": stats["fliers"].tolist()}
    return {"predictions": point.tolist(), "metrics": regression_metrics(test[TARGET], point),
            "histogram": {"median": float(residuals.median()), "counts": counts.tolist(), "edges": edges.tolist()},
            "box": boxes}


def build_evidence(baseline):
    train, proper, calibration, test = (baseline.train, baseline.proper, baseline.calibration, baseline.test)
    predictions = {name: fitted.predict(test[FEATURES]) for name, fitted in baseline.full.items()}
    benchmark = verified_benchmark(test, predictions)
    if benchmark is None:
        raise ValueError("The fitted Benchmark predictions disagree with report/comparison.json.")
    cv = {}
    for name in baseline.full:
        cv[name] = {protocol: float(np.mean([row["MAE (g)"] for row in benchmark["cv_folds"]
                                           if row["model"] == name and row["protocol"] == protocol]))
                    for protocol in ("fixed", "nested")}
    full = {name: model_statistics(test, point) for name, point in predictions.items()}
    conformal = {}
    for name, fitted in baseline.conformal.items():
        point = fitted.predictor.predict(test[FEATURES])
        scores = np.abs(calibration[TARGET] - fitted.predictor.predict(calibration[FEATURES]))
        conformal[name] = {
            **model_statistics(test, point),
            "calibration": [[index, float(score)] for index, score in scores.items()],
            "levels": {str(level): {"rank": ceil((len(calibration) + 1) * level), **interval_summary(
                test[TARGET], point - fitted.radii[level], point + fitted.radii[level])} for level in LEVELS},
        }
    ranges = {key: {"min": float(train[key].min()), "max": float(train[key].max()), "step": 0.1}
              for key in NUMERIC}
    defaults = {key: float(train[key].median()) if key in NUMERIC else train[key].mode().iloc[0]
                for key in FEATURES}
    presets = [{"id": int(index), "label": label, "values": plain(train.loc[[index], FEATURES]).iloc[0].to_dict()}
               for label, index in demo_rows(train).items()]
    return {
        "schemaVersion": SCHEMA, "labels": notebook_labels(), "numeric": NUMERIC, "ranges": ranges,
        "defaults": defaults, "presets": presets,
        "categories": {key: sorted(train[key].dropna().unique()) for key in FEATURES if key not in NUMERIC},
        "train": rows(train), "test": rows(test),
        "mass": [float(train[TARGET].min()), float(train[TARGET].max())],
        "support": {"full": support_ranges(train), "conformal": support_ranges(proper)},
        "statistics": {"full": full, "conformal": conformal},
        "benchmark": {"cv": cv, "paired": benchmark["paired_delta_mae"]},
    }
