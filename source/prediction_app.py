"""Notebook interface for exploring individual predictions and held-out errors."""
from base64 import b64encode
from html import escape
import csv
import json
from io import StringIO
from urllib.parse import quote
from pathlib import Path
from math import ceil, floor, isfinite

import anywidget
import ipywidgets as widgets
import numpy as np
import pandas as pd
import traitlets

from .analysis.uncertainty import conformal_rank, fit_calibrated, interval_summary, proper_calibration_split
from .ols_intervals import fit_ols_inference, ols_prediction_intervals
from .modeling import CATEGORICAL, FEATURES, NUMERIC, TARGET, regression_metrics
from . import prediction_evidence as evidence
from .prediction_figures import error_plot, number, trend_plot
from .training import MODULES

ASSETS = Path(__file__).with_name("ui")
MODEL_NAMES = {"OLS": "OLS · Tuyến tính", "M1": "M1 · Ridge", "M2": "M2 · Spline cơ sở",
               "M3": "M3 · Spline làm mượt", "M4": "M4 · Huber"}
SEX = {"female": "Cái", "male": "Đực"}
MEASUREMENT_NAMES = {"flipper_length_mm": "Cánh bơi", "bill_length_mm": "Dài mỏ", "bill_depth_mm": "Sâu mỏ"}


def _image_url(filename):
    image = (ASSETS / "wildlife" / filename).read_bytes()
    return "data:image/webp;base64," + b64encode(image).decode("ascii")


class Measurement(anywidget.AnyWidget):
    _esm = ASSETS / "measurement.js"
    _css = "".join(
        f"@font-face{{font-family:{family};font-style:{style};src:url(data:font/woff2;base64,"
        + b64encode((ASSETS / "fonts" / filename).read_bytes()).decode("ascii")
        + ") format('woff2');font-weight:200 900;font-display:swap}"
        for family, style, filename in (("PalmerTitle", "normal", "playfair.woff2"),
                                        ("PalmerTitle", "italic", "playfair-italic.woff2"),
                                        ("PalmerSans", "normal", "source.woff2"))
    ) + "".join((ASSETS / style).read_text(encoding="utf-8") for style in ("panel.css", "wildlife.css"))
    description = traitlets.Unicode().tag(sync=True)
    field = traitlets.Unicode().tag(sync=True)
    min = traitlets.Float().tag(sync=True)
    max = traitlets.Float().tag(sync=True)
    step = traitlets.Float(.1).tag(sync=True)
    value = traitlets.Float().tag(sync=True, echo_update=False)
    reset_count = traitlets.Int().tag(sync=True)
    valid = traitlets.Bool(True).tag(sync=True, echo_update=False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.on_msg(self._receive_edit)

    def _receive_edit(self, _widget, content, _buffers):
        state = content.get("measurement")
        if isinstance(state, dict) and set(state) <= {"value", "valid"}:
            self.set_state(state)


class InputDropdown(widgets.Dropdown):
    # The form applies its own optimistic index. Older packets must not echo over it.
    index = traitlets.Int(None, allow_none=True).tag(sync=True, echo_update=False)


class Anatomy(anywidget.AnyWidget):
    _esm = ASSETS / "anatomy.js"
    svg = traitlets.Unicode((ASSETS / "anatomy.svg").read_text(encoding="utf-8")).tag(sync=True)
    art = traitlets.Dict({
        name: _image_url(name.lower() + ".webp")
        for name in ("Adelie", "Chinstrap", "Gentoo")
    }).tag(sync=True)
    available_species = traitlets.List().tag(sync=True)
    plates = traitlets.Dict(json.loads((ASSETS / "wildlife/collection.json").read_text(encoding="utf-8"))).tag(sync=True)
    portraits = traitlets.Dict({
        name: _image_url(name.lower() + "-detail.webp") for name in ("Adelie", "Chinstrap", "Gentoo")
    }).tag(sync=True)
    species = traitlets.Unicode().tag(sync=True)
    values = traitlets.Dict().tag(sync=True)
    reset_count = traitlets.Int().tag(sync=True)


class FigurePicker(anywidget.AnyWidget):
    _esm = ASSETS / "figure-picker.js"
    fullscreen = traitlets.Bool().tag(sync=True)
    legend = traitlets.Unicode("Biểu đồ").tag(sync=True)
    options = traitlets.List().tag(sync=True)
    value = traitlets.Unicode("trend").tag(sync=True)


class Chart(anywidget.AnyWidget):
    _esm = ASSETS / "chart.js"
    value = traitlets.Bytes().tag(sync=True)
    compact = traitlets.Bytes().tag(sync=True)
    inspection = traitlets.Dict().tag(sync=True)
    description = traitlets.Unicode().tag(sync=True)
    prediction_revision = traitlets.Int().tag(sync=True)
    reset_count = traitlets.Int().tag(sync=True)


class Result(anywidget.AnyWidget):
    _esm = ASSETS / "result.js"
    value = traitlets.Unicode().tag(sync=True)
    announcement = traitlets.Unicode().tag(sync=True)
    applied_inputs = traitlets.Dict().tag(sync=True)
    recovery_version = traitlets.Unicode().tag(sync=True)
    support = traitlets.Dict().tag(sync=True)
    select_ids = traitlets.Dict().tag(sync=True)
    completed = traitlets.Int().tag(sync=True)
    reset_count = traitlets.Int().tag(sync=True)


class PredictionApp:
    def __init__(self, models, train, labels, *, test=None, calibrated=None, opening_trends=None,
                 recovery_version=""):
        self.models = models
        self.train = train
        self.test = test
        self.labels = labels
        self.numeric_features = NUMERIC
        self.ols_inference = fit_ols_inference(models["OLS"], train)[0] if "OLS" in models else None
        self.calibrated = {}
        self.performance = {}
        self.residuals = {}
        self.predictions = {}
        self.calibration_scores = {}
        self.benchmark = None
        self._figure_cache = {}
        self._recent_trends = dict(opening_trends or ())
        self._batch = False
        if test is not None:
            if not test.index.is_unique or not test.index.intersection(train.index).empty:
                raise ValueError("Test rows must be unique and separate from training rows.")
            self.proper, calibration = proper_calibration_split(train)
            self.calibrated = (calibrated if calibrated is not None else
                               fit_calibrated(self.proper, calibration, [n for n in models if n in MODULES]))
            for name, fitted in models.items():
                prediction = fitted.predict(test[FEATURES])
                self.predictions["full", name] = prediction
                self.residuals["full", name] = test[TARGET] - prediction
                self.performance["full", name] = regression_metrics(test[TARGET], prediction)
            for name, fitted in self.calibrated.items():
                self.calibration_scores[name] = np.abs(calibration[TARGET] - fitted.predictor.predict(calibration[FEATURES]))
                point = fitted.predictor.predict(test[FEATURES])
                metrics = regression_metrics(test[TARGET], point)
                for level, radius in fitted.radii.items():
                    self.performance[name, level] = {
                        **metrics, **interval_summary(test[TARGET], point-radius, point+radius),
                    }
                self.predictions["conformal", name] = point
                self.residuals["conformal", name] = test[TARGET] - point
            self.benchmark = evidence.verified_benchmark(test, {n: self.predictions["full", n] for n in models})

        self._revision = 0
        self._rendering = False
        self.rendered = False
        modes = [("Benchmark", "full")]
        if self.calibrated:
            modes.insert(0, ("Khoảng cá thể", "conformal"))
        self.protocol = InputDropdown(options=modes, description="Chế độ")
        self.level = InputDropdown(options=[("90%", .90), ("95%", .95)], value=.95,
                                      description="Mức bao phủ")
        self.fixed_interval = widgets.HTML(
            '<div class="pg-fixed-level"><span>PI cá thể OLS</span><strong>95% cố định</strong></div>'
        )
        self.interval_control = widgets.VBox([self.level, self.fixed_interval]).add_class("pg-interval-control")
        self.model_picker = InputDropdown(description="Mô hình")
        self.feature_picker = widgets.Dropdown(
            options=[(labels.get(f, f), f) for f in FEATURES], description="Biến trên biểu đồ")
        views = [("Xu hướng", "trend")]
        if self.residuals:
            views.extend([("Phần dư", "hist"), ("Sai số theo loài", "box"), ("Thực tế và dự đoán", "actual")])
        self.view = FigurePicker(options=views)
        self.compare = widgets.Checkbox(value=len(models) > 1 and not self.calibrated,
                                        description="Hiện các đường dự đoán", indent=False)
        self.predict_button = widgets.Button(description="Dự đoán").add_class("pg-predict")
        self.result = Result(recovery_version=recovery_version)
        self.chart = Chart().add_class("pg-chart")
        self.caption = Result()
        self.controls = {}
        for feature in FEATURES:
            observed = train[feature].dropna()
            label = labels.get(feature, feature)
            if feature in CATEGORICAL:
                options = [(SEX.get(v, v), v) for v in sorted(observed.unique())]
                control = InputDropdown(description=label, options=options, value=observed.mode().iloc[0])
            else:
                control = Measurement(field=feature, description=label, min=observed.min(), max=observed.max(),
                                      value=observed.median(), step=1 if feature == "year" else .1)
                control.observe(self._input_changed, names="valid")
            self.controls[feature] = control

        self.defaults = {key: c.value for key, c in self.controls.items()}
        self.presets = evidence.demo_rows(train)
        self.preset = InputDropdown(description="Chọn cá thể mẫu", options=["Tùy chỉnh", *self.presets]).add_class("pg-preset")
        self.selectors = (self.preset, self.model_picker, self.protocol, self.level,
                          *(self.controls[k] for k in CATEGORICAL if k in self.controls))
        self.result.select_ids = {control.description: control.model_id for control in self.selectors}
        self.result.on_msg(self._reconcile_inputs)
        self.reset_button = widgets.Button(description="Đặt lại").add_class("pg-reset")
        sections = [("Dự đoán cá thể", "predict")]
        if self.residuals:
            sections.append(("So sánh mô hình", "compare"))
        if self.calibrated:
            sections.extend([("Kiểm chứng khoảng", "verify"), ("Phương pháp", "method")])
        self.section = FigurePicker(fullscreen=True, options=sections, value="predict", legend="Không gian phân tích").add_class("pg-nav")
        self.reliability = FigurePicker(options=[("Cá thể test", "individual"), ("Bao phủ và độ rộng", "width")],
                                        value="individual", legend="Kiểm chứng khoảng")
        header = widgets.HTML(
            '<header class="pg-heading" lang="vi"><svg viewBox="0 0 42 34" aria-hidden="true" fill="none" '
            'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5">'
            '<path d="M3 30c4-5 7-11 10-18C16 5 21 3 26 5c4 1 7 4 8 7l6 3-7 1c-3 2-6 4-9 9l-3 5M9 28c3-4 7-6 10-8"/>'
            '<circle cx="28" cy="10" r="2.2"/><path d="m34 13 5 2"/></svg>'
            '<h2 lang="en">Palmer Penguins</h2></header>')
        mast = widgets.HBox([header, self.section]).add_class("pg-mast")
        self.anatomy = Anatomy(available_species=[value for _, value in self.controls["species"].options])
        self.form = widgets.VBox([
            widgets.VBox([self.preset, widgets.Box([self.controls["species"], self.controls["sex"]])
                          .add_class("pg-pair")]).add_class("pg-identity"),
            widgets.Box([self.controls[f] for f in self.numeric_features]).add_class("pg-calipers"),
        ]).add_class("pg-form")
        settings = widgets.Box([self.model_picker, self.protocol, self.interval_control, self.predict_button,
                                self.reset_button]).add_class("pg-command")
        self.switch_mode = widgets.Button(description="Chuyển sang Khoảng cá thể").add_class("pg-switch")
        self.switch_mode.on_click(lambda _: setattr(self.protocol, "value", "conformal"))
        self.figure_title = widgets.HTML().add_class("pg-chapter")
        self.reading = widgets.HTML().add_class("pg-takeaway")
        introduction = widgets.VBox([self.figure_title, self.reading, self.switch_mode, self.view,
                                     self.reliability, self.feature_picker, self.compare]).add_class("pg-intro")
        self.figure_panel = widgets.VBox([introduction, self.chart, self.caption]).add_class("pg-view")
        self.support_note = Result().add_class("pg-support-note")
        field = widgets.Box([self.anatomy, self.result.add_class("pg-summary"), self.form, settings,
                             self.support_note]).add_class("pg-field")
        self.body = widgets.Box([field, self.figure_panel]).add_class("pg-layout")
        self.glossary = Result(value=(ASSETS / "glossary.html").read_text(encoding="utf-8"))
        shell = widgets.Box([mast, self.body]).add_class("pg-shell")
        self.panel = widgets.VBox([shell, self.glossary],
                                  layout=widgets.Layout(width="100%", max_width="100%", margin="0"))
        self.panel.add_class("penguin-panel")
        self.protocol.observe(self._change_protocol, names="value")
        self._change_protocol()
        for control in (self.level, self.model_picker, *self.controls.values()):
            control.observe(self._input_changed, names="value")
        for control in (self.view, self.compare, self.feature_picker):
            control.observe(self._change_view, names="value")
        self.section.observe(self._change_view, names="value")
        self.reliability.observe(self._change_view, names="value")
        self.preset.observe(self._apply_preset, names="value")
        self.reset_button.on_click(self._reset)
        self.predict_button.on_click(self._render)
        self._change_view()

    def _fill(self, values):
        for key, control in self.controls.items():
            control.value = values[key]
            if key in self.numeric_features:
                control.valid = True
                control.reset_count += 1

    def _apply_preset(self, change):
        if self._batch or change.new not in self.presets:
            return
        self._batch = True
        try:
            self._fill(self.train.loc[self.presets[change.new], FEATURES])
        finally:
            self._batch = False
        self._input_changed()

    def _reset(self, _button=None):
        self._batch = True
        try:
            self.protocol.value = self.protocol.options[0][1]
            self.model_picker.index = 0 if self.model_picker.options else None
            self.level.value = .95
            self.section.value = "predict"
            self.view.value = "trend"
            self.reliability.value = "individual"
            self.feature_picker.index = 0
            self.compare.value = len(self.models) > 1 and not self.calibrated
            self.preset.index = 0
            self._fill(self.defaults)
        finally:
            self._batch = False
        self._input_changed()
        self._change_view()
        self._render()
        for output in (self.result, self.caption, self.glossary, self.anatomy, self.chart):
            output.reset_count += 1

    def _change_protocol(self, _change=None):
        conformal = self.protocol.value == "conformal"
        names = self.calibrated if conformal else self.models
        current = self.model_picker.value
        options = tuple((MODEL_NAMES.get(n, n), n) for n in names)
        was_batched = self._batch
        self._batch = True
        try:
            if self.model_picker.options != options:
                self.model_picker.options = options
                self.model_picker.value = current if current in names else next(iter(names), None)
            self.level.disabled = not conformal
            self.compare.disabled = len(names) < 2
        finally:
            self._batch = was_batched
        self._input_changed(acknowledge=False)
        self._change_view()
        if not self._batch:
            self._acknowledge_inputs()

    def _acknowledge_inputs(self):
        # Native ipywidgets selects expose the display label as their DOM option value.
        values = {choice.description: choice.label for choice in self.selectors}
        values.update({key: self.controls[key].value if self.controls[key].valid else None
                       for key in self.numeric_features})
        self.result.applied_inputs = values

    def _restore_inputs(self, saved):
        if (not isinstance(saved, dict) or not self.result.recovery_version
                or saved.get("version") != self.result.recovery_version):
            return False
        inputs = saved.get("inputs")
        if not isinstance(inputs, dict):
            return False
        selected = {}
        for field in self.numeric_features:
            value, control = inputs.get(field), self.controls[field]
            if (type(value) not in (int, float) or not control.min <= value <= control.max
                    or abs((value - control.min) / control.step - round((value - control.min) / control.step)) > 1e-7):
                return False
            selected[field] = value
        choices = {}
        for control in self.selectors[1:]:
            label = inputs.get(control.description)
            values = {label: value for label, value in control.options}
            if not isinstance(label, str) or label not in values:
                return False
            choices[control] = values[label]
        for key in CATEGORICAL:
            if key in self.controls:
                selected[key] = choices[self.controls[key]]
        self._batch = True
        try:
            for control, value in choices.items():
                control.value = value
            self.preset.index = 0
            self._fill(selected)
        finally:
            self._batch = False
        self._input_changed()
        self._change_view()
        self._render()
        return True

    def _reconcile_inputs(self, _widget, content, _buffers):
        token = content.get("reconcile")
        if not isinstance(token, str):
            return
        # The request is on the shell channel, ordered after edits sent by this client.
        # Restore valid numbers from the kernel. A partial/invalid spelling is local only.
        reset = content.get("reset") is True
        restore = content.get("restore")
        restored = restore is not None and not reset and self._restore_inputs(restore)
        if reset or (restore is not None and not restored):
            self._reset()
        elif not restored:
            self._batch = True
            try:
                for key in self.numeric_features:
                    self.controls[key].valid = True
            finally:
                self._batch = False
            self._input_changed()
        for control in self.selectors:
            control.send_state(["_options_labels", "index"])
        for key in self.numeric_features:
            self.controls[key].send_state(["value", "valid"])
        self.anatomy.send_state(["species", "values"])
        self.predict_button.send_state(["disabled", "description"])
        for control in (self.level, self.fixed_interval, self.interval_control):
            control.layout.send_state("display")
        self.level.send_state("disabled")
        self.result.send_state(["support", "applied_inputs", "value", "announcement"])
        # Include a snapshot even where a value did not change, so an optimistic
        # frontend value that never made it across the socket can be restored.
        self.result.send({"reconciled": token, "reset": reset, "session_replaced": restore is not None,
                          "inputs": self.result.applied_inputs})

    def _show_notice(self, text):
        self.result.value = (f'<section class="pg-notice" lang="vi"><h3>Khối lượng dự đoán</h3>'
                             f'<p>{escape(text)}</p></section>')
        self.result.announcement = text

    def _input_changed(self, _change=None, *, acknowledge=True):
        if self._batch:
            return
        if _change and _change.owner in self.controls.values() and self.preset.index:
            self.preset.index = 0
        self.anatomy.species = self.controls["species"].value or ""
        self.anatomy.values = {key: (self.controls[key].value if self.controls[key].valid else None)
                               for key in self.numeric_features}
        conformal = self.protocol.value == "conformal"
        classical = not conformal and self.model_picker.value == "OLS"
        self.level.layout.display = "" if conformal else "none"
        self.fixed_interval.layout.display = "" if classical else "none"
        self.interval_control.layout.display = "" if conformal or classical else "none"
        self.result.support, self._support_warning, self.support_note.value = self._measurement_support(conformal)
        self.support_note.layout.display = "" if self._support_warning else "none"
        self._revision += 1
        self._rendering = False
        self.predict_button.description = "Dự đoán"
        self.rendered = False
        invalid = any(not self.controls[key].valid for key in self.numeric_features)
        self.predict_button.disabled = invalid or not self.models
        if not self.models:
            self._show_notice("Chưa có mô hình sẵn sàng. Hãy chạy cell huấn luyện.")
        elif invalid:
            self._show_notice("Kiểm tra số đo được đánh dấu trước khi dự đoán.")
        else:
            self._show_notice("Số liệu cá thể đã đổi. Bấm Dự đoán để cập nhật.")
        self._pending_chart()
        if acknowledge:
            self._acknowledge_inputs()

    def _measurement_support(self, conformal):
        sample = self.proper if conformal else self.train
        species = self.controls["species"].value
        group = sample.loc[sample.species.eq(species)]
        if group.empty:
            return {}, "", ""
        limits = []
        rows = []
        fields = {}
        name = self.anatomy.plates.get(species, {}).get("name", species)
        for key in self.numeric_features:
            value = self.anatomy.values.get(key)
            low, high = group[key].min(), group[key].max()
            if value is None or pd.isna(low) or low <= value <= high:
                continue
            label = self.labels.get(key, key).removesuffix(" (mm)")
            unit = " mm" if key.endswith("_mm") else ""
            current, lower, upper = (number(v).removesuffix(",0") for v in (value, low, high))
            observed = f"{lower}–{upper}{unit}"
            short = MEASUREMENT_NAMES.get(key, label)
            sentence = f"{short} {current}{unit} nằm ngoài khoảng quan sát của {name} ({observed})."
            count = int(group[key].count())
            fields[key] = {"label": short, "text": sentence, "range": observed, "n": count}
            limits.append(sentence)
            measured = f" · {count}/{len(group)} cá thể có số đo" if count < len(group) else ""
            rows.append(f'<li><button type="button" data-edit-field="{escape(key)}">'
                        f'{escape(label)} <b>{current}{unit}</b></button>'
                        f'<span>quan sát {observed}{measured}</span></li>')
        if not limits:
            return {}, "", ""
        sample_name = "tập huấn luyện riêng" if conformal else "toàn bộ tập huấn luyện"
        heading = f"Số đo ngoài phạm vi của {name}"
        source = f"Đối chiếu {len(group)} cá thể {name} trong {sample_name}."
        scope = "Các biên mô tả từng biến riêng lẻ. Một tổ hợp nằm trong các biên vẫn có thể hiếm."
        summary = limits[0] if len(limits) == 1 else f"{len(limits)} số đo nằm ngoài khoảng quan sát của {name}."
        text = " ".join(limits) + f" {source} {scope}"
        notice = (f'<section class="pg-warning" lang="vi"><h4>{escape(heading)}</h4>'
                  f'<ul>{"".join(rows)}</ul><details><summary>Phạm vi đối chiếu</summary>'
                  f'{escape(source)} {scope}</details></section>')
        return {"summary": summary, "species": name, "sample": sample_name, "fields": fields}, text, notice

    def _specimen_chart(self):
        section = self.section.value
        return ((section == "predict" and self.view.value == "trend")
                or (section == "compare" and self.protocol.value == "conformal"))

    def _clear_chart(self, message):
        with self.chart.hold_sync():
            self.chart.description = ""
            self.chart.value, self.chart.compact, self.chart.inspection = b"", b"", {}
            self.chart.prediction_revision = 0
        self.reading.value = message
        self.caption.value = ""

    def _pending_chart(self):
        if self._specimen_chart() or not self.model_picker.value:
            self._clear_chart("Bấm Dự đoán để xem biểu đồ của cá thể này.")
        else:
            revision = self._revision
            plot = self._analysis_plot(None, self.model_picker.value)
            if revision == self._revision:
                self._publish_chart(*plot)

    def _change_view(self, _change=None):
        if self._batch:
            return
        self._revision += 1
        section = self.section.value
        predict = section == "predict"
        trend = predict and self.view.value == "trend"
        conformal = self.protocol.value == "conformal"
        titles = {"trend": "Xu hướng khối lượng", "hist": "Phân bố phần dư", "box": "Sai số theo loài",
                  "actual": "Thực tế và dự đoán"}
        title = {"predict": titles[self.view.value],
                 "compare": "Khoảng dự đoán theo mô hình" if conformal else "Chênh lệch MAE so với OLS",
                 "verify": "Bao phủ và độ rộng" if self.reliability.value == "width" else "Khoảng dự đoán trên tập test",
                 "method": "Từ sai số hiệu chỉnh đến khoảng cá thể"}[section]
        for chapter in ("predict", "compare", "verify", "method"):
            self.body.remove_class(f"pg-page-{chapter}")
        self.body.add_class(f"pg-page-{section}")
        context = {"compare": f"{len(self.models)} mô hình", "method": "Split conformal"}.get(section, "")
        if section == "verify" and self.test is not None:
            context = f"{len(self.test)} cá thể test"
        meta = f'<span class="pg-figure-context">{context}</span>' if context else ""
        self.figure_title.value = f'{meta}<h3 tabindex="-1">{title}</h3>'
        self.switch_mode.layout.display = "" if section in ("verify", "method") and not conformal else "none"
        self.form.layout.display = "" if predict else "none"
        self.anatomy.layout.display = "" if predict else "none"
        if predict:
            self.body.remove_class("pg-analysis")
        else:
            self.body.add_class("pg-analysis")
        self.view.layout.display = "" if predict else "none"
        self.reliability.layout.display = "" if section == "verify" and conformal else "none"
        self.feature_picker.layout.display = "" if trend else "none"
        self.compare.layout.display = "" if trend else "none"
        if self.rendered or self._rendering:
            self._render()
        else:
            self._pending_chart()

    def _analysis_plot(self, point, name):
        section = self.section.value
        mode = self.protocol.value
        level = self.level.value
        if section == "compare" and mode == "conformal":
            rows = evidence.comparison_rows(self.calibrated, self.performance, point, level)
            return evidence.interval_plot(rows, level, name)
        # Individual intervals depend on the specimen. Population charts have a finite set of inputs.
        if section == "predict":
            key = (section, mode, name, self.view.value)
        elif section == "compare":
            key = (section, mode)
        elif section == "method":
            key = (section, mode, name, level)
        else:
            key = (section, mode, name, level, self.reliability.value)
        if key not in self._figure_cache:
            if section == "compare":
                if self.benchmark is None:
                    return (b"", b"", {}), "Benchmark", "Bảng đối chiếu CV và bootstrap chưa có cho tập dữ liệu này."
                plot = evidence.benchmark_plot(self.benchmark, self.models, len(self.test))
            elif section in ("verify", "method") and mode != "conformal":
                return (b"", b"", {}), "Benchmark dùng toàn bộ tập huấn luyện. Chuyển chế độ để xem các khoảng đã hiệu chỉnh.", ""
            elif section == "method":
                selection = self.calibrated[name].selection
                fields = () if selection is None else tuple(
                    escape(self.labels.get(key, evidence.LABELS[key])) for key in selection.features
                )
                plot = evidence.method_plot(self.calibration_scores[name], name, level, len(self.train),
                                            len(self.test), feature_labels=fields)
            elif section == "verify" and self.reliability.value == "width":
                plot = evidence.coverage_plot(self.calibrated, self.performance, name, level)
            elif section == "verify":
                radius = self.calibrated[name].radii[level]
                rows = evidence.test_rows(self.test, self.predictions[mode, name], radius)
                plot = evidence.heldout_plot(rows, name, level)
            elif self.view.value == "actual":
                rows = evidence.test_rows(self.test, self.predictions[mode, name])
                info = self.performance[name, level] if mode == "conformal" else self.performance["full", name]
                plot = evidence.actual_plot(rows, name, info, mode if mode == "conformal" else "benchmark")
            else:
                plot = error_plot(self.view.value, name, self.residuals[mode, name], self.test["species"])
            self._figure_cache[key] = plot
        return self._figure_cache[key]

    def _render(self, _button=None):
        if self._batch or not self.models or any(not self.controls[k].valid for k in self.numeric_features):
            return
        self._revision += 1
        revision = self._revision
        self._rendering = True
        # An input and a second activation can arrive while a previous figure is drawing.
        # Native disabled buttons drop that activation, even when the new input is valid.
        self.predict_button.description = "Đang tính…"
        self.result.announcement = "Đang tính dự đoán."
        try:
            name = self.model_picker.value
            inputs = {key: control.value for key, control in self.controls.items()}
            point = pd.DataFrame([inputs])
            if name not in self.models or any(inputs[key] is None for key in FEATURES):
                raise ValueError("Missing model or input.")
            if any(not self.controls[k].min <= inputs[k] <= self.controls[k].max for k in self.numeric_features):
                raise ValueError("Measurement outside the input range.")
            conformal = self.protocol.value == "conformal"
            support = self.proper if conformal else self.train
            predictors = ({n: fitted.predictor for n, fitted in self.calibrated.items()}
                          if conformal else self.models)
            names = [name] + [n for n in predictors if self.compare.value and self.section.value == "predict" and self.view.value == "trend" and n != name]
            estimate = {n: predictors[n].predict(point)[0] for n in names}
            if not np.isfinite(list(estimate.values())).all():
                raise ValueError("Non-finite prediction.")
            low_high = None
            info = self.performance.get(("full", name))
            radius = None
            if conformal:
                level = self.level.value
                radius = self.calibrated[name].radii[level]
                low_high = (estimate[name] - radius, estimate[name] + radius)
                info = self.performance[name, level]
            specimen_chart = self._specimen_chart()
            result, interval_text = self._result_html(name, point, estimate, support, info, low_high)
            if revision != self._revision:
                return
            if specimen_chart:
                self._clear_chart("Đang vẽ biểu đồ…")
            with self.result.hold_sync():
                self.result.value = result
                spoken = f"{name}, khối lượng dự đoán {number(estimate[name])} g."
                warning = self.result.support.get("summary", "")
                self.result.announcement = " ".join(filter(None, (spoken, interval_text, warning)))
                if _button is self.predict_button:
                    self.result.completed += 1
            self.rendered = True
        except ValueError:
            if revision == self._revision:
                self._input_changed()
                self._show_notice("Không thể dự đoán. Hãy kiểm tra số đo, loài, giới tính và mô hình đã chọn.")
            return
        finally:
            if revision == self._revision:
                self._rendering = False
                self.predict_button.description = "Dự đoán"
                self.predict_button.disabled = False

        # The result and its CSV are already available while Matplotlib renders.
        try:
            if self.section.value == "predict" and self.view.value == "trend":
                feature = self.feature_picker.value
                control = self.controls[feature]
                values = ([v for _, v in control.options] if feature in CATEGORICAL
                          else np.linspace(control.min, control.max, 100))
                key = (self.protocol.value, tuple(names), self.level.value, feature,
                       self.labels.get(feature, feature), tuple(inputs.values()))
                if key not in self._recent_trends:
                    scenarios = point.loc[point.index.repeat(len(values))].assign(**{feature: values})
                    trends = {n: predictors[n].predict(scenarios) for n in names}
                    if not np.isfinite(list(trends.values())).all():
                        raise ValueError("Non-finite conditional prediction.")
                    drawn = trend_plot(name, feature, self.labels, point, values, estimate, trends, support, radius,
                                       conformal=conformal)
                    if revision != self._revision:
                        return
                    if len(self._recent_trends) >= 6:
                        del self._recent_trends[next(iter(self._recent_trends))]
                    self._recent_trends[key] = drawn
                image, alt, caption = self._recent_trends[key]
            else:
                image, alt, caption = self._analysis_plot(point, name)
            if revision == self._revision:
                self._publish_chart(image, alt, caption, revision if specimen_chart else 0)
        except ValueError:
            if revision == self._revision:
                self._clear_chart("Chưa vẽ được biểu đồ. Bấm Dự đoán để thử lại.")

    def _publish_chart(self, image, alt, caption, prediction_revision=0):
        conformal = self.protocol.value == "conformal"
        takeaway = image[2].get("takeaway") or alt
        reading = f"<p>{escape(takeaway)}</p>"
        if conformal and self.section.value == "method":
            name, level = self.model_picker.value, self.level.value
            n = len(self.calibration_scores[name])
            train_n, test_n = len(self.train), len(self.test)
            total, proper = train_n + test_n, train_n - n
            rank = conformal_rank(n, level)
            radius = number(self.calibrated[name].radii[level])
            inside = test_n - self.performance[name, level]["outside"]
            reading = (
                f'<div class="pg-split" style="--train:{100 * train_n / total:.3f}%;'
                f'--proper:{100 * proper / total:.3f}%;--calib:{100 * n / total:.3f}%">'
                f'<h4>{total} cá thể có nhãn</h4><div class="pg-allocation-key">'
                f'<span>{train_n} train</span><span>{test_n} test giữ riêng</span></div>'
                '<ol class="pg-stages">'
                f'<li><strong>{proper}</strong> huấn luyện</li><li><strong>{n}</strong> hiệu chỉnh</li>'
                f'<li><strong>{test_n}</strong> kiểm tra</li></ol></div>'
                '<ol class="pg-calibrate">'
                f'<li>Chọn biến, cấu hình và fit {escape(name)} trên {proper} cá thể.</li>'
                f'<li>Tính {n} sai số tuyệt đối trên tập hiệu chỉnh.</li>'
                f'<li>Lấy sai số hạng {rank} làm bán kính <b>{radius} g</b>.</li>'
                f'<li>Lập khoảng dự đoán điểm ± {radius} g.</li>'
                f'<li>Đếm được <b>{inside}/{test_n}</b> cá thể test nằm trong khoảng.</li></ol>'
            ) + reading
        self.reading.value = reading
        help_key = self.section.value if self.section.value != "predict" else self.view.value
        help_text = {
            "compare": ("Độ rộng và MAE", "Độ rộng là khoảng cách giữa hai cận. MAE là trung bình độ lệch tuyệt đối trên test.") if conformal else ("ΔMAE và CI bootstrap", "Mỗi lượt bootstrap lấy lại cùng ID cho cả hai mô hình. CI chứa 0 nếu dữ liệu tương thích với chênh lệch bằng 0."),
            "verify": ("Mục tiêu và bao phủ thực nghiệm", "Mục tiêu là mức chọn trước khi hiệu chỉnh. Bao phủ thực nghiệm là tỷ lệ khối lượng thật nằm giữa hai cận trên các cá thể test."),
            "method": ("Hiệu chỉnh khoảng", "Tập hiệu chỉnh được giữ riêng trong bước chọn biến, cấu hình và fit. Hạng sai số tuyệt đối xác định bán kính."),
            "actual": ("MAE, RMSE và R²", "MAE là độ lớn sai lệch trung bình. RMSE cho trọng số lớn hơn với sai lệch lớn. R² so sai số bình phương với mốc dự đoán trung bình."),
            "hist": ("Dấu của phần dư", "Thực tế trừ dự đoán. Phần dư dương là trường hợp mô hình dự đoán thấp."),
            "box": ("Cách đọc hộp", "Hai mép hộp là Q1 và Q3. Vạch giữa là trung vị sai số tuyệt đối của loài."),
            "trend": ("Cách đọc xu hướng", "Mỗi dự đoán trên đường chỉ thay một biến. Điểm quan sát train có thể khác nhau ở cả năm biến."),
        }[help_key]
        caption = caption.removeprefix(alt).lstrip()
        self.caption.value = (f'<div lang="vi" class="pg-caption">{caption}'
                              f'<details class="pg-help"><summary>{help_text[0]}</summary>{help_text[1]}</details></div>')
        if not image[0] and not caption:
            self.caption.value = ""
        with self.chart.hold_sync():
            self.chart.description = alt
            self.chart.value, self.chart.compact, self.chart.inspection = image
            self.chart.prediction_revision = prediction_revision

    def _interval_html(self, title, bounds, point):
        low, high = bounds
        numbers = f'<span class="pg-bounds">{number(low)}–{number(high)} g</span>'
        if not all(isfinite(v) for v in bounds):
            return f'<div class="pg-band">{title}{numbers}</div>'
        # All models use the same graduated mass axis. Extend it for extrapolated limits.
        axis_min = 500 * floor(min(self.train[TARGET].min(), low) / 500)
        axis_max = max(axis_min + 500, 500 * ceil(max(self.train[TARGET].max(), high) / 500))
        span = axis_max - axis_min
        left = 100 * (low - axis_min) / span
        width = 100 * (high - low) / span
        mark = 100 * (point - axis_min) / span
        return (f'<div class="pg-band"><div>{title}</div>{numbers}'
                f'<div class="pg-track" aria-hidden="true"><i style="left:{left:.4f}%;width:{width:.4f}%"></i>'
                f'<b style="left:{mark:.4f}%"></b></div><div class="pg-scale">'
                f'<span>{number(axis_min, 0)} g</span><span>{number(axis_max, 0)} g</span></div></div>')

    def _result_html(self, name, point, estimate, support, info, bounds):
        safe_name = escape(name)
        prediction = number(estimate[name])
        band = ""
        interval_text = ""
        detail = ""
        ci = None
        evidence = ""
        if bounds is not None:
            level = self.level.value
            interval_text = f"Khoảng cá thể {level:.0%} từ {number(bounds[0])} đến {number(bounds[1])} g."
            band = self._interval_html(f"Khoảng cá thể · mục tiêu {level:.0%}", bounds, estimate[name])
            evidence = (f'<div><dt>Bao phủ thực nghiệm</dt><dd><b>{info["n"] - info["outside"]}/{info["n"]}</b> '
                        f'<span>({number(100 * info["coverage"])}%)</span></dd></div>')
            detail = (f'Split conformal dùng mô hình học từ {len(support)} cá thể và hiệu chỉnh trên {len(self.train) - len(support)} cá thể khác. '
                      f'Mức {level:.0%} là mục tiêu bao phủ chung cho các cá thể có thể trao đổi được. '
                      f'Độ rộng {number(info["width_g"])} g cố định với mô hình và mức đã chọn. '
                      f'Tỷ lệ quan sát dùng {info["n"]} mẫu test, có thể khác giữa các loài.')
        else:
            detail = f'Chế độ benchmark sử dụng toàn bộ {len(support)} mẫu train.'
            if name == "OLS":
                row = ols_prediction_intervals(self.models[name], self.ols_inference, point).iloc[0]
                bounds = (row.obs_ci_lower, row.obs_ci_upper)
                ci = (row.mean_ci_lower, row.mean_ci_upper)
                interval_text = f"PI 95% cho cá thể từ {number(row.obs_ci_lower)} đến {number(row.obs_ci_upper)} g."
                band = self._interval_html("PI 95% cho cá thể", (row.obs_ci_lower, row.obs_ci_upper), estimate[name])
                evidence = (f'<div><dt>CI 95% cho trung bình</dt><dd>{number(row.mean_ci_lower)} '
                            f'đến {number(row.mean_ci_upper)} g</dd></div>')
                detail += ' PI cổ điển gồm thêm phương sai của cá thể mới và dựa trên giả định OLS.'
            else:
                interval_text = "Benchmark trả về dự đoán điểm cho mô hình này."
                if self.calibrated:
                    detail += ' Chọn Khoảng cá thể để xem khoảng conformal.'
        if info is not None:
            evidence += (f'<div><dt>MAE trên tập test</dt><dd><b>{number(info["MAE (g)"])} g</b>'
                         '</dd></div>')
        species = point["species"].iloc[0]
        sex = point["sex"].iloc[0]
        species_label = self.anatomy.plates.get(species, {}).get("name", species)
        revision = f' data-prediction-revision="{self._revision}"' if self._specimen_chart() else ""
        result = (f'<section class="pg-answer"{revision} lang="vi"><div class="pg-readout"><div class="pg-point">'
                  f'<h3 tabindex="-1">{safe_name} · khối lượng dự đoán</h3>'
                  f'<strong class="pg-mass">{prediction} <small>g</small></strong>'
                  f'<span>{escape(species_label)} · {escape(SEX.get(sex, sex))}</span></div>{band}'
                  f'<dl class="pg-evidence">{evidence}</dl></div>')
        if len(estimate) > 1:
            other = " · ".join(f"{escape(n)} {number(v)} g" for n, v in estimate.items() if n != name)
            result += f'<p class="pg-alternatives">Cùng đầu vào · {other}</p>'
        conformal = self.protocol.value == "conformal"
        record = {**point.iloc[0].to_dict(), "model": name, "protocol": self.protocol.value,
                  "train_n": len(support), "prediction_g": estimate[name],
                  "interval_type": "split conformal" if conformal else "OLS classical PI" if bounds else "",
                  "nominal_coverage": self.level.value if conformal else .95 if bounds else "",
                  "lower_g": bounds[0] if bounds else "", "upper_g": bounds[1] if bounds else "",
                  "width_g": bounds[1]-bounds[0] if bounds else "",
                  "mean_ci_lower_g": ci[0] if ci else "", "mean_ci_upper_g": ci[1] if ci else "",
                  "empirical_coverage": (info or {}).get("coverage", ""), "test_n": len(self.test) if info else "",
                  **{metric: (info or {}).get(metric, "") for metric in ("MAE (g)", "RMSE (g)", "R²")},
                  "interpretation": detail, "warning": self._support_warning}
        stream = StringIO()
        writer = csv.DictWriter(stream, fieldnames=record)
        writer.writeheader()
        writer.writerow(record)
        measurements = {key: float(point[key].iloc[0]) for key in self.numeric_features}
        export = (f'<a class="pg-export" data-measurements="{escape(json.dumps(measurements))}" '
                  f'data-inputs="{escape(json.dumps(self.result.applied_inputs))}" '
                  f'download="palmer-{safe_name}.csv" '
                  f'href="data:text/csv;charset=utf-8,{quote(chr(0xfeff)+stream.getvalue())}">Tải CSV</a>')
        detail = f"Khối lượng dự đoán {prediction} g. " + detail
        detail += " MAE là độ lớn sai số trung bình theo gram trên tập test."
        if conformal:
            detail += " Mức mục tiêu và tỷ lệ bao phủ quan sát đều mô tả nhiều cá thể. Với cá thể đang nhập, hãy đọc hai cận theo gram."
        if self.section.value != "predict":
            mode = f"Conformal {self.level.value:.0%}" if conformal else "Benchmark"
            settings = "Mô hình và mức bao phủ" if conformal else "Mô hình và chế độ"
            result = (f'<section class="pg-answer pg-context"{revision} lang="vi"><div><h3 tabindex="-1">{safe_name} · {mode}</h3>'
                      f'<span>{escape(species_label)} · {escape(SEX.get(sex, sex))} · </span>'
                      f'<strong class="pg-mass">{prediction} <small>g</small></strong></div>'
                      '<div class="pg-context-actions"><button type="button" class="pg-edit">Chỉnh số đo</button>'
                      f'<button type="button" class="pg-settings-toggle" aria-expanded="false">{settings}</button></div>')
            if ci:
                detail += f" CI 95% cho trung bình {number(ci[0])} đến {number(ci[1])} g. {interval_text}"
        result += (f'<div class="pg-reading"><details><summary>Cách đọc kết quả</summary>{detail}</details>{export}'
                   '<button type="button" class="pg-jump" data-target="chart">Xem biểu đồ</button></div></section>')
        return result, interval_text
