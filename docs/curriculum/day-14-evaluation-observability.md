# Day 14 · Evaluation & Observability

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

Agent의 Trace와 Span을 저장하고, 같은 fixture에서 네 조건을 오프라인으로 비교한다. 비용이 드는 모델 평가에서 효과를 검증할 실험 절차를 설계한다.

## 2. 선행 지식

[Day 12](day-12-persistence-recovery.md)의 Event·SQLite·JSONL, [Day 13](day-13-verification-hooks.md)의 Skill, Hook, Verification Evidence를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    agent["04 Agent Core / 07 Tools"] --> trace["13 Trace와 Metrics"]
    trace --> storage["12 SQLite / JSONL"]
    fixtures["평가 fixture와 grader"] --> results["13 Evaluation"]
    storage --> results
```

## 4. 핵심 개념

- Trace는 한 실행의 연결된 작업을 나타내며 Span은 요청, 도구, 검증처럼 경과 시간이 있는 구간이다. Event는 특정 시점의 상태 변화다. Trace ID, span ID, parent ID를 연결하면 병렬 Workers에서도 요청과 도구의 순서를 추적할 수 있다.
- Trajectory Evaluation은 결과에 이르는 행동을 채점한다. Deterministic Grader는 기대 diff·테스트·허용 범위를 실제 관측값으로 확인한다. LLM-as-a-Judge는 자연어 품질처럼 점수화하기 어려운 항목에 보조로 쓸 수 있으며 사람에게 확인한 rubric과 비교한다.
- Ground truth는 Agent의 `COMPLETED` 상태와 별개다. Gate 통과 자체를 성공 지표로 쓰면 Gate 조건만 유리해진다. 모든 조건에 동일한 격리 환경과 별도 보호 테스트를 적용한다.
- Evaluation-driven Development는 변경 하나씩 비교하고 실패 유형을 추적한 뒤 Context, Skill, 정책 등을 개선하는 흐름이다. 작은 표본은 탐색적 결과로 기록한다.

## 5. 필요한 Python 문법

`time.perf_counter()`는 duration 측정에 적합하고 UTC 시간은 사건 연관에 사용한다. `statistics.median`으로 시간 분포의 중앙값을 만들 수 있다. `ContextVar`로 async Task마다 Trace 속성을 전달할 수 있으며 reset을 `finally`로 보장한다.

```python
from contextvars import ContextVar

trace_id: ContextVar[str | None] = ContextVar("trace_id", default=None)
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `trace.py` | `Tracer.start_span(name, parent_id)`, `emit(event)`; redaction, status, duration, parent 연결 |
| `evals.py` | `EvalCase`, `EvalVariant`, `grade(case, workspace, trace) -> Grade`, `run_suite(...) -> EvalReport` |
| `tests/fixtures/evals/` | 버그 수정·승인 누락·중복 검증 fixture와 고정 완료 조건 |
| `cli.py`, `tests/test_evals.py` | `eval --backend scripted`, deterministic 리포트 형식 및 누락 값 검증 |

Trace의 기본 필드는 run/task ID, 요청·응답 metadata, model/SDK ID, context 크기, Usage, retry, 공개 상태 전이, 오류 유형이다. Tool name, 마스킹된 args/result 요약, 실행 상태, Skill source와 digest, 검증 결과·실행 시간을 같은 Trace에 연결한다. 모델의 비공개 내부 추론은 수집 범위에서 제외한다.

## 7. 실행 흐름

```mermaid
flowchart LR
    cases["같은 평가 케이스"] --> variants["네 가지 실험 조건"]
    variants --> exec["격리한 Run"]
    exec --> traces["정제된 Trace"]
    exec --> grade["독립 Grader"]
    traces --> report["조건별 비교"]
    grade --> report
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 계측 | `trace.py`, `agent.py`, `tools.py`, `tests/test_evals.py`. span의 start/end, cancellation, 정제 이벤트를 기록한다. | scripted run → model/Tool/verify Span과 상관관계 표현 | `uv run pytest -q tests/test_evals.py -k trace` |
| 2. Grader·Fixture | `evals.py`, `tests/fixtures/evals/`. 보호된 테스트, 변경 경로, 기대 결과로 판정하고 성공 주장은 로그에만 남긴다. | 실제 코드가 맞는 fixture → pass. 성공 텍스트와 실패 테스트 → fail | `uv run pytest -q tests/test_evals.py -k grader` |
| 3. 조건 비교 | `evals.py`, `cli.py`, 평가 기록. 공통 설정에 조건 하나씩을 붙여 fixture별 fresh Workspace에서 실행한다. | 네 조건의 실측 scripted 결과 → case별 행과 metrics | `uv run pycodex eval --backend scripted` |

비교 조건과 변경점은 다음과 같다. Baseline의 기본 Security, 도구, Budget, 검증 도구 가용성은 네 조건에 공통 적용한다. Gate 비활성 조건은 독립 Grader가 있는 로컬 평가용 설정으로 제한한다.

| 조건 | 추가한 항목 | 확인할 가설 |
| --- | --- | --- |
| Baseline Agent | 공통 prompt와 도구 | 현재의 검증 누락과 중복 행동이 어느 정도인지 측정 |
| Baseline + TDD Skill | 수정 전 회귀 테스트와 실패 재현 지침 | 검증 누락 감소 가능성, 실행 비용 증가는 가설 |
| Baseline + Verification Skill | 검증 명령과 Evidence 제출 지침 | 완료 전 검증 비율 증가 가능성 |
| Baseline + Verification Gate | 유효 Evidence를 강제하는 상태 전이 | 검증 누락 감소와 보류 증가 가능성 |

케이스는 예를 들어 알려진 Python 버그 수정, 변화 없는 상태에서의 재검증, 누락된 근거가 있는 조기 종료를 사용한다. 모델 실측이라면 같은 모델 ID/버전과 SDK, 고정 코드·fixture 버전, 시간·호출·도구 예산과 동일한 승인 정책으로 조건별 같은 케이스를 실행한다. 반복 수를 먼저 정하고 가능하면 실행 순서를 섞어 cache와 일시적 지연 효과를 기록한다. 비용이 드는 반복 호출은 실행 범위를 사용자와 먼저 확인한다.

## 9. 힌트

1. **Hint 1** · 성공의 정의와 측정 대상부터 고정한다.
2. **Hint 2** · trace/span/parent ID, case ID, variant, ground truth, 동일 행동 식별자, 사용량 누락 상태를 둔다.
3. **Hint 3** · fresh fixture → variant 구성 → Run → trace/export → 독립 채점 → 케이스별 집계와 비교 순서다.

## 10. 테스트 및 검증

- **Mock·로컬** · `uv run pytest -q tests/test_evals.py`와 `uv run pycodex eval --backend scripted`. 네 조건의 실행 기록, 채점 일관성, 오류·중단 Run, 정제 및 parent 연결을 확인한다. Scripted 차이는 harness 회귀를 보여주며 모델의 Skill 활용 효과는 모델 실측에서 검증한다.
- **비교 지표** · 성공률은 보호 Grader 성공 수/전체 Run이다. Token Usage는 입력·캐시·출력을 표기하고, wall-clock 전체와 중앙 시간을 기록한다. 검증 누락은 완료 후보 중 유효 Evidence가 없는 Run 수로 센다. 중복 행동은 Workspace/입력 조건이 같은 재호출을 식별하고 의도한 retry를 구분한다. 성공당 비용은 전체 비용/성공 건수이며 0건이면 미정의, 비용 근거가 없으면 미측정이다.
- **Live 평가** · 사전 합의 이후에만 실행한다. [평가 결과 기록](../learning/evaluation-results.md)에 통제 변수, Run 수, 요금 기준일, trace 위치, 실제 측정값과 가설을 기록한다.

## 11. 디버깅 가이드

조건별 성공률이 비정상적으로 높으면 fixture 재사용과 grader의 독립성을 확인한다. 토큰이 0으로 보이면 미측정과 실제 0의 혼동을 확인한다. 병렬 trace가 뒤섞이면 Task 전달 시 parent ID와 span 종료를 확인한다.

## 12. 이해도 확인

1. Gate가 보류한 Run을 데이터셋에서 제외하면 비교 결과가 어떻게 왜곡되는가?
2. 모델 버전과 비용 단가가 달라진 두 실험 중 무엇을 같은 지표로 비교할 수 있는가?

## 13. 완료 체크리스트

- [ ] 기본 Trace 및 span 이벤트와 네 가지 조건을 구현했다.
- [ ] 오프라인 평가 명령과 실패 판정을 실행했다.
- [ ] scripted 결과와 실제 모델 실측 유무를 [평가 기록](../learning/evaluation-results.md)에 남겼다.

## 14. 공식 참고 자료

- 사례 구성, 반복 평가, grader를 설계하는 기준을 확인한다. [OpenAI Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- 방식별 trace와 span 책임, 상관관계 표현을 확인한다. [OpenTelemetry Trace API](https://opentelemetry.io/docs/specs/otel/trace/api/)
- 모델 실측 시 입력/캐시/출력 요금 차이를 확인한다. [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)

## 15. 심화 과제

Exporter 요구가 생기면 OpenTelemetry, multi-provider 평가 운영이 필요하면 Promptfoo, 실험 데이터와 trace 관리가 병목이면 Langfuse를 검토한다. LLM-as-a-Judge는 사람 채점과의 합의율을 측정한 후 보조 지표로 추가한다.
