"""Run the notebook prediction interface locally or behind a cloud HTTPS proxy."""
import argparse
import hashlib
import json
import os
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory

import nbformat
from voila.app import Voila

ROOT = Path(__file__).resolve().parents[1]
PRESENTATION_CELLS = ("imports-and-data", "split-and-explore", "fit-models", "prediction-interface")


def presentation_notebook(*, cache=None, recovery_version=""):
    notebook = nbformat.read(ROOT / "source/lab01.ipynb", as_version=4)
    cells = {c.id: c for c in notebook.cells}
    setup = nbformat.v4.new_code_cell(f"import os\nos.chdir({str(ROOT)!r})")
    notebook.cells = [setup]
    for cell_id in PRESENTATION_CELLS:
        cell = cells[cell_id]
        cell.outputs = []
        cell.execution_count = None
        if cache is not None:
            if cell_id == "imports-and-data":
                cell.source = cell.source.replace("import matplotlib.pyplot as plt\n", "")
            elif cell_id == "fit-models":
                cell.source = (f"import joblib\nmodels, calibrated, *prepared = joblib.load({str(cache)!r})\n"
                               "opening_trends = prepared[0] if prepared else None")
            elif cell_id == "prediction-interface":
                cell.source = cell.source.replace(
                    "test=test_data)", "test=test_data, calibrated=calibrated, "
                    f"opening_trends=opening_trends, recovery_version={recovery_version!r})")
        if cell_id != "prediction-interface":
            cell.source = "%%capture\n" + cell.source
        notebook.cells.append(cell)
    notebook.metadata.kernelspec = dict(name="python3", display_name="Python 3", language="python")
    notebook.metadata.palmer_preview = b64encode((ROOT / "source/ui/wildlife/arrival.webp").read_bytes()).decode("ascii")
    notebook.metadata.pop("widgets", None)
    return notebook


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--cloud", action="store_true")
    mode, args = parser.parse_known_args()
    app = Voila
    launch = {}
    address = "127.0.0.1"
    cache = None
    recovery_version = ""
    if mode.cloud:
        from .presentation_server import CloudPresentation, cloud_config

        app = CloudPresentation
        launch["config"] = cloud_config()
        address = "0.0.0.0"
        try:
            port = int(os.environ.get("PORT", "10000"))
        except ValueError:
            parser.error("PORT must be a number between 1 and 65535")
        if not 1 <= port <= 65535:
            parser.error("PORT must be between 1 and 65535")
        args = [f"--port={port}", "--Voila.port_retries=0", "--no-browser", *args]
        candidate = Path(os.environ.get("PALMER_FIT_CACHE", ROOT / ".palmer-fits.joblib")).resolve()
        if candidate.is_file():
            cache = candidate
            cache_hash = hashlib.sha256(cache.read_bytes()).hexdigest()
            manifest = cache.with_suffix(".manifest.json")
            if manifest.is_file():
                try:
                    info = json.loads(manifest.read_text(encoding="utf-8"))
                    if not isinstance(info, dict) or info.get("cacheSHA256") != cache_hash:
                        raise ValueError
                except ValueError:
                    parser.error("The Palmer model cache does not match its manifest. Rebuild the cache.")
            os.environ["PALMER_CACHE_SHA256"] = cache_hash
            recovery_version = "1:" + os.environ.get("RENDER_GIT_COMMIT", "local") + ":" + cache_hash
        elif "RENDER" in os.environ:
            parser.error("Build the Palmer model cache before starting on Render")
    with TemporaryDirectory(prefix="palmer-presentation-") as directory:
        path = Path(directory) / "Palmer Penguins.ipynb"
        nbformat.write(presentation_notebook(cache=cache, recovery_version=recovery_version), path)
        paths = [str(ROOT / "source/ui"), os.environ.get("JUPYTER_PATH", "")]
        os.environ["JUPYTER_PATH"] = os.pathsep.join(filter(None, paths))
        app.launch_instance(argv=[str(path), "--template=palmer", f"--Voila.ip={address}", *args], **launch)


if __name__ == "__main__":
    main()
