from pathlib import Path
from warnings import catch_warnings, simplefilter

import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.validation import check_is_fitted

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
TARGET = "body_mass_g"
NUMERIC = ["flipper_length_mm", "bill_length_mm", "bill_depth_mm"]
CATEGORIES = ["species", "sex"]
FEATURES = [*NUMERIC, *CATEGORIES]
CATEGORICAL = (*CATEGORIES, "island")
CV_SCORING = {
    "MAE (g)": "neg_mean_absolute_error",
    "MSE (g²)": "neg_mean_squared_error",
    "RMSE (g)": "neg_root_mean_squared_error",
    "R²": "r2",
}


def load_penguins():
    return pd.read_csv(ROOT / "data/penguins.csv")


def split_penguins(penguins):
    labeled = penguins.dropna(subset=[TARGET])
    if not labeled.index.is_unique:
        raise ValueError("Labeled rows must have unique IDs.")
    return train_test_split(labeled, test_size=0.20, random_state=SEED)


def cv_splitter():
    return KFold(n_splits=5, shuffle=True, random_state=SEED)


class PipelineSearchCV(GridSearchCV):
    @property
    def named_steps(self):
        check_is_fitted(self, "best_estimator_")
        return self.best_estimator_.named_steps


def grid_search(pipeline, grid):
    return PipelineSearchCV(pipeline, grid, scoring=CV_SCORING["MAE (g)"],
                            cv=cv_splitter(), error_score="raise")


def fit_fixed(pipeline, X, y):
    """Refit a fixed configuration and fail on a convergence warning."""
    with catch_warnings():
        simplefilter("error", ConvergenceWarning)
        return clone(pipeline).fit(X, y)


def make_pipeline(estimator=None, *, features=None):
    features = FEATURES if features is None else features
    numeric_features = [feature for feature in features if feature not in CATEGORICAL]
    categorical_features = [feature for feature in features if feature in CATEGORICAL]

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(drop="first", handle_unknown="ignore")),
    ])
    preprocessor = ColumnTransformer(
        [
            ("numeric", numeric_pipeline, numeric_features),
            ("categorical", categorical_pipeline, categorical_features),
        ],
        verbose_feature_names_out=False,
    )
    return Pipeline([
        ("preprocess", preprocessor),
        ("regression", LinearRegression() if estimator is None else clone(estimator)),
    ])


def regression_metrics(y_true, y_pred):
    return {
        "MAE (g)": mean_absolute_error(y_true, y_pred),
        "MSE (g²)": mean_squared_error(y_true, y_pred),
        "RMSE (g)": root_mean_squared_error(y_true, y_pred),
        "R²": r2_score(y_true, y_pred),
    }


def run_model(name):
    from .training import fitting_procedure, selected_parameters

    train, test = split_penguins(load_penguins())
    model = fitting_procedure(name).fit(train[FEATURES], train[TARGET])
    predicted = model.predict(test[FEATURES])

    estimator_name = type(model.named_steps["regression"]).__name__
    print(f"{name} | {estimator_name}")
    if parameters := selected_parameters(model):
        print("Cấu hình từ CV trên train", parameters)
    for metric, value in regression_metrics(test[TARGET], predicted).items():
        print(f"{metric}  {value:.3f}")
