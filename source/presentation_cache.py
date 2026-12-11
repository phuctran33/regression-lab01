"""Prepare the models and opening chart once per native Render build."""
import os
from pathlib import Path
from platform import python_version
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory

import joblib

from .prediction_app import PredictionApp
from .prediction_evidence import LABELS
from .static_export import ROOT, digest, fit_baseline, json_bytes, provenance

DEFAULT_CACHE = ROOT / ".palmer-fits.joblib"


def fit_cache_path():
    return Path(os.environ.get("PALMER_FIT_CACHE", DEFAULT_CACHE))


def build():
    fit = fit_baseline()
    models, fitted = fit.full, fit.conformal
    app = PredictionApp(models, fit.train, LABELS, test=fit.test, calibrated=fitted)
    if app.benchmark is None:
        raise ValueError("Benchmark evidence is missing or stale. Run python -m source.analysis.comparison.")
    app.predict_button.click()
    if not app._recent_trends or not app.chart.value:
        raise RuntimeError("Could not prepare the opening Palmer chart")
    path = fit_cache_path()
    sha = os.environ.get("RENDER_GIT_COMMIT")
    if not sha and (git_command := which("git")):
        git = run([git_command, "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False)
        sha = git.stdout.strip() if git.returncode == 0 else "local"
    manifest = provenance(fit, sha or "local")
    manifest["python"] = python_version()
    with TemporaryDirectory(prefix="palmer-cache-", dir=path.resolve().parent) as directory:
        temporary = Path(directory) / path.name
        joblib.dump((models, fitted, app._recent_trends), temporary)
        manifest["cacheSHA256"] = digest(temporary.read_bytes())
        manifest_path = temporary.with_suffix(".manifest.json")
        manifest_path.write_bytes(json_bytes(manifest))
        temporary.replace(path)
        manifest_path.replace(path.with_suffix(".manifest.json"))
    print(f"Prepared {len(models)} benchmark and {len(fitted)} conformal fits and the opening chart.")


if __name__ == "__main__":
    build()
