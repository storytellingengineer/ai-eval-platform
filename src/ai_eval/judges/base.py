"""Base interface for model-based judges."""

from ai_eval.metrics.base import Metric


class Judge(Metric):
    """Metric contract for an evaluator powered by a model."""
