from argparse import ArgumentParser
from numbers import Integral
from warnings import catch_warnings, filterwarnings, warn

import numpy as np
import pandas as pd
from scipy.interpolate import make_smoothing_spline
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import mean_absolute_error
from sklearn.utils.validation import check_is_fitted, validate_data

from ..modeling import (
    FEATURES,
    NUMERIC,
    TARGET,
    cv_splitter,
    load_penguins,
    make_pipeline,
    run_model,
    split_penguins,
)

NAME = "M3"
LAMBDA_CANDIDATES = (0.1, 1.0, 10.0, 100.0, 300.0, 1000.0, 3000.0)
NONCONVERGENCE = "Additive smoothing spline backfitting reached max_iter."


class AdditiveSmoothingSpline(RegressorMixin, BaseEstimator):
    """Fit centered natural cubic smoothing splines and linear effects by backfitting."""

    def __init__(self, *, smooth_indices, lam, max_iter=300, tol=0.01):
        self.smooth_indices = smooth_indices
        self.lam = lam
        self.max_iter = max_iter
        self.tol = tol

    def fit(self, X, y):
        X, y = validate_data(self, X, y, y_numeric=True)
        smooth_indices = tuple(self.smooth_indices)
        if (not smooth_indices or len(set(smooth_indices)) != len(smooth_indices)
                or any(not isinstance(index, Integral) or not 0 <= index < X.shape[1]
                       for index in smooth_indices)):
            raise ValueError("smooth_indices must contain distinct feature indices in range.")
        if not np.isfinite(self.lam) or self.lam < 0:
            raise ValueError("lam must be finite and nonnegative.")
        if (not isinstance(self.max_iter, Integral) or self.max_iter < 1
                or not np.isfinite(self.tol) or self.tol <= 0):
            raise ValueError("max_iter must be a positive integer and tol must be finite and positive.")

        # The shared preprocessor emits numeric columns before the one-hot columns.
        linear_indices = np.delete(np.arange(X.shape[1]), smooth_indices)
        linear_design = np.column_stack((np.ones(len(X)), X[:, linear_indices]))
        groups = [
            np.unique(X[:, index], return_inverse=True, return_counts=True)
            for index in smooth_indices
        ]
        if any(len(knots) < 5 for knots, _, _ in groups):
            raise ValueError("Each smooth feature needs at least five distinct training values.")

        components = np.zeros((len(X), len(groups)))
        linear_fitted = np.full(len(X), y.mean())
        for n_iter in range(1, self.max_iter + 1):
            previous_components = components.copy()
            previous_linear = linear_fitted
            splines = []
            centers = []
            residual = y - linear_fitted - components.sum(axis=1)
            for term, (knots, inverse, counts) in enumerate(groups):
                residual += components[:, term]
                # Counts preserve the original squared-error objective for repeated x.
                means = np.bincount(inverse, weights=residual) / counts
                spline = make_smoothing_spline(knots, means, w=counts, lam=self.lam)
                fitted = spline(knots)[inverse]
                center = fitted.mean()
                components[:, term] = fitted - center
                residual -= components[:, term]
                splines.append(spline)
                centers.append(center)

            coefficients = np.linalg.lstsq(linear_design, y - components.sum(axis=1), rcond=None)[0]
            linear_fitted = linear_design @ coefficients
            change = max(
                np.abs(components - previous_components).max(),
                np.abs(linear_fitted - previous_linear).max(),
            )
            if change <= self.tol:
                break
        self.n_iter_ = n_iter
        self.max_change_ = float(change)
        self.converged_ = bool(change <= self.tol)
        if not self.converged_:
            warn(NONCONVERGENCE, ConvergenceWarning, stacklevel=2)
        self.intercept_ = coefficients[0]
        self.linear_indices_ = linear_indices
        self.linear_coef_ = coefficients[1:]
        self.smooth_indices_ = smooth_indices
        self.splines_ = splines
        self.centers_ = centers
        return self

    def predict(self, X):
        check_is_fitted(self, "splines_")
        X = validate_data(self, X, reset=False)
        predictions = self.intercept_ + X[:, self.linear_indices_] @ self.linear_coef_
        for index, spline, center in zip(self.smooth_indices_, self.splines_, self.centers_):
            x = X[:, index]
            left, right = spline.t[spline.k], spline.t[-spline.k - 1]
            inside = np.clip(x, left, right)
            # Extend each natural spline with its endpoint tangents beyond the training range.
            predictions += spline(inside) + (x - inside) * spline(inside, nu=1) - center
        return predictions


ESTIMATOR = AdditiveSmoothingSpline(
    smooth_indices=tuple(range(len(NUMERIC))),
    lam=100.0,
)


def build_model(*, features=None):
    features = FEATURES if features is None else features
    pipeline = make_pipeline(ESTIMATOR, features=features)
    smooth_count = sum(feature in features for feature in NUMERIC)
    return pipeline.set_params(regression__smooth_indices=tuple(range(smooth_count)))


class SmoothingSplineSearch(RegressorMixin, BaseEstimator):
    """Select lambda by validation MAE among fits that converge in every fold and on refit."""

    def __init__(self, estimator, *, lambdas=LAMBDA_CANDIDATES):
        self.estimator = estimator
        self.lambdas = lambdas

    def _fit_at(self, lam, X, y):
        model = clone(self.estimator).set_params(regression__lam=lam)
        with catch_warnings():
            # This warning is accounted for in the fold/refit records below.
            filterwarnings("ignore", message=NONCONVERGENCE, category=ConvergenceWarning)
            model.fit(X, y)
        return model, model.named_steps["regression"]

    def fit(self, X, y):
        for attr in ("best_estimator_", "best_params_", "best_score_"):
            self.__dict__.pop(attr, None)
        if not isinstance(y, pd.Series):
            y = pd.Series(y, index=X.index)
        if not X.index.equals(y.index):
            raise ValueError("Features and targets must have the same row IDs and order.")
        splits = list(cv_splitter().split(X))
        self.candidates_ = []
        for lam in self.lambdas:
            folds = []
            for train, valid in splits:
                model, spline = self._fit_at(lam, X.iloc[train], y.iloc[train])
                mae = mean_absolute_error(y.iloc[valid], model.predict(X.iloc[valid])) if spline.converged_ else None
                folds.append({"iterations": spline.n_iter_, "max_change_g": spline.max_change_, "mae_g": mae})
            errors = [fold["mae_g"] for fold in folds if fold["mae_g"] is not None]
            mean = float(np.mean(errors)) if len(errors) == len(folds) else None
            self.candidates_.append({"lambda": lam, "folds": folds, "mean_mae_g": mean})

        eligible = [row for row in self.candidates_ if row["mean_mae_g"] is not None]
        for row in sorted(eligible, key=lambda candidate: candidate["mean_mae_g"]):
            model, spline = self._fit_at(row["lambda"], X, y)
            row["refit"] = {"converged": spline.converged_, "iterations": spline.n_iter_,
                            "max_change_g": spline.max_change_}
            if spline.converged_:
                self.best_estimator_ = model
                self.best_params_ = {"regression__lam": row["lambda"]}
                self.best_score_ = -row["mean_mae_g"]
                return self
        raise RuntimeError("No M3 lambda converged in every validation fold and on the final refit.")

    @property
    def named_steps(self):
        check_is_fitted(self, "best_estimator_")
        return self.best_estimator_.named_steps

    def predict(self, X):
        check_is_fitted(self, "best_estimator_")
        return self.best_estimator_.predict(X)


def select_lambda():
    from ..training import fitting_procedure

    train, _ = split_penguins(load_penguins())
    result = fitting_procedure(NAME).fit(train[FEATURES], train[TARGET])
    for row in result.candidates_:
        errors = [fold["mae_g"] for fold in row["folds"] if fold["mae_g"] is not None]
        sweeps = [fold["iterations"] for fold in row["folds"]]
        score = (f"{row['mean_mae_g']:.3f} ± {np.std(errors, ddof=1):.3f} g"
                 if row["mean_mae_g"] is not None else "loại vì chưa hội tụ")
        print(f"λ = {row['lambda']:g} | MAE CV {score} | Hội tụ {len(errors)}/{len(sweeps)} | Số vòng {sweeps}")
    selected = result.named_steps["regression"]
    print(f"λ được chọn = {selected.lam:g} | Fit cuối {selected.n_iter_} vòng, Δ={selected.max_change_:.5f} g")


if __name__ == "__main__":
    parser = ArgumentParser(description="Huấn luyện và đánh giá natural cubic smoothing spline M3.")
    parser.add_argument("--select-lam", action="store_true", help="Chọn λ bằng cross-validation trên train.")
    if parser.parse_args().select_lam:
        select_lambda()
    else:
        run_model(NAME)
