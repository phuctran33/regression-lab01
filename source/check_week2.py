"""Check the shared data protocol, model commands, tests and notebook."""

from argparse import ArgumentParser
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

from .analysis.uncertainty import proper_calibration_split
from .modeling import FEATURES, ROOT, SEED, TARGET, load_penguins, split_penguins
from .training import MODULES


def command(args, *, cwd=ROOT, input_text=None, timeout=240):
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg')
    result = subprocess.run([sys.executable, '-B', *args], cwd=cwd, env=env, input=input_text,
                            capture_output=True, text=True, encoding='utf-8', timeout=timeout)
    if result.returncode:
        raise RuntimeError((result.stdout + '\n' + result.stderr)[-4500:])
    return result.stdout + result.stderr


def notebook_errors(notebook):
    """Include widget-held exceptions: Output widgets can suppress cell errors."""
    failures = [out for cell in notebook.cells for out in cell.get('outputs', [])
                if out.get('output_type') == 'error']

    def inspect(value):
        if isinstance(value, dict):
            if value.get('output_type') == 'error':
                failures.append(value)
            for child in value.values():
                inspect(child)
        elif isinstance(value, list):
            for child in value:
                inspect(child)

    inspect(notebook.metadata.get('widgets', {}))
    return failures


def execute_notebook():
    import nbformat
    from nbclient import NotebookClient
    temporary = Path(tempfile.mkdtemp(prefix='lab01-week2-notebook-'))
    for folder in ('source', 'data'):
        shutil.copytree(ROOT / folder, temporary / folder,
                        ignore=shutil.ignore_patterns('__pycache__', '.ipynb_checkpoints'))
    (temporary / 'report').mkdir()
    shutil.copy2(ROOT / 'report/comparison.json', temporary / 'report/comparison.json')
    kernel_name = 'lab01-week2-check'
    kernel_dir = temporary / 'jupyter/kernels' / kernel_name
    kernel_dir.mkdir(parents=True)
    (kernel_dir / 'kernel.json').write_text(json.dumps({
        'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
        'display_name': 'Lab01 week2 check', 'language': 'python',
    }), encoding='utf-8')
    for name, folder in (('JUPYTER_PATH', 'jupyter'), ('IPYTHONDIR', 'ipython'), ('JUPYTER_RUNTIME_DIR', 'runtime')):
        os.environ[name] = str(temporary / folder)
    notebook = nbformat.read(temporary / 'source/lab01.ipynb', as_version=4)
    notebook.cells.append(nbformat.v4.new_code_cell('''
import json
from source.prediction_figures import number

assert prediction_app.benchmark is not None
assert set(prediction_app.calibrated) == set(models)
recorded_selection = benchmark["feature_selection"]["conformal"]
assert list(calibrated["OLS"].selection.features) == recorded_selection["features"]
np.testing.assert_allclose([score for _, score in calibrated["OLS"].selection.candidates],
                           [row["mae_g"] for row in recorded_selection["candidates"]], rtol=0, atol=1e-8)
assert [period["year"] for period in benchmark["temporal_validation"]] == [2008, 2009]
inputs = pd.DataFrame([{feature: control.value for feature, control in prediction_app.controls.items()}])
for name, pipeline in models.items():
    prediction_app.model_picker.value = name
    prediction_app.protocol.value = "full"
    prediction_app.predict_button.click()
    expected = pipeline.predict(inputs)[0]
    assert np.isfinite(expected) and number(expected) in prediction_app.result.value
    assert bytes(prediction_app.chart.value).startswith(b"\\x89PNG")
    prediction_app.protocol.value = "conformal"
    for level in (0.90, 0.95):
        prediction_app.level.value = level
        prediction_app.predict_button.click()
        result = calibrated[name].interval(inputs, level)
        assert all(number(value[0]) in prediction_app.result.value for value in result)
        assert bytes(prediction_app.chart.value).startswith(b"\\x89PNG")
print("CHECK_MODELS=" + json.dumps(list(models)))
'''))
    NotebookClient(notebook, timeout=240, kernel_name=kernel_name,
                   resources={'metadata': {'path': str(temporary / 'source')}}).execute()
    outputs = [out for cell in notebook.cells for out in cell.get('outputs', [])]
    failures = notebook_errors(notebook)
    if failures:
        raise RuntimeError(str(failures))
    eda = next(cell for cell in notebook.cells if cell.id == 'eda-statistics')
    if not any('image/png' in output.get('data', {}) for output in eda.outputs):
        raise RuntimeError('The notebook did not render its LOWESS figure.')
    names = None
    for output in outputs:
        if output.get('output_type') == 'stream':
            for line in output.get('text', '').splitlines():
                if line.startswith('CHECK_MODELS='):
                    names = json.loads(line.partition('=')[2])
    nbformat.write(notebook, temporary / 'executed.ipynb')
    return names, temporary / 'executed.ipynb'


def run_checks(output_dir=None, *, notebook=False):
    rows = []

    def check(name, owner, operation):
        try:
            detail = operation()
            rows.append({'check': name, 'owner': owner, 'status': 'PASS', 'detail': str(detail)})
        except Exception as error:
            rows.append({'check': name, 'owner': owner, 'status': 'FAIL',
                         'detail': f'{type(error).__name__}: {error}'})

    def data_protocol():
        data = load_penguins()
        train, test = split_penguins(data)
        proper, calibration = proper_calibration_split(train)
        assert (len(data), data[TARGET].count()) == (344, 342)
        assert (len(train), len(test), len(proper), len(calibration)) == (273, 69, 218, 55)
        assert data.index.is_unique and train.index.intersection(test.index).empty
        assert proper.index.intersection(calibration.index).empty
        assert set(proper.index) | set(calibration.index) == set(train.index)
        assert FEATURES == ['flipper_length_mm', 'bill_length_mm', 'bill_depth_mm', 'species', 'sex']
        return f'5 shared inputs, 273 train (218 proper + 55 calibration), 69 test, seed {SEED}'

    def requirements():
        for line in (ROOT / 'requirements.txt').read_text(encoding='utf-8').splitlines():
            if '==' in line and not line.strip().startswith('#'):
                name, version = line.strip().split('==')
                actual = importlib.metadata.version(name)
                if actual != version:
                    raise ValueError(f'{name}: expected {version}, installed {actual}')
        return 'All pinned requirements match installed versions.'

    check('shared_data_protocol', 'Nhóm', data_protocol)
    check('requirements_versions', 'Nhóm', requirements)
    for name, owner in (('ols', 'Nhóm'), ('m1', 'Khiêm'), ('m2', 'Hy'), ('m3', 'Hưng'), ('m4', 'Phúc')):
        check(f'{name}_cli', owner, lambda name=name: command(['-m', 'source.models.' + name]).strip())
    check('unit_suite', 'Khiêm / chủ module', lambda: command(['-m', 'unittest', 'discover', '-s', 'tests', '-v']).strip() or 'Unittest suite passed; details on stderr.')

    def compare_ols():
        from .ridge_evaluation import build_ols_reference
        from .models import ols

        import numpy as np
        train, test = split_penguins(load_penguins())
        shared = ols.build_model().fit(train[FEATURES], train[TARGET])
        reference = build_ols_reference().fit(train[FEATURES], train[TARGET])
        np.testing.assert_allclose(shared.predict(test[FEATURES]), reference.predict(test[FEATURES]),
                                   rtol=0, atol=1e-8)
        return 'Shared OLS matches the M1 comparison baseline on all 69 test rows.'

    check('shared_ols_baseline', 'Hưng / Khiêm', compare_ols)
    if notebook:
        state = {}

        def notebook_check():
            names, path = execute_notebook()
            state['models'] = names or []
            return f'Executed notebook and checked prediction widgets for {", ".join(names)}; output={path}'

        check('notebook_and_prediction_app', 'Nhóm', notebook_check)

        def full_app():
            names = set(state.get('models', []))
            if names != set(MODULES):
                raise ValueError(f'Unexpected app choices: {sorted(names)}')
            return 'All 5 real models available.'

        check('five_real_models_in_app', 'Hưng / Phúc', full_app)
    table = pd.DataFrame(rows)
    for row in rows:
        print(f"{row['status']:4} | {row['check']} | {row['owner']}")
        print('    ' + row['detail'])
    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / 'check-results.csv'
        table.to_csv(path, index=False, encoding='utf-8-sig')
        print('Check details:', path.resolve())
    return int((table.status == 'FAIL').any())


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, help='Optionally save check-results.csv; otherwise print results only.')
    parser.add_argument('--notebook', action='store_true')
    args = parser.parse_args()
    return run_checks(args.output_dir, notebook=args.notebook)


if __name__ == '__main__':
    raise SystemExit(main())
