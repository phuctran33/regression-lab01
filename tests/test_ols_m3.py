import unittest
from unittest.mock import patch

import numpy as np
from scipy.interpolate import make_smoothing_spline
from sklearn.base import clone
from sklearn.exceptions import ConvergenceWarning, NotFittedError

from source.modeling import CATEGORICAL, FEATURES, TARGET, load_penguins, split_penguins
from source.models import m3, ols
from source.training import fitting_procedure


class RegressionTests(unittest.TestCase):
    def test_repeated_measurements_and_natural_boundary(self):
        knots = np.arange(6, dtype=float)
        means = np.array([0, 2, 1, 3, 1, 4], dtype=float)
        counts = np.array([1, 3, 1, 2, 1, 4])
        x = np.repeat(knots, counts)[::-1]
        y = np.repeat(means, counts)[::-1] + np.linspace(-1, 1, counts.sum())
        grouped_means = [y[x == knot].mean() for knot in knots]
        expected = make_smoothing_spline(knots, grouped_means, w=counts, lam=0.1)

        model = m3.AdditiveSmoothingSpline(smooth_indices=(0,), lam=0.1).fit(x[:, None], y)
        grid = np.linspace(knots[0], knots[-1], 25)
        np.testing.assert_allclose(model.predict(grid[:, None]), expected(grid), atol=1e-10)
        np.testing.assert_allclose(model.splines_[0](knots[[0, -1]], nu=2), 0, atol=1e-10)

        tails = np.array([-2, -1, 0, 5, 6, 7])[:, None]
        predictions = model.predict(tails).reshape(2, 3)
        np.testing.assert_allclose(np.diff(predictions, n=2, axis=1), 0, atol=1e-10)

    def test_shared_pipeline_fits_on_train_and_predicts_holdout(self):
        train, test = split_penguins(load_penguins())
        numeric_features = [feature for feature in FEATURES if feature not in CATEGORICAL]
        expected_means = train[numeric_features].fillna(train[numeric_features].median()).mean()

        for module in (ols, m3):
            with self.subTest(model=module.NAME):
                model = module.build_model().fit(train[FEATURES], train[TARGET])
                preprocessor = model.named_steps["preprocess"]
                scaler = preprocessor.named_transformers_["numeric"].named_steps["scaler"]
                np.testing.assert_allclose(scaler.mean_, expected_means)
                predictions = model.predict(test[FEATURES])
                self.assertEqual(predictions.shape, (len(test),))
                self.assertTrue(np.isfinite(predictions).all())

                if module is m3:
                    regression = model.named_steps["regression"]
                    self.assertIsNotNone(m3.ESTIMATOR)
                    self.assertTrue(regression.converged_)
                    self.assertLessEqual(regression.max_change_, regression.tol)
                    x_train = preprocessor.transform(train[FEATURES])
                    residual = train[TARGET].to_numpy() - regression.predict(x_train)
                    linear_design = x_train[:, regression.linear_indices_]
                    np.testing.assert_allclose(linear_design.T @ residual, 0, atol=1e-8)
                    for index, spline, center in zip(
                        regression.smooth_indices_, regression.splines_, regression.centers_, strict=True
                    ):
                        self.assertAlmostEqual((spline(x_train[:, index]) - center).mean(), 0)


class SmoothingSplineSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        train, _ = split_penguins(load_penguins())
        cls.X, cls.y = train[FEATURES], train[TARGET]

    def test_fold_failure_is_ineligible_and_is_never_scored(self):
        search = clone(fitting_procedure("M3")).set_params(
            lambdas=(0.1, 100.0), estimator__regression__max_iter=100,
        ).fit(self.X, self.y)
        failed, valid = search.candidates_
        self.assertIsNone(failed["mean_mae_g"])
        self.assertTrue(all(fold["mae_g"] is None for fold in failed["folds"]))
        self.assertNotIn("refit", failed)
        self.assertTrue(all(fold["mae_g"] is not None for fold in valid["folds"]))
        self.assertEqual(search.best_params_, {"regression__lam": 100.0})
        self.assertTrue(search.named_steps["regression"].converged_)

    def test_failed_best_refit_uses_next_eligible_candidate(self):
        search = fitting_procedure("M3").set_params(lambdas=(100.0, 300.0))
        original = search._fit_at

        def fail_first_refit(lam, X, y):
            fitted, spline = original(lam, X, y)
            if lam == 100 and len(X) == len(self.X):
                spline.converged_ = False
            return fitted, spline

        with patch.object(search, "_fit_at", side_effect=fail_first_refit):
            search.fit(self.X, self.y)
        first, second = search.candidates_
        self.assertLess(first["mean_mae_g"], second["mean_mae_g"])
        self.assertFalse(first["refit"]["converged"])
        self.assertTrue(second["refit"]["converged"])
        self.assertEqual(search.best_params_, {"regression__lam": 300.0})

    def test_no_eligible_candidate_raises_and_does_not_publish_a_fit(self):
        search = fitting_procedure("M3").set_params(lambdas=(100.0,))
        search.fit(self.X, self.y)
        search.set_params(estimator__regression__max_iter=1)
        with self.assertWarns(ConvergenceWarning):
            search.estimator.fit(self.X, self.y)
        with self.assertRaisesRegex(RuntimeError, "No M3 lambda converged"):
            search.fit(self.X, self.y)
        with self.assertRaises(NotFittedError):
            search.predict(self.X)
