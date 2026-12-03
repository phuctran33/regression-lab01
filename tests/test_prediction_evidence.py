"""Numerical and state regressions for the notebook evidence panels."""
import csv
from html import unescape
from io import StringIO
import re
from urllib.parse import unquote
from unittest import TestCase
from unittest.mock import patch

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from source import prediction_evidence as ev
from source.analysis.uncertainty import LEVELS
from source.modeling import FEATURES, TARGET, load_penguins, split_penguins
from source.prediction_app import PredictionApp
from source.prediction_figures import number
from source.prediction_figures import trend_plot
from source.training import MODULES, fit_models


class PredictionEvidenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train, cls.test = split_penguins(load_penguins())
        models = fit_models(cls.train)
        cls.app = PredictionApp(models, cls.train, {}, test=cls.test)

    def setUp(self):
        self.app._reset()

    def test_benchmark_evidence_rejects_a_different_experiment(self):
        point = {"OLS": self.app.predictions["full", "OLS"]}
        self.assertIsNotNone(ev.verified_benchmark(self.test, point))
        with patch.object(ev, "experiment_fingerprint", return_value="different experiment"):
            self.assertIsNone(ev.verified_benchmark(self.test, point))

    def test_csv_uses_the_current_fit_and_only_its_intervals(self):
        app = self.app
        for mode in ("conformal", "full"):
            app.protocol.value = mode
            for name in MODULES:
                app.model_picker.value = name
                app.predict_button.click()
                uri = re.search(r'href="data:text/csv;charset=utf-8,([^"]+)"', app.result.value)
                self.assertIsNotNone(uri)
                rows = list(csv.DictReader(StringIO(unquote(unescape(uri[1])).lstrip("\ufeff"))))
                self.assertEqual(len(rows), 1)
                row = rows[0]
                self.assertEqual((row["model"], row["protocol"]), (name, mode))
                for key in FEATURES:
                    self.assertEqual(str(app.defaults[key]), row[key])
                predictor = app.models[name] if mode == "full" else app.calibrated[name].predictor
                point = predictor.predict(pd.DataFrame([app.defaults]))[0]
                self.assertAlmostEqual(float(row["prediction_g"]), point)
                if mode == "conformal":
                    _, low, high = app.calibrated[name].interval(pd.DataFrame([app.defaults]), app.level.value)
                    np.testing.assert_allclose([float(row["lower_g"]), float(row["upper_g"])], [low[0], high[0]])
                    self.assertAlmostEqual(float(row["empirical_coverage"]), app.performance[name, app.level.value]["coverage"])
                elif name == "OLS":
                    self.assertLess(float(row["lower_g"]), float(row["mean_ci_lower_g"]))
                    self.assertGreater(float(row["upper_g"]), float(row["mean_ci_upper_g"]))
                else:
                    self.assertEqual([row[k] for k in ("lower_g", "mean_ci_lower_g", "empirical_coverage")], [""]*3)
        app.controls["flipper_length_mm"].value += 1
        self.assertNotIn("data:text/csv", app.result.value)

    def test_prediction_is_available_before_its_chart_and_an_edit_retires_both(self):
        app = self.app
        wing = app.controls["flipper_length_mm"]
        app._recent_trends.clear()
        wing.value = 196

        def edit_during_render(*args, **kwargs):
            self.assertIn("196.0", unquote(app.result.value))
            self.assertIn("khối lượng dự đoán", app.result.announcement)
            self.assertEqual(app.chart.value, b"")
            self.assertIn("Đang vẽ biểu đồ", app.reading.value)
            wing.value = 198
            return trend_plot(*args, **kwargs)

        with patch("source.prediction_app.trend_plot", side_effect=edit_during_render) as draw:
            app.predict_button.click()
        draw.assert_called_once()
        self.assertNotIn("data:text/csv", app.result.value)
        self.assertEqual(app.chart.value, b"")
        app.predict_button.click()
        self.assertIn("198.0", unquote(app.result.value))
        self.assertIn(f'data-prediction-revision="{app.chart.prediction_revision}"', app.result.value)
        self.assertTrue(app.chart.value)

    def test_failed_chart_keeps_confirmed_prediction_and_csv(self):
        app = self.app
        app._recent_trends.clear()
        with patch("source.prediction_app.trend_plot", side_effect=ValueError("invalid chart")):
            app.predict_button.click()
        self.assertIn("data:text/csv", app.result.value)
        self.assertIn("Chưa vẽ được biểu đồ", app.reading.value)
        self.assertEqual(app.chart.value, b"")

    def test_inspector_tracks_test_ids_and_calibration_rank_in_both_layouts(self):
        app = self.app
        app.model_picker.value = "M2"
        app.level.value = .9
        app.predict_button.click()
        app.section.value = "verify"
        inspection = app.chart.inspection
        expected = ev.test_rows(self.test, app.predictions["conformal", "M2"], app.calibrated["M2"].radii[.9])
        for (idx, row), (title, detail), reading in zip(
                expected.iterrows(), inspection["labels"], inspection["observations"], strict=True):
            self.assertEqual(reading["heading"], f"ID {idx} · {row.species}")
            self.assertEqual(reading["status"], "Trong khoảng" if row.inside else "Ngoài khoảng")
            values = dict(reading["values"])
            for key, value in (("Thực tế", row.actual), ("Dự đoán", row.pred), ("Cận dưới", row.low),
                               ("Cận trên", row.high), ("Sai số tuyệt đối", abs(row.residual)), ("Phần dư", row.residual)):
                self.assertEqual(values[key], number(value) + " g")
            self.assertEqual(title, f"M2 · ID {idx} · {row.species}")
            self.assertIn(number(row.actual), detail)
            self.assertIn(number(row.low), detail)
            self.assertIn("Trong khoảng" if row.inside else "Ngoài khoảng", detail)
        for layout in ("wide", "compact"):
            positions = np.asarray(inspection[layout])
            self.assertEqual(positions.shape, (69, 2))
            self.assertTrue(((0 <= positions) & (positions <= 1)).all())
        app.section.value = "method"
        self.assertEqual(app.chart.inspection["selected"], 50)
        self.assertIn("hạng 51/55", app.chart.inspection["labels"][50][0])

    def test_intervals_and_coverage_width_match_the_calibrated_predictors(self):
        app = self.app
        point = pd.DataFrame([app.defaults])
        for level in LEVELS:
            compared = ev.comparison_rows(app.calibrated, app.performance, point, level)
            self.assertEqual(list(compared.index), list(MODULES))
            for name, fitted in app.calibrated.items():
                pred, low, high = fitted.interval(point, level)
                row = compared.loc[name]
                np.testing.assert_allclose([row.pred, row.low, row.high, row.width],
                                           [pred[0], low[0], high[0], high[0]-low[0]])
                sorted_rows = ev.test_rows(self.test, app.predictions["conformal", name], fitted.radii[level])
                pred, low, high = fitted.interval(self.test[FEATURES], level)
                self.assertEqual(set(sorted_rows.index), set(self.test.index))
                self.assertTrue(sorted_rows.pred.is_monotonic_increasing)
                original_order = sorted_rows.loc[self.test.index]
                np.testing.assert_allclose(original_order.pred, pred)
                np.testing.assert_allclose(original_order.low, low)
                np.testing.assert_allclose(original_order.high, high)
                np.testing.assert_array_equal(original_order.inside, (low <= self.test[TARGET]) & (self.test[TARGET] <= high))
                self.assertAlmostEqual(row.coverage, sorted_rows.inside.mean())
                self.assertAlmostEqual(row.mae, sorted_rows.residual.abs().mean())
        edge = ev.test_rows(pd.DataFrame({TARGET:[90., 110., 110.1]}), [100.]*3, 10.)
        self.assertEqual(edge.inside.tolist(), [True, True, False])

    def test_coverage_inspector_opens_on_the_active_model_and_target(self):
        app = self.app
        app.section.value = "verify"
        app.reliability.value = "width"
        for name in app.calibrated:
            app.model_picker.value = name
            for level in LEVELS:
                app.level.value = level
                inspection = app.chart.inspection
                labels = inspection["labels"]
                self.assertEqual(len(labels), 2 * len(app.calibrated))
                selected = inspection["selected"]
                title, detail = labels[selected]
                self.assertEqual(title, f"{name} · mục tiêu {level:.0%}")
                info = app.performance[name, level]
                self.assertIn(f"Rộng {number(info['width_g'])} g", detail)
                self.assertIn(f"Ngoài {info['outside']}/{len(app.test)}", detail)
                for layout in ("wide", "compact"):
                    self.assertTrue(all(0 < coord < 1 for coord in inspection[layout][selected]))

    def test_trend_uses_the_active_training_sample_and_preserves_predictions(self):
        app = self.app
        app.controls["species"].value = "Gentoo"
        feature = "flipper_length_mm"
        for mode, support in (("conformal", app.proper), ("full", app.train)):
            app.protocol.value = mode
            app.predict_button.click()
            species_values = support.loc[support.species.eq("Gentoo"), feature].dropna()
            all_values = support[feature].dropna()
            self.assertIn(f"Gentoo ({species_values.min():g}–{species_values.max():g} mm)", app.caption.value)
            training = "tập huấn luyện riêng của mô hình" if mode == "conformal" else "toàn bộ tập huấn luyện"
            self.assertIn(f"{training} ({len(support)} cá thể) là {all_values.min():g}–{all_values.max():g} mm",
                          app.caption.value)
            self.assertIn("giữ cố định các đầu vào còn lại", app.caption.value)
            self.assertIn(f"quan sát {species_values.min():g}–{species_values.max():g} mm", app.support_note.value)
            self.assertIn("197 mm", app.support_note.value)
            self.assertIn("tập huấn luyện riêng" if mode == "conformal" else "toàn bộ tập huấn luyện",
                          app.support_note.value)
            limits = app.controls[feature]
            scenarios = np.linspace(limits.min, limits.max, 100)
            points = pd.DataFrame([{**app.defaults, "species": "Gentoo", feature: x} for x in scenarios])
            model = app.models["OLS"] if mode == "full" else app.calibrated["OLS"].predictor
            estimates = model.predict(points)
            marks = app.chart.inspection["labels"][1:1+len(scenarios)]
            for (title, detail), x, prediction in zip(marks, scenarios, estimates, strict=True):
                self.assertEqual(title, f"OLS · {number(x)} mm")
                self.assertIn(f"Dự đoán {number(prediction)} g", detail)
                self.assertEqual("Ngoài khoảng" in detail, not species_values.min() <= x <= species_values.max())
            observed_ids = {int(title.split(" · ")[1].split()[-1]) for title, _ in app.chart.inspection["labels"]
                            if title.startswith("Train · ID ")}
            self.assertEqual(observed_ids, set(all_values.index))

    def test_range_warning_matches_the_result_announcement_and_csv(self):
        app = self.app
        app._reset()
        self.addCleanup(app._reset)
        wing = app.controls["flipper_length_mm"]
        bill = app.controls["bill_length_mm"]
        app.controls["species"].value = "Gentoo"
        wing.value = 197
        app._render()
        warning = app.result.support
        self.assertIn("Cánh bơi 197 mm nằm ngoài khoảng quan sát của Gentoo", warning["summary"])
        self.assertIn("203–230 mm", warning["summary"])
        self.assertIn(warning["summary"], app.result.announcement)
        uri = re.search(r'href="data:text/csv;charset=utf-8,([^"]+)"', app.result.value)
        row, = csv.DictReader(StringIO(unquote(uri[1]).lstrip("\ufeff")))
        self.assertIn(warning["summary"], row["warning"])
        self.assertFalse(app.predict_button.disabled)
        bill.value = 37
        self.assertEqual(set(app.result.support["fields"]), {"flipper_length_mm", "bill_length_mm"})
        bill.valid = False
        self.assertTrue(app.predict_button.disabled)
        self.assertEqual(set(app.result.support["fields"]), {"flipper_length_mm"})
        app._reset()
        self.assertEqual(app.result.support, {})
        self.assertNotIn("ngoài khoảng quan sát", app.result.announcement)

    def test_species_disclosure_counts_held_out_rows_at_each_target(self):
        app = self.app
        app.section.value = "verify"
        app.model_picker.value = "M2"
        for level in LEVELS:
            app.level.value = level
            fold = re.search(r"<details><summary>Theo loài</summary>(.*?)</details>", app.caption.value)[1]
            _, lo, hi = app.calibrated["M2"].interval(self.test[FEATURES], level)
            inside = self.test[TARGET].between(lo, hi)
            for species, group in inside.groupby(self.test.species):
                label = "Adélie" if species == "Adelie" else species
                self.assertIn(f"<td>{label}</td><td>{group.sum()}/{len(group)}</td>", fold)

    def test_preset_reset_and_navigation_cannot_refit_or_show_stale_data(self):
        app = self.app
        with patch.object(Pipeline, "fit", side_effect=AssertionError("Refit from UI")):
            app.model_picker.value = "M2"
            app.level.value = .9
            for label, idx in app.presets.items():
                app.preset.value = label
                self.assertIn(idx, self.train.index)
                self.assertNotIn(idx, self.test.index)
                self.assertEqual({k:c.value for k,c in app.controls.items()}, self.train.loc[idx, FEATURES].to_dict())
                self.assertFalse(app.rendered)
                self.assertFalse(app.chart.value)
                self.assertNotIn("pg-answer", app.result.value)
            app.predict_button.click()
            expected = (app.model_picker.value, app.level.value, app.protocol.value, app.preset.value)
            for section in ("compare", "verify", "method", "predict"):
                app.section.value = section
                self.assertTrue(app.rendered)
                self.assertTrue(app.chart.value.startswith(b"\x89PNG"))
                self.assertEqual(expected, (app.model_picker.value, app.level.value, app.protocol.value, app.preset.value))
            app.controls["bill_length_mm"].valid = False
            self.assertTrue(app.predict_button.disabled)
            app._reset()
            self.assertEqual({k:c.value for k,c in app.controls.items()}, app.defaults)
            self.assertTrue(all(app.controls[k].valid for k in app.numeric_features))
            self.assertEqual((app.section.value,app.view.value,app.protocol.value,app.level.value,app.preset.index),
                             ("predict","trend","conformal",.95,0))
            self.assertIn("2.935,5", app.result.announcement)
            self.assertEqual(app.support_note.value, "")

    def test_actual_errors_and_calibration_notes_follow_the_active_fit(self):
        app = self.app
        app.model_picker.value = "M2"
        for mode, predictor in [("full", app.models["M2"]), ("conformal", app.calibrated["M2"].predictor)]:
            app.protocol.value = mode
            app.predict_button.click()
            app.view.value = "actual"
            expected = predictor.predict(self.test[FEATURES])
            np.testing.assert_allclose(app.predictions[mode, "M2"], expected)
            absolute = np.abs(self.test[TARGET] - expected)
            for text in [str(absolute.idxmax()), number(absolute.max()), number(absolute.mean())]:
                self.assertIn(text, app.chart.description)
        app.section.value = "method"
        for level,k in ((.9,51),(.95,54)):
            app.level.value = level
            app.predict_button.click()
            self.assertIn(f"hạng {k}/55",app.chart.description)
            self.assertAlmostEqual(sorted(app.calibration_scores["M2"])[k-1], app.calibrated["M2"].radii[level])
        app.section.value = "verify"
        app.reliability.value = "width"
        self.assertIn("7 và 1", app.chart.description)
        app.section.value = "compare"
        app.protocol.value = "full"
        app.predict_button.click()
        self.assertIn("4/4", app.chart.description)
        self.assertIn("Nested CV",app.caption.value)
        self.assertIsNone(ev.verified_benchmark(self.test.iloc[::-1], {"OLS":app.predictions["full","OLS"]}))

    def test_population_charts_follow_the_fit_even_with_an_unfinished_specimen(self):
        app = self.app
        app.protocol.value = "full"
        app.section.value = "compare"
        chart = bytes(app.chart.value)
        self.assertTrue(chart.startswith(b"\x89PNG"))
        self.assertIn("4/4", app.chart.description)
        app.controls["bill_length_mm"].valid = False
        app.model_picker.value = "M2"
        self.assertEqual(chart, bytes(app.chart.value))
        self.assertIn("Nested CV", app.caption.value)
        self.assertNotIn("data:text/csv", app.result.value)
        app.section.value = "verify"
        self.assertEqual(app.chart.value, b"")
        self.assertEqual(app.switch_mode.layout.display, "")
        app.switch_mode.click()
        app.level.value = .90
        self.assertIn("62/69 trong khoảng · 7 ngoài khoảng", app.reading.value)
        app.level.value = .95
        self.assertIn("68/69 trong khoảng · 1 ngoài khoảng", app.reading.value)
        self.assertTrue(app.predict_button.disabled)
        self.assertFalse(app.rendered)

    def test_decimal_edit_reaches_the_actual_predictor_and_export(self):
        app = self.app
        app.controls["bill_length_mm"].value = 44.7
        app.predict_button.click()
        uri = re.search(r'href="data:text/csv;charset=utf-8,([^"]+)"', app.result.value)
        row, = csv.DictReader(StringIO(unquote(unescape(uri[1])).lstrip("\ufeff")))
        frame = pd.DataFrame([{**app.defaults, "bill_length_mm": 44.7}])
        point, lower, upper = app.calibrated["OLS"].interval(frame, .95)
        self.assertEqual(float(row["bill_length_mm"]), 44.7)
        np.testing.assert_allclose([float(row[k]) for k in ("prediction_g","lower_g","upper_g")],
                                   [point[0], lower[0], upper[0]])
