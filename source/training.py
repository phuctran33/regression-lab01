"""Shared selection procedure for benchmark, nested CV and proper training."""

from dataclasses import dataclass

from sklearn.model_selection import cross_val_score

from .modeling import CV_SCORING, FEATURES, NUMERIC, TARGET, cv_splitter, grid_search
from .models import m1, m2, m3, m4, ols

MODULES = {module.NAME: module for module in (ols, m1, m2, m3, m4)}
FEATURE_SETS = (
    tuple(FEATURES),
    *(tuple(feature for feature in FEATURES if feature != excluded) for excluded in FEATURES),
    tuple(NUMERIC),
)


@dataclass(frozen=True)
class FeatureSelection:
    features: tuple
    candidates: tuple

    def evidence(self):
        return {
            "features": list(self.features),
            "candidates": [{"features": list(features), "mae_g": mae} for features, mae in self.candidates],
        }


def select_features(train):
    """Choose one shared feature set by OLS validation MAE using only these rows."""
    features = train[FEATURES]
    target = train[TARGET]
    scores = []
    for columns in FEATURE_SETS:
        losses = -cross_val_score(ols.build_model(features=list(columns)), features, target, cv=cv_splitter(),
                                  scoring=CV_SCORING["MAE (g)"], error_score="raise")
        scores.append((columns, float(losses.mean())))
    selected = min(scores, key=lambda pair: pair[1])[0]
    return FeatureSelection(selected, tuple(scores))


def fitting_procedure(name, *, features=None):
    module = MODULES[name]
    model = module.build_model(features=features)
    if name == m3.NAME:
        return m3.SmoothingSplineSearch(model)
    if name in (m2.NAME, m4.NAME):
        return grid_search(model, module.GRID)
    return model


def fit_models(train, names=MODULES, *, features=None):
    columns = FEATURES if features is None else list(features)
    return {name: fitting_procedure(name, features=columns).fit(train[FEATURES], train[TARGET]) for name in names}


def selected_parameters(model):
    return {key.rsplit("__", 1)[-1]: value for key, value in getattr(model, "best_params_", {}).items()}
