"""Fit split-conformal predictors on proper training only, with a shared calibration split."""
from dataclasses import dataclass
from math import ceil

import numpy as np
from sklearn.model_selection import train_test_split

from ..modeling import FEATURES, SEED, TARGET
from ..training import MODULES, FeatureSelection, fit_models, select_features
from ..training import fitting_procedure as fitting_procedure

LEVELS = (0.90, 0.95)


def proper_calibration_split(train):
    if not train.index.is_unique:
        raise ValueError("Training row IDs must be unique.")
    return train_test_split(train, test_size=0.20, random_state=SEED)


def conformal_rank(n, level):
    if not 0 < level < 1:
        raise ValueError("Coverage must be strictly between zero and one.")
    return ceil((n + 1) * level)


def conformal_radius(scores, level):
    scores = np.asarray(scores, dtype=float)
    if scores.ndim != 1 or not len(scores) or not np.isfinite(scores).all() or (scores < 0).any():
        raise ValueError("Calibration requires finite absolute residuals.")
    k = conformal_rank(len(scores), level)
    return np.inf if k > len(scores) else np.partition(scores, k - 1)[k - 1]


@dataclass
class CalibratedModel:
    predictor: object
    radii: dict
    selection: FeatureSelection | None = None

    def interval(self, features, level):
        point = self.predictor.predict(features)
        radius = self.radii[level]
        return point, point - radius, point + radius


def fit_calibrated(proper, calibration, names=MODULES):
    if (not proper.index.is_unique or not calibration.index.is_unique
            or not proper.index.intersection(calibration.index).empty):
        raise ValueError("Proper training and calibration must have distinct row IDs.")
    selection = select_features(proper)
    result = {}
    for name, procedure in fit_models(proper, names, features=selection.features).items():
        scores = np.abs(calibration[TARGET] - procedure.predict(calibration[FEATURES]))
        radii = {level: conformal_radius(scores, level) for level in LEVELS}
        result[name] = CalibratedModel(procedure, radii, selection)
    return result


def interval_summary(actual, lower, upper):
    actual, lower, upper = (np.asarray(v, dtype=float) for v in (actual, lower, upper))
    if actual.ndim != 1 or not actual.size or actual.shape != lower.shape or actual.shape != upper.shape:
        raise ValueError("Each observed target must have one interval.")
    if (not np.isfinite(actual).all() or np.isnan(lower).any() or np.isnan(upper).any()
            or np.isposinf(lower).any() or np.isneginf(upper).any() or (lower > upper).any()):
        raise ValueError("Invalid bounds or observed target.")
    covered = (actual >= lower) & (actual <= upper)
    return {"n": len(actual), "outside": int((~covered).sum()), "coverage": float(covered.mean()),
            "width_g": float(np.mean(upper - lower))}
