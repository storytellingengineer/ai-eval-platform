# OpenTelemetry Evaluation Tracing

## Trace correlation

The platform uses the OpenTelemetry API and the application's active trace context:

1. Instrument application work with OpenTelemetry spans.
2. Run configured deterministic metrics and LLM judges within the request.
3. Judge spans are created under the current context and contain evaluation scores and reasoning.
4. Configure an OTLP exporter to send application and evaluation spans to a collector you operate.

This repository currently provides the evaluation library and judge instrumentation. It does not yet include an OTLP receiver, trace database, query API, or dashboard; these are the next platform components.

## Evaluating application output

`LLMJudge` implements the same `Metric` interface as deterministic metrics, so it can be passed directly to `Evaluator` or `EvaluationPipeline`. The model provider is an injected callable, and no provider SDK or telemetry backend is required by the evaluation core.

## Data handling

Judge spans include rubric criterion names, scores, and explanations. Raw prompts, outputs, and model responses are not recorded. Explanations may quote or reveal sensitive information; apply access controls, redaction, and retention policies at the OTLP collector.
