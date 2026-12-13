import json

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from ai_eval.core.evaluator import Evaluator
from ai_eval.core.models import EvaluationSample
from ai_eval.judges.llm_judge import LLMJudge
from ai_eval.judges.parser import parse_judge_response
from ai_eval.judges.prompts import build_judge_prompt
from ai_eval.judges.schemas import JudgeConfig, JudgeCriteria


def config() -> JudgeConfig:
    return JudgeConfig(
        name="answer-quality",
        criteria=(
            JudgeCriteria("correctness", "The answer is factually correct."),
            JudgeCriteria("relevance", "The answer directly addresses the question."),
        ),
        pass_threshold=0.7,
    )


def sample() -> EvaluationSample:
    return EvaluationSample(
        sample_id="sample-001",
        input="What is the capital of France?",
        output="Paris is the capital of France.",
        expected_output="Paris",
    )


def response(scores: list[dict[str, str | float]], overall_score: float, passed: bool) -> str:
    return json.dumps(
        {
            "scores": scores,
            "overall_score": overall_score,
            "passed": passed,
        }
    )


def test_prompt_contains_rubric_and_sample() -> None:
    prompt = build_judge_prompt(sample(), config())

    assert "correctness" in prompt
    assert "relevance" in prompt
    assert "Paris is the capital" in prompt
    assert '"overall_score"' in prompt


def test_parser_validates_structured_response() -> None:
    raw = response(
        [
            {"criterion": "correctness", "score": 1.0, "explanation": "Correct."},
            {"criterion": "relevance", "score": 0.9, "explanation": "Direct."},
        ],
        0.95,
        True,
    )

    result = parse_judge_response(raw, config())

    assert result.overall_score == 0.95
    assert result.passed is True
    assert len(result.scores) == 2


def test_parser_rejects_unknown_criterion() -> None:
    raw = response(
        [{"criterion": "unknown", "score": 1.0, "explanation": "x"}],
        1.0,
        True,
    )

    with pytest.raises(ValueError, match="Unknown judge criterion"):
        parse_judge_response(raw, config())


def test_parser_rejects_duplicate_criterion_scores() -> None:
    raw = response(
        [
            {"criterion": "correctness", "score": 1.0, "explanation": "Correct."},
            {"criterion": "correctness", "score": 0.9, "explanation": "Still correct."},
        ],
        0.95,
        True,
    )

    with pytest.raises(ValueError, match="Duplicate judge criterion"):
        parse_judge_response(raw, config())


def test_parser_rejects_pass_flag_inconsistent_with_threshold() -> None:
    raw = response(
        [
            {"criterion": "correctness", "score": 0.4, "explanation": "Partly correct."},
            {"criterion": "relevance", "score": 0.4, "explanation": "Partly relevant."},
        ],
        0.4,
        True,
    )

    with pytest.raises(ValueError, match="passed must match overall_score"):
        parse_judge_response(raw, config())


def test_llm_judge_normalizes_model_response() -> None:
    raw = response(
        [
            {"criterion": "correctness", "score": 1.0, "explanation": "Correct."},
            {"criterion": "relevance", "score": 1.0, "explanation": "Direct."},
        ],
        1.0,
        True,
    )
    judge = LLMJudge(lambda _: raw, config())

    result = judge.evaluate(sample())

    assert result.metric_name == "llm_judge"
    assert result.score == 1.0
    assert result.passed is True
    assert result.metadata["criteria"][0] == {
        "name": "correctness",
        "score": 1.0,
        "explanation": "Correct.",
    }


def test_llm_judge_runs_through_core_evaluator() -> None:
    raw = response(
        [
            {"criterion": "correctness", "score": 1.0, "explanation": "Correct."},
            {"criterion": "relevance", "score": 1.0, "explanation": "Direct."},
        ],
        1.0,
        True,
    )

    result = Evaluator([LLMJudge(lambda _: raw, config())]).evaluate(sample())

    assert result.scores == {"llm_judge": 1.0}


def test_llm_judge_records_reasoning_in_otel_span(monkeypatch: pytest.MonkeyPatch) -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test")
    monkeypatch.setattr("ai_eval.core.evaluator.trace.get_tracer", lambda _: tracer)
    monkeypatch.setattr("ai_eval.judges.llm_judge.trace.get_tracer", lambda _: tracer)

    raw = response(
        [
            {"criterion": "correctness", "score": 1.0, "explanation": "Correct."},
            {"criterion": "relevance", "score": 1.0, "explanation": "Direct."},
        ],
        1.0,
        True,
    )
    with tracer.start_as_current_span("application.request") as parent:
        parent_span_id = parent.get_span_context().span_id
        Evaluator([LLMJudge(lambda _: raw, config())]).evaluate(sample())

    spans = exporter.get_finished_spans()
    evaluation_span = next(
        span for span in spans if span.name == "ai_eval.evaluation.evaluate"
    )
    judge_span = next(span for span in spans if span.name == "ai_eval.judge.evaluate")
    assert evaluation_span.parent is not None
    assert evaluation_span.parent.span_id == parent_span_id
    result_event = next(
        event
        for event in evaluation_span.events
        if event.name == "ai_eval.metric.result"
    )
    assert result_event.attributes["metric.name"] == "llm_judge"
    assert result_event.attributes["metric.score"] == 1.0
    assert judge_span.parent is not None
    assert judge_span.parent.span_id == evaluation_span.context.span_id
    assert judge_span.attributes["ai_eval.judge.score"] == 1.0
    assert judge_span.attributes["ai_eval.judge.passed"] is True
    assert judge_span.events[0].name == "ai_eval.judge.criterion"
    assert judge_span.events[0].attributes["criterion.explanation"] == "Correct."
