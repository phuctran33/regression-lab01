"""Reproduce the shared benchmark, nested CV and split-conformal evaluation."""
import json
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor

from ..evaluation import paired_mae_bootstrap, test_predictions
from ..modeling import FEATURES, ROOT, TARGET, cv_splitter, fit_fixed, load_penguins, regression_metrics, split_penguins
from ..training import fit_models, select_features, selected_parameters
from .uncertainty import LEVELS, fit_calibrated, interval_summary, proper_calibration_split

ARTIFACT = ROOT / "report/comparison.json"


def experiment_fingerprint():
    """Invalidate saved evidence if data or the experiment implementation changes."""
    files = [ROOT / path for path in (
        "data/penguins.csv", "source/modeling.py", "source/training.py", "source/evaluation.py",
        "source/analysis/comparison.py", "source/analysis/uncertainty.py",
    )]
    files.extend(sorted((ROOT / "source/models").glob("*.py")))
    inputs = {path.relative_to(ROOT).as_posix(): sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
              for path in files}
    inputs.update({name: version(name) for name in ("numpy", "pandas", "scipy", "scikit-learn")})
    return sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()


def selected_parameter(estimator):
    params = selected_parameters(estimator)
    if len(params) > 1:
        return params
    return next(iter(params.values()), None)


def conformal_test(calibrated, test):
    rows = []
    for name, model in calibrated.items():
        for level in LEVELS:
            prediction, lower, upper = model.interval(test[FEATURES], level)
            masks = {"all": np.ones(len(test), dtype=bool)}
            for feature in ("species", "sex"):
                labels = test[feature].fillna("<thiếu>")
                masks.update({f"{feature}={label}": labels.eq(label) for label in labels.unique()})
            for group, mask in masks.items():
                rows.append({"model": name, "level": level, "group": group,
                             **interval_summary(test.loc[mask, TARGET], lower[mask], upper[mask])})
    return rows


def temporal_validation(penguins):
    """Check prediction and intervals for later years using only earlier years to fit."""
    labeled = penguins.dropna(subset=[TARGET])
    periods = []
    for year in sorted(labeled["year"].unique())[1:]:
        train = labeled.loc[labeled["year"] < year]
        test = labeled.loc[labeled["year"] == year]
        selection = select_features(train)
        full = fit_models(train, features=selection.features)
        prediction = test_predictions(full, test)
        proper, calibration = proper_calibration_split(train)
        calibrated = fit_calibrated(proper, calibration)
        periods.append({
            "year": int(year),
            "row_ids": {"train": train.index.tolist(), "test": test.index.tolist(),
                        "proper_train": proper.index.tolist(), "calibration": calibration.index.tolist()},
            "feature_selection": {"benchmark": selection.evidence(),
                                  "conformal": calibrated["OLS"].selection.evidence()},
            "parameters": {
                "benchmark": {name: selected_parameter(model) for name, model in full.items()},
                "conformal": {name: selected_parameter(model.predictor) for name, model in calibrated.items()},
            },
            "median_baseline": regression_metrics(test[TARGET], np.full(len(test), train[TARGET].median())),
            "benchmark": {name: regression_metrics(test[TARGET], values) for name, values in prediction.items()},
            "conformal_intervals": [r for r in conformal_test(calibrated, test) if r["group"] == "all"],
        })
    return periods


def benchmark():
    fingerprint = experiment_fingerprint()
    penguins = load_penguins()
    train, test = split_penguins(penguins)
    if not (train.index.is_unique and test.index.is_unique and train.index.intersection(test.index).empty):
        raise ValueError("Train and test row IDs must be unique and disjoint.")
    full = fit_models(train)
    parameters = {name: selected_parameter(model) for name, model in full.items()}
    predictions = test_predictions(full, test)
    test_metrics = {name: regression_metrics(test[TARGET], pred) for name, pred in predictions.items()}
    intervals = {}
    for name in predictions.columns.drop("OLS"):
        ci = paired_mae_bootstrap(test[TARGET], predictions["OLS"], predictions[name], name=name).iloc[0]
        intervals[name] = ci[["delta_g", "ci_low_g", "ci_high_g"]].to_dict()
    for strategy in ("mean", "median"):
        dummy = DummyRegressor(strategy=strategy).fit(train[FEATURES], train[TARGET])
        test_metrics[strategy] = regression_metrics(test[TARGET], dummy.predict(test[FEATURES]))

    rows = []
    fold_ids = []
    m3_folds = []
    feature_folds = []
    for fold, (fit_pos, val_pos) in enumerate(cv_splitter().split(train), 1):
        fit, val = train.iloc[fit_pos], train.iloc[val_pos]
        fold_ids.append(val.index.tolist())
        selection = select_features(fit)
        feature_folds.append({"fold": fold, **selection.evidence()})
        nested_models = fit_models(fit, features=selection.features)
        for name, estimator in full.items():
            fixed = fit_fixed(getattr(estimator, "best_estimator_", estimator), fit[FEATURES], fit[TARGET])
            nested = nested_models[name]
            if name == "M3":
                regression = fixed.named_steps["regression"]
                m3_folds.append({"fold": fold, "fixed_iterations": regression.n_iter_,
                                 "fixed_max_change_g": regression.max_change_, "nested": nested.candidates_})
            for protocol, model, parameter in (("fixed", fixed, parameters[name]),
                                                ("nested", nested, selected_parameter(nested))):
                rows.append({"protocol": protocol, "fold": fold, "model": name, "parameter": parameter,
                             **regression_metrics(val[TARGET], model.predict(val[FEATURES]))})
    proper, cal = proper_calibration_split(train)
    calibrated = fit_calibrated(proper, cal)
    conformal_metrics = {
        name: {"parameter": selected_parameter(model.predictor),
               **regression_metrics(test[TARGET], model.predictor.predict(test[FEATURES]))}
        for name, model in calibrated.items()
    }
    return {
        "experiment_sha256": fingerprint,
        "row_ids": {"test": test.index.tolist(), "proper_train": proper.index.tolist(),
                    "calibration": cal.index.tolist(), "outer_validation": fold_ids},
        "parameters": parameters, "benchmark": test_metrics, "paired_delta_mae": intervals,
        "test_predictions": predictions.rename_axis("row_id").reset_index().to_dict("records"),
        "cv_folds": rows, "conformal_metrics": conformal_metrics,
        "conformal_intervals": conformal_test(calibrated, test),
        "feature_selection": {"nested": feature_folds, "conformal": calibrated["OLS"].selection.evidence()},
        "temporal_validation": temporal_validation(penguins),
        "m3_convergence": {"benchmark": full["M3"].candidates_, "outer_folds": m3_folds,
                           "proper_train": calibrated["M3"].predictor.candidates_},
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ARTIFACT)
    output = parser.parse_args().output
    result = benchmark()
    if result["experiment_sha256"] != experiment_fingerprint():
        raise RuntimeError("The experiment inputs changed during evaluation. Run it again.")
    with TemporaryDirectory(dir=output.resolve().parent) as directory:
        temporary = Path(directory) / output.name
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                             encoding="utf-8")
        temporary.replace(output)
    print(pd.DataFrame(result["benchmark"]).T.round(3))
    metrics = list(result["benchmark"]["OLS"])
    print(pd.DataFrame(result["cv_folds"]).groupby(["protocol", "model"])[metrics].agg(["mean", "std"]).round(3))
    print(pd.DataFrame(result["conformal_intervals"]).query("group == 'all'").round(3))


if __name__ == "__main__":
    main()
