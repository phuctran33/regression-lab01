"""Build the trusted fitted-model cache once per native Render build."""
import os
from pathlib import Path

import joblib

from .analysis.uncertainty import MODULES, fit_calibrated, proper_calibration_split
from .modeling import FEATURES, TARGET, load_penguins, split_penguins

DEFAULT_CACHE = Path(__file__).resolve().parents[1] / ".palmer-fits.joblib"


def fit_cache_path():
    return Path(os.environ.get("PALMER_FIT_CACHE", DEFAULT_CACHE))


def build():
    train, _ = split_penguins(load_penguins())
    models = {name: module.build_model().fit(train[FEATURES], train[TARGET])
              for name, module in MODULES.items()}
    proper, calibration = proper_calibration_split(train)
    fitted = fit_calibrated(proper, calibration, models)
    path = fit_cache_path()
    temporary = path.with_suffix(".tmp")
    joblib.dump((models, fitted), temporary)
    temporary.replace(path)
    print(f"Prepared {len(models)} benchmark and {len(fitted)} conformal fits.")


if __name__ == "__main__":
    build()
