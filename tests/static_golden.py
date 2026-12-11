"""Generate golden rows and statistics from the original Python inference paths."""
import argparse
from pathlib import Path
from warnings import filterwarnings

import numpy as np
import pandas as pd

from source.analysis.uncertainty import LEVELS
from source.modeling import FEATURES, NUMERIC, TARGET
from source.ols_intervals import ols_prediction_intervals
from source.prediction_evidence import demo_rows, test_rows
from source.static_export import fit_baseline, json_bytes, model_artifact


def inputs(baseline, artifact):
    train, test = baseline.train, baseline.test
    median = train[NUMERIC].median().to_dict()
    default = {**median, "species": train.species.mode().iloc[0], "sex": train.sex.mode().iloc[0]}
    rows = [(f"test:{i}", row.to_dict()) for i, row in test[FEATURES].iterrows()]
    rows += [(f"train:{i}", row.to_dict()) for i, row in train[FEATURES].iterrows()]
    rows += [(f"preset:{i}", train.loc[i, FEATURES].to_dict()) for i in demo_rows(train).values()]
    rng = np.random.default_rng(43191)
    ranges = train[NUMERIC].agg(["min", "max"]).to_numpy()
    species, sexes = sorted(train.species.unique()), sorted(train.sex.dropna().unique())
    for s in species:
        for sex in sexes:
            rows.append((f"group:{s}:{sex}", {**median, "species": s, "sex": sex}))
    for index, measurement in enumerate(rng.uniform(ranges[0], ranges[1], (2_400, len(NUMERIC)))):
        row = dict(zip(NUMERIC, measurement, strict=True))
        s, sex = species[index % len(species)], sexes[index // len(species) % len(sexes)]
        rows.append((f"seed:{index}", {**row, "species": s, "sex": sex}))
    for feature in FEATURES:
        rows.append((f"missing:{feature}", {**default, feature: np.nan}))
    rows.append(("missing:all", {key: np.nan for key in FEATURES}))
    for feature in ("species", "sex"):
        rows.append((f"unknown:{feature}", {**default, feature: "unseen"}))
    for mode, models in artifact["predictors"].items():
        for name in ("M2", "M3"):
            model = models[name]
            for index, component in enumerate(model["components"]):
                feature = NUMERIC[index]
                breaks = np.asarray(component["breaks"])
                if name == "M3":
                    breaks = breaks * model["scale"][index] + model["mean"][index]
                candidates = [breaks[0]-15, breaks[-1]+15, breaks[0]-35, breaks[-1]+35]
                for knot in breaks:
                    candidates.extend([knot - 1e-7, knot, knot + 1e-7])
                for value in candidates:
                    rows.append((f"knot:{mode}:{name}:{feature}", {**default, feature: value}))
    labels, values = zip(*rows)
    frame = pd.DataFrame(values, columns=FEATURES)
    return labels, frame


def golden(baseline, artifact):
    labels, frame = inputs(baseline, artifact)
    expected = {"full": {}, "conformal": {}}
    interval_checks = {}
    test = baseline.test
    with np.errstate(invalid="raise"):
        for name, estimator in baseline.full.items():
            expected["full"][name] = estimator.predict(frame).tolist()
        ci = ols_prediction_intervals(baseline.full["OLS"], baseline.ols, frame)
        for name, fit in baseline.conformal.items():
            levels = {}
            for level in LEVELS:
                point, low, high = fit.interval(frame, level)
                levels[str(level)] = {"point": point.tolist(), "low": low.tolist(), "high": high.tolist()}
                test_estimate = fit.predictor.predict(test[FEATURES])
                heldout = test_rows(test, test_estimate, fit.radii[level])
                interval_checks[name, str(level)] = {
                    "ids": heldout.index.tolist(), "outside": heldout.index[~heldout.inside].tolist(),
                    "groups": {species: [int(group.inside.sum()), len(group)]
                               for species, group in heldout.groupby("species")},
                    "radii": float(fit.radii[level]),
                    "calibration": np.abs(baseline.calibration[TARGET] -
                                          fit.predictor.predict(baseline.calibration[FEATURES])).tolist(),
                }
            expected["conformal"][name] = levels
    return {
        "features": FEATURES, "labels": labels,
        "rows": frame.astype(object).where(frame.notna(), None).values.tolist(),
        "expected": expected,
        "ols": ci[["mean_ci_lower", "mean_ci_upper", "obs_ci_lower", "obs_ci_upper"]].values.tolist(),
        "test": {"ids": test.index.tolist(), "actual": test[TARGET].tolist(), "species": test.species.tolist()},
        "intervals": {f"{name}/{level}": result for (name, level), result in interval_checks.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    filterwarnings("ignore", message="Found unknown categories", category=UserWarning)
    fit = fit_baseline()
    args.output.mkdir(parents=True, exist_ok=True)
    artifact = model_artifact(fit)
    (args.output / "models.json").write_bytes(json_bytes(artifact))
    (args.output / "golden.json").write_bytes(json_bytes(golden(fit, artifact)))


if __name__ == "__main__":
    main()
