# Architecture

## Design intent

The platform is organized around four replaceable layers:

```text
Dataset / Samples
       |
       v
Evaluation Pipeline
       |
       v
    Evaluator
       |
  +----+----------------+
  |                     |
  v                     v
Metrics               Judges
  |                     |
  +----------+----------+
             |
             v
     Structured Results
```

### Core

`EvaluationSample`, `MetricResult`, and `EvaluationResult` define the stable data contracts.

### Metrics

Metrics implement a common interface and are independently testable. Deterministic metrics do not require an external model provider.

### Judges

Judges are model-powered evaluators. The interface is isolated from provider-specific clients so provider integrations can evolve without changing the core evaluation model.

### Pipelines

Pipelines compose metrics and judges into repeatable workflows.

## Why this separation?

A useful evaluation framework should not make the evaluation engine depend on a specific model, vendor, or dashboard. The core should remain small while integrations can grow around it.

## OpenTelemetry traces

Evaluation and judge spans use the active OpenTelemetry context and can be exported through a user-configured OTLP collector. Evaluation spans include metric names and scores; judge spans include criterion scores and explanations. Raw prompts, model responses, and sample input/output are not added to spans by default.

Explanations can still contain sensitive information. Treat the configured collector as a data boundary and apply access control, redaction, and retention policies there. This project does not send telemetry to a hosted vendor by default.

## Future production architecture

The platform still needs trace ingestion, durable storage, search, a first-party dashboard, asynchronous execution, experiment tracking, API access, and CI/CD quality gates.
