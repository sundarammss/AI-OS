"""Fit and evaluate the student-level logistic regression classifier."""

from __future__ import annotations

from datetime import datetime
from math import exp
from uuid import uuid4

import numpy as np
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sklearn.calibration import calibration_curve
from sklearn.impute import MissingIndicator, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.risk_data import Features, Mark, OfficialOutcome, Snapshot

FEATURE_NAMES = tuple(Features.model_fields)
SOURCE_COUNTS = ("internal_mark_count", "attendance_count", "assignments_due", "quiz_count")


class RiskModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    version: str = Field(min_length=1, max_length=36)
    feature_names: tuple[str, ...]
    support_threshold: Mark
    evaluated_through: AwareDatetime
    reference: list[float]
    missing_impact: list[float]
    slopes: list[float]
    intercept: float
    observed_sources: list[str]

    @model_validator(mode="after")
    def validate_features(self):
        if self.feature_names != FEATURE_NAMES:
            raise ValueError("Model features do not match this code version.")
        if any(len(values) != len(FEATURE_NAMES) for values in (self.reference, self.missing_impact, self.slopes)):
            raise ValueError("Model feature vector does not match this code version.")
        if not self.observed_sources or not set(self.observed_sources) <= set(SOURCE_COUNTS):
            raise ValueError("Model has invalid training sources.")
        return self

    def score(self, features: Features) -> tuple[float | None, list[dict]]:
        if not any(getattr(features, name) for name in self.observed_sources):
            return None, []

        values = features.model_dump()
        contributions = []
        for name, reference, slope, missing in zip(
            FEATURE_NAMES, self.reference, self.slopes, self.missing_impact, strict=True
        ):
            value = values[name]
            impact = missing if value is None else (value - reference) * slope
            contributions.append({"feature": f"{name}_missing" if value is None else name, "impact": impact})

        log_odds = self.intercept + sum(item["impact"] for item in contributions)
        probability = 1 / (1 + exp(-max(-700, min(700, log_odds))))
        contributions.sort(key=lambda item: abs(item["impact"]), reverse=True)
        return probability, [item for item in contributions[:4] if abs(item["impact"]) > 1e-6]


def _metrics(labels: list[int], probabilities: list[float | None], review_capacity: int) -> dict:
    scored = [(probability, label) for label, probability in zip(labels, probabilities, strict=True) if probability is not None]
    selected = sorted(scored, key=lambda pair: pair[0], reverse=True)[:review_capacity]
    true_positives = sum(label for _, label in selected)
    report = {
        "labelled": len(labels),
        "positives": sum(labels),
        "scored": len(scored),
        "reviewed": len(selected),
        "precision_at_capacity": true_positives / len(selected) if selected else None,
        "recall_at_capacity": true_positives / sum(labels) if sum(labels) else None,
    }
    if scored:
        scores, observed = zip(*scored)
        report["average_precision_on_scored"] = float(average_precision_score(observed, scores)) if sum(observed) else None
        report["brier_on_scored"] = float(brier_score_loss(observed, scores))
        actual, predicted = calibration_curve(observed, scores, n_bins=5)
        report["calibration"] = [
            {"observed": float(a), "predicted": float(p)} for a, p in zip(actual, predicted, strict=True)
        ]
    return report


def train(
    snapshots: list[Snapshot], outcomes: list[OfficialOutcome], support_threshold: float,
    review_capacity: int, now: datetime,
) -> tuple[RiskModel, dict]:
    if not 0 < support_threshold <= 100 or review_capacity <= 0:
        raise ValueError("Support threshold must be in (0, 100] and review capacity must be positive.")
    if len(snapshots) < 2 or len({snapshot.term_id for snapshot in snapshots}) != len(snapshots):
        raise ValueError("Provide at least two distinct completed term snapshots.")

    snapshots = sorted(snapshots, key=lambda snapshot: snapshot.snapshot_at)
    known = {}
    term_by_id = {snapshot.term_id: snapshot for snapshot in snapshots}
    for outcome in outcomes:
        key = (outcome.term_id, outcome.student_id)
        if key in known:
            raise ValueError("Outcomes must contain one official result per student and term.")
        term = term_by_id.get(outcome.term_id)
        if term is None:
            raise ValueError("An outcome refers to a term without a snapshot.")
        if not term.starts_at(term.exam_date) <= outcome.finalized_at <= now:
            raise ValueError("Outcome must have been finalized after the exam started and by the training date.")
        known[key] = outcome

    holdout = snapshots[-1]
    if any(snapshot.snapshot_at >= holdout.snapshot_at for snapshot in snapshots[:-1]):
        raise ValueError("The test term must have a later cutoff than every training term.")

    training = []
    testing = []
    audit = {}
    for snapshot in snapshots:
        matched = below_threshold = 0
        for row in sorted(snapshot.rows, key=lambda item: item.student_id):
            outcome = known.get((snapshot.term_id, row.student_id))
            if outcome is None:
                continue
            label = int(outcome.final_mark < support_threshold)
            matched += 1
            below_threshold += label
            if snapshot is holdout:
                testing.append((row, label, outcome.finalized_at))
            elif row.features.has_observations and outcome.finalized_at <= holdout.snapshot_at:
                training.append((row, label, outcome.finalized_at))
        audit[snapshot.term_id] = {
            "eligible": len(snapshot.rows), "matched": matched, "unlabeled": len(snapshot.rows) - matched,
            "below_threshold": below_threshold,
            "with_observations": sum(row.features.has_observations for row in snapshot.rows),
        }

    if {label for _, label, _ in training} != {0, 1} or {label for _, label, _ in testing} != {0, 1}:
        raise ValueError("Training and the later test term each need known outcomes in both classes.")

    def feature_vector(features: Features) -> list[float | None]:
        return list(features.model_dump().values())

    x_train = np.asarray([feature_vector(row.features) for row, _, _ in training], dtype=float)
    preprocessing = FeatureUnion([
        ("numeric", make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler())),
        ("missing", MissingIndicator(features="all")),
    ])
    # With the lbfgs solver and l1_ratio=0, finite C gives L2 regularization.
    classifier = LogisticRegression(solver="lbfgs", l1_ratio=0, C=1.0, max_iter=1000)
    pipeline = make_pipeline(preprocessing, classifier)
    pipeline.fit(x_train, [label for _, label, _ in training])

    numeric = dict(preprocessing.transformer_list)["numeric"]
    imputer = numeric.named_steps["simpleimputer"]
    scaler = numeric.named_steps["standardscaler"]
    weights = classifier.coef_[0]
    size = len(FEATURE_NAMES)
    reference = imputer.statistics_
    slopes = weights[:size] / scaler.scale_
    model = RiskModel(
        version=str(uuid4()), feature_names=FEATURE_NAMES, support_threshold=support_threshold,
        evaluated_through=max(finalized_at for _, _, finalized_at in testing),
        reference=reference.tolist(), slopes=slopes.tolist(), missing_impact=weights[size:].tolist(),
        intercept=float(classifier.intercept_[0] + (reference - scaler.mean_) @ slopes),
        observed_sources=[name for name in SOURCE_COUNTS if any(getattr(row.features, name) for row, _, _ in training)],
    )

    labels = [label for _, label, _ in testing]
    predictions = [model.score(row.features)[0] for row, _, _ in testing]
    if {label for label, probability in zip(labels, predictions) if probability is not None} != {0, 1}:
        raise ValueError("The test term needs both outcome classes among students with usable features.")
    latest_marks = [row.features.latest_internal_mark for row, _, _ in testing]
    mark_ranks = [None if mark is None else 1 - mark / 100 for mark in latest_marks]
    comparable = [index for index, mark in enumerate(latest_marks) if mark is not None and predictions[index] is not None]
    common_labels = [labels[index] for index in comparable]
    prevalence = sum(label for _, label, _ in training) / len(training)
    known_ids = {row.student_id for row, _, _ in training}
    unseen = [index for index, (row, _, _) in enumerate(testing) if row.student_id not in known_ids]

    mark_baseline = _metrics(labels, mark_ranks, review_capacity)
    common_mark = _metrics(common_labels, [mark_ranks[index] for index in comparable], review_capacity)
    # The internal mark ranks are scores used for ordering, not probabilities.
    for report in (mark_baseline, common_mark):
        report.pop("brier_on_scored", None)
        report.pop("calibration", None)
    return model, {
        "terms": audit,
        "test_term": holdout.term_id,
        "training_rows": len(training),
        "training_positives": sum(label for _, label, _ in training),
        "review_capacity": review_capacity,
        "model": _metrics(labels, predictions, review_capacity),
        "internal_mark_baseline": mark_baseline,
        "constant_baseline": _metrics(labels, [prevalence] * len(labels), review_capacity),
        "common_internal_mark_subset": {
            "model": _metrics(common_labels, [predictions[index] for index in comparable], review_capacity),
            "internal_mark_baseline": common_mark,
        },
        "students_unseen_in_training": _metrics(
            [labels[index] for index in unseen], [predictions[index] for index in unseen], review_capacity
        ),
    }
