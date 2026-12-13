# Roadmap

## v0.1 — Evaluation foundation

- [x] Core sample/result contracts
- [x] Dataset abstraction
- [x] Metric interface
- [x] Deterministic baseline metrics
- [x] Evaluation orchestration
- [x] Aggregate reporting
- [x] Unit tests
- [x] CI

## v0.2 — LLM-as-a-Judge foundation

- [x] Judge interface
- [x] Rubric configuration
- [x] Structured judge outputs
- [x] Strict response validation
- [x] Provider-neutral model adapter
- [x] Deterministic fake-model tests
- [ ] Production provider integrations
- [ ] Judge agreement analysis
- [ ] Calibration datasets
- [ ] Judge bias/variance experiments

## OpenTelemetry observability foundation

- [x] OpenTelemetry spans for LLM judge scores and reasoning
- [ ] OTLP receiver and trace ingestion
- [ ] Trace storage and query API
- [ ] Trace and evaluation UI
- [ ] Privacy controls and configurable redaction

## v0.4 — RAG evaluation

- [ ] Retrieval metrics
- [ ] Context relevance
- [ ] Faithfulness
- [ ] Citation evaluation
- [ ] RAG regression datasets

## v0.5 — Production evaluation

- [ ] Experiment tracking
- [ ] Latency and token metrics
- [ ] Cost tracking
- [ ] Evaluation reports with run metadata
- [ ] Regression detection
- [ ] CI/CD quality gates

## v0.6 — Agent evaluation

- [ ] Tool-call evaluation
- [ ] Trajectory evaluation
- [ ] Task completion metrics
- [ ] Failure categorization
- [ ] Human-in-the-loop evaluation

## v1.0 — Platform

- [ ] REST API
- [ ] Persistent result storage
- [ ] Dataset management
- [ ] Experiment comparison
- [ ] Web dashboard
