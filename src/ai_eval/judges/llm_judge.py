"""Provider-neutral LLM-as-a-Judge implementation."""

from collections.abc import Callable
from typing import Any

from opentelemetry import trace

from ai_eval.core.models import EvaluationSample, MetricResult
from ai_eval.judges.base import Judge
from ai_eval.judges.parser import parse_judge_response
from ai_eval.judges.prompts import build_judge_prompt
from ai_eval.judges.schemas import JudgeConfig


class LLMJudge(Judge):
    """Judge adapter driven by an injected model callable."""

    name = "llm_judge"

    def __init__(self, model: Callable[[str], Any], config: JudgeConfig) -> None:
        self._model = model
        self._config = config

    def evaluate(self, sample: EvaluationSample) -> MetricResult:
        """Run the model and normalize its structured judgment."""
        tracer = trace.get_tracer("ai_eval")
        with tracer.start_as_current_span("ai_eval.judge.evaluate") as span:
            span.set_attribute("ai_eval.judge.name", self._config.name)
            span.set_attribute("ai_eval.sample.id", sample.sample_id)
            prompt = build_judge_prompt(sample, self._config)
            raw_response = self._model(prompt)
            if not isinstance(raw_response, str):
                raise TypeError("Judge model callable must return a string")

            judgment = parse_judge_response(raw_response, self._config)
            explanation = "; ".join(
                f"{score.criterion}: {score.explanation}" for score in judgment.scores
            )

            span.set_attribute("ai_eval.judge.score", judgment.overall_score)
            span.set_attribute("ai_eval.judge.passed", judgment.passed)
            for score in judgment.scores:
                span.add_event(
                    "ai_eval.judge.criterion",
                    attributes={
                        "criterion.name": score.criterion,
                        "criterion.score": score.score,
                        "criterion.explanation": score.explanation,
                    },
                )

            return MetricResult(
                metric_name=self.name,
                score=judgment.overall_score,
                passed=judgment.passed,
                explanation=explanation,
                metadata={
                    "judge": self._config.name,
                    "criteria": [
                        {
                            "name": score.criterion,
                            "score": score.score,
                            "explanation": score.explanation,
                        }
                        for score in judgment.scores
                    ],
                },
            )
