"""Evaluation orchestration."""

from collections.abc import Iterable

from opentelemetry import trace

from ai_eval.core.models import EvaluationResult, EvaluationSample
from ai_eval.metrics.base import Metric


class Evaluator:
    """Run a collection of metrics against an evaluation sample."""

    def __init__(self, metrics: Iterable[Metric]) -> None:
        self._metrics = tuple(metrics)
        if not self._metrics:
            raise ValueError("Evaluator requires at least one metric")

    def evaluate(self, sample: EvaluationSample) -> EvaluationResult:
        """Evaluate a single sample with every configured metric."""
        tracer = trace.get_tracer("ai_eval")
        with tracer.start_as_current_span("ai_eval.evaluation.evaluate") as span:
            span.set_attribute("ai_eval.sample.id", sample.sample_id)
            results = tuple(metric.evaluate(sample) for metric in self._metrics)
            for result in results:
                attributes: dict[str, str | bool | float] = {
                    "metric.name": result.metric_name,
                    "metric.score": result.score,
                }
                if result.passed is not None:
                    attributes["metric.passed"] = result.passed
                span.add_event("ai_eval.metric.result", attributes=attributes)
            return EvaluationResult(sample_id=sample.sample_id, metrics=results)

    def evaluate_many(
        self, samples: Iterable[EvaluationSample]
    ) -> list[EvaluationResult]:
        """Evaluate multiple samples in deterministic metric order."""
        return [self.evaluate(sample) for sample in samples]
