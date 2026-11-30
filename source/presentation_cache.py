"""Prepare the models and opening chart once per native Render build."""
import ast
import os
from pathlib import Path

import joblib

from .analysis.uncertainty import MODULES, fit_calibrated, proper_calibration_split
from .modeling import FEATURES, TARGET, load_penguins, split_penguins
from .prediction_app import PredictionApp
from .present import presentation_notebook

DEFAULT_CACHE = Path(__file__).resolve().parents[1] / ".palmer-fits.joblib"


def fit_cache_path():
    return Path(os.environ.get("PALMER_FIT_CACHE", DEFAULT_CACHE))


def build():
    train, test = split_penguins(load_penguins())
    models = {name: module.build_model().fit(train[FEATURES], train[TARGET])
              for name, module in MODULES.items()}
    proper, calibration = proper_calibration_split(train)
    fitted = fit_calibrated(proper, calibration, models)
    source = next(cell.source for cell in presentation_notebook().cells if cell.id == "imports-and-data")
    labels = next(ast.literal_eval(node.value) for node in ast.parse(source.removeprefix("%%capture\n")).body
                  if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == "LABELS" for target in node.targets))
    app = PredictionApp(models, train, labels, test=test, calibrated=fitted)
    app.predict_button.click()
    if not app._recent_trends or not app.chart.value:
        raise RuntimeError("Could not prepare the opening Palmer chart")
    path = fit_cache_path()
    temporary = path.with_suffix(".tmp")
    joblib.dump((models, fitted, app._recent_trends), temporary)
    temporary.replace(path)
    print(f"Prepared {len(models)} benchmark and {len(fitted)} conformal fits and the opening chart.")


if __name__ == "__main__":
    build()
