"""Classical prediction intervals on the fitted OLS design."""
import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS
from statsmodels.tools.tools import add_constant

from .modeling import FEATURES, TARGET


def ols_design(pipeline, rows):
    """Use the fitted sklearn design and retain its column order and row labels."""
    preprocess = pipeline.named_steps["preprocess"]
    design = pd.DataFrame(
        preprocess.transform(rows[FEATURES]),
        index=rows.index,
        columns=preprocess.get_feature_names_out(),
    )
    return add_constant(design, has_constant="add")


def fit_ols_inference(pipeline, train):
    result = OLS(train[TARGET], ols_design(pipeline, train), missing="raise").fit()
    expected = pipeline.predict(train[FEATURES])
    np.testing.assert_allclose(result.fittedvalues, expected, rtol=0, atol=1e-8)
    return result, float(np.abs(result.fittedvalues - expected).max())


def ols_prediction_intervals(pipeline, result, rows):
    """Return the classical OLS 95% mean and individual intervals for raw inputs."""
    return result.get_prediction(ols_design(pipeline, rows)).summary_frame(alpha=0.05)
