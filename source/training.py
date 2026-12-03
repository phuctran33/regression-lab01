"""Shared selection procedure for benchmark, nested CV and proper training."""

from .modeling import FEATURES, TARGET, grid_search
from .models import m1, m2, m3, m4, ols

MODULES = {module.NAME: module for module in (ols, m1, m2, m3, m4)}


def fitting_procedure(name):
    module = MODULES[name]
    model = module.build_model()
    if name == m3.NAME:
        return m3.SmoothingSplineSearch(model)
    if name in (m2.NAME, m4.NAME):
        return grid_search(model, module.GRID)
    return model


def fit_models(train, names=MODULES):
    return {name: fitting_procedure(name).fit(train[FEATURES], train[TARGET]) for name in names}


def selected_parameters(model):
    return {key.rsplit("__", 1)[-1]: value for key, value in getattr(model, "best_params_", {}).items()}
