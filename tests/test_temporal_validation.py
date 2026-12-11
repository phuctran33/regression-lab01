import unittest
from unittest.mock import patch

from source.analysis.comparison import temporal_validation
from source.analysis.uncertainty import fit_calibrated
from source.modeling import TARGET, load_penguins
from source.training import fit_models


class TemporalValidationTests(unittest.TestCase):
    def test_later_years_are_scored_after_training_and_calibration_on_earlier_rows(self):
        data = load_penguins()
        train_calls, calibration_calls = [], []

        def fit_ols(train, *, features):
            train_calls.append(train.index.tolist())
            return fit_models(train, ["OLS"], features=features)

        def calibrate_ols(proper, calibration):
            calibration_calls.append((proper.index.tolist(), calibration.index.tolist()))
            return fit_calibrated(proper, calibration, ["OLS"])

        with (patch("source.analysis.comparison.fit_models", side_effect=fit_ols),
              patch("source.analysis.comparison.fit_calibrated", side_effect=calibrate_ols)):
            rows = temporal_validation(data)
        self.assertEqual([row["year"] for row in rows], [2008, 2009])
        for row, fitted, (proper, calibration) in zip(rows, train_calls, calibration_calls, strict=True):
            ids = row["row_ids"]
            self.assertEqual(ids["train"], fitted)
            self.assertEqual(ids["proper_train"], proper)
            self.assertEqual(ids["calibration"], calibration)
            self.assertFalse(set(proper) & set(calibration))
            self.assertEqual(set(proper) | set(calibration), set(fitted))
            self.assertTrue((data.loc[fitted, "year"] < row["year"]).all())
            expected = data.loc[data["year"].eq(row["year"]), TARGET].dropna()
            self.assertEqual(ids["test"], expected.index.tolist())
            self.assertEqual([interval["n"] for interval in row["conformal_intervals"]], [len(expected)] * 2)
