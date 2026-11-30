"""Serialize the fitted Lab01 predictors for double-precision browser inference."""
import hashlib
import json
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
from scipy.interpolate import BSpline, PPoly
from scipy.stats import t
from sklearn.preprocessing import SplineTransformer

from .analysis.uncertainty import LEVELS, MODULES, fit_calibrated, proper_calibration_split
from .modeling import CATEGORICAL, FEATURES, TARGET, load_penguins, split_penguins
from .ols_intervals import fit_ols_inference

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 1
NUMERIC = [feature for feature in FEATURES if feature not in CATEGORICAL]
CATEGORIES = [feature for feature in FEATURES if feature in CATEGORICAL]
DEPENDENCIES = ("numpy", "pandas", "scipy", "scikit-learn", "statsmodels", "patsy",
                "joblib", "threadpoolctl")


@dataclass
class Baseline:
    train: object
    proper: object
    calibration: object
    test: object
    full: dict
    conformal: dict
    ols: object


def fit_baseline():
    train, test = split_penguins(load_penguins())
    proper, calibration = proper_calibration_split(train)
    full = {name: module.build_model().fit(train[FEATURES], train[TARGET])
            for name, module in MODULES.items()}
    calibrated = fit_calibrated(proper, calibration, full)
    return Baseline(train, proper, calibration, test, full, calibrated,
                    fit_ols_inference(full["OLS"], train)[0])


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")


def digest(content):
    return hashlib.sha256(content).hexdigest()


def polynomial(spline, extrapolation, center=0.0):
    """Represent only positive-width intervals in the valid B-spline domain."""
    ppoly = PPoly.from_spline(spline)
    lo, hi = float(spline.t[spline.k]), float(spline.t[-spline.k-1])
    active = (ppoly.x[:-1] >= lo) & (ppoly.x[1:] <= hi) & (np.diff(ppoly.x) > 0)
    return {
        "degree": spline.k,
        "knots": spline.t.tolist(),
        "breaks": [*ppoly.x[:-1][active].tolist(), hi],
        "coefficients": ppoly.c[:, active].T.tolist(),
        "extrapolation": extrapolation,
        "endValues": spline([lo, hi]).tolist(),
        "endSlopes": (spline([lo, hi], nu=1).tolist() if extrapolation == "tangent" else [0, 0]),
        "center": float(center),
    }


def categorical_columns(preprocessor):
    categorical = preprocessor.named_transformers_["categorical"]
    encoder = categorical["encoder"]
    if encoder.handle_unknown != "ignore" or encoder.drop != "first":
        raise ValueError("The browser encoder requires drop-first/ignore fitted categories.")
    return [
        {"feature": feature, "impute": impute, "categories": values.tolist(),
         "drop": int(drop), "unknown": encoder.handle_unknown}
        for feature, impute, values, drop in zip(
            CATEGORIES, categorical["imputer"].statistics_, encoder.categories_,
            encoder.drop_idx_, strict=True)
    ]


def serialize_predictor(fitted):
    pipeline = getattr(fitted, "best_estimator_", fitted)
    preprocessor, estimator = (pipeline.named_steps[key] for key in ("preprocess", "regression"))
    numeric = preprocessor.named_transformers_["numeric"]
    transform = numeric["scaler"]
    params = {key: value for key, value in estimator.get_params().items()
              if key in ("alpha", "epsilon", "lam")}
    result = {
        "numeric": NUMERIC,
        "impute": numeric["imputer"].statistics_.tolist(),
        "categorical": categorical_columns(preprocessor),
        "design": preprocessor.get_feature_names_out().tolist(),
        "intercept": float(estimator.intercept_),
        "fittedParameters": params,
    }
    if isinstance(transform, SplineTransformer):
        if transform.extrapolation != "constant" or transform.include_bias:
            raise ValueError("Unexpected fitted spline basis.")
        offset = 0
        components = []
        for basis in transform.bsplines_:
            columns = basis.c.shape[1] - 1
            weights = estimator.coef_[offset:offset + columns]
            weighted = BSpline(basis.t, basis.c[:, :columns] @ weights, basis.k)
            components.append(polynomial(weighted, "constant"))
            offset += columns
        result.update(kind="basis", components=components, includeBias=transform.include_bias,
                      coefficients=estimator.coef_.tolist(), categoricalCoefficients=estimator.coef_[offset:].tolist())
        result["fittedParameters"]["n_knots"] = transform.n_knots
    else:
        result.update(mean=transform.mean_.tolist(), scale=transform.scale_.tolist())
        if hasattr(estimator, "splines_"):
            components = [
                {"index": int(index), **polynomial(spline, "tangent", center)}
                for index, spline, center in zip(
                    estimator.smooth_indices_, estimator.splines_, estimator.centers_, strict=True)
            ]
            result.update(kind="additive", components=components, linearIndices=estimator.linear_indices_.tolist(),
                          coefficients=estimator.linear_coef_.tolist())
        else:
            result.update(kind="affine", coefficients=estimator.coef_.tolist())
    return result


def model_artifact(baseline):
    ols = baseline.ols
    return {
        "schemaVersion": SCHEMA,
        "features": FEATURES,
        "levels": list(LEVELS),
        "models": list(baseline.full),
        "predictors": {
            "full": {name: serialize_predictor(fit) for name, fit in baseline.full.items()},
            "conformal": {
                name: {**serialize_predictor(fit.predictor),
                       "radii": [float(fit.radii[level]) for level in LEVELS]}
                for name, fit in baseline.conformal.items()
            },
        },
        "ols": {"design": ols.model.exog_names, "beta": ols.params.tolist(),
                "covariance": ols.cov_params().to_numpy().tolist(), "residualVariance": float(ols.scale),
                "df": int(ols.df_resid), "critical": float(t.ppf(0.975, ols.df_resid))},
    }


def provenance(baseline, source_sha):
    splits = {}
    for name in ("train", "proper", "calibration", "test"):
        ids = getattr(baseline, name).index.tolist()
        splits[name] = {"ids": ids, "sha256": digest(json_bytes(ids))}
    return {
        "sourceSHA": source_sha,
        "dataSHA256": digest((ROOT / "data/penguins.csv").read_bytes()),
        "comparisonSHA256": digest((ROOT / "report/comparison.json").read_bytes()),
        "schemaVersion": SCHEMA,
        "features": FEATURES,
        "splits": splits,
        "dependencies": {name: version(name) for name in DEPENDENCIES},
    }
