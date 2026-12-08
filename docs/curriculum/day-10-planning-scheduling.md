# Day 10 · Planning & Task Scheduling

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

요청 하나를 검증 가능한 Task 명세로 표현하고, 순환 없는 의존성 그래프에서 선행 작업이 성공한 Task를 순차 실행한다.

## 2. 선행 지식

[Day 3](day-03-agent-core.md)의 상태·예산·결과, [Day 9](day-09-security-sandbox.md)의 도구 실행 정책을 재사용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    cli["01 Interface"] --> planner["11 Planning & Scheduling"]
    model["03 Model Interface"] --> planner
    planner --> worker["04 Agent Core"]
```

## 4. 핵심 개념

- Task Decomposition은 하나의 요청을 실행할 일, 의존성, 예상 결과, Acceptance Criteria로 나눈다. Structured Outputs는 JSON 형식을 제한한다. 성공 가능성, 참조 ID와 작업 권한은 Host에서 검증한다. [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- DAG는 유향 비순환 그래프다. `TopologicalSorter`의 입력은 노드별 predecessor 집합이다. `prepare`, `get_ready`, `done`을 연결하면 새롭게 준비된 Task를 받는다. 없는 ID를 먼저 검증하지 않으면 라이브러리가 dependency ID를 암묵적인 node로 추가할 수 있다.
- 위상 정렬은 순서 조건을 제공한다. Scheduler가 실패를 해석한다. Graph에서 terminal Task를 소비하더라도, 실제 의존 Task는 모든 선행 Task가 성공한 경우에만 실행한다. 실패의 후손은 `BLOCKED`로 표시한다.
- Dynamic Replanning은 이미 시작·완료한 Task 결과와 새 Plan을 조정하는 문제다. 최소 구현은 실행 시작 전에만 전체 Plan을 교체한다.

## 5. 필요한 Python 문법

`dict[str, set[str]]`로 predecessor map을 표현할 수 있다. Pydantic 타입 모델로 외부 JSON을 읽고 Runtime의 dataclass 상태와 구분한다. Spring의 DTO 검증과 서비스의 업무 규칙 검증을 따로 두는 방식과 닮았다.

```python
from graphlib import TopologicalSorter

graph = {"publish_summary": {"check_output"}}
print(tuple(TopologicalSorter(graph).static_order()))
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `planner.py` | `TaskSpec`, `PlanSpec`, `validate_plan(plan) -> PlanSpec`. ID, dependencies, criteria, 권한/예산 검사 |
| `scheduler.py` | `TaskScheduler.run(plan, execute_task) -> list[TaskResult]`는 async. `PENDING`, `RUNNING`, `SUCCEEDED`, `FAILED`, `BLOCKED` |
| `cli.py`, `tests/test_scheduler.py` | `plan-demo`와 실행 순서·실패 전파 테스트 |

## 7. 실행 흐름

```mermaid
flowchart TD
    plan["PlanSpec"] --> validate["참조, cycle, criteria 검증"]
    validate --> ready["get_ready"]
    ready --> deps{"선행 작업 모두 성공"}
    deps -->|예| run["Task 실행과 결과 기록"]
    deps -->|아니오| block["BLOCKED 기록"]
    run --> done["terminal 결과를 graph에 반영"]
    block --> done
    done --> ready
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. Plan 계약 | `planner.py`, `tests/test_scheduler.py`. Pydantic으로 구조를 검증하고 중복 ID, 누락 의존, 빈 criteria, self-cycle, 상한을 검사한다. | 안정된 JSON fixture → validated PlanSpec. 잘못된 참조 → 시작 전 거절 | `uv run pytest -q tests/test_scheduler.py -k plan` |
| 2. 순차 실행 | `scheduler.py`, `cli.py`. ready batch를 안정된 ID 순서로 실행한다. 실패 경로에서 후손을 block하고 독립 작업은 진행한다. | A 성공, B/C가 A에 의존 → A 후 B/C. A 실패 → B/C blocked | `uv run pycodex plan-demo`, `uv run pytest -q tests/test_scheduler.py -k order` |
| 3. Structured Outputs 연결 | `planner.py`, `openai_model.py`. SDK `responses.parse(..., text_format=PlanSpec)`의 parsed 값과 refusal/incomplete 분기를 Adapter에서 처리한다. | mock plan response → 검증된 DAG. refusal → Scheduler 실행 없이 안전 종료 | `uv run pytest -q tests/test_scheduler.py -k structured` |

## 9. 힌트

1. **Hint 1** · 순서 검사와 Task 상태 판정을 분리한다.
2. **Hint 2** · `CycleError`, `get_ready`, `done`, predecessor 집합과 별도 상태 표를 사용한다.
3. **Hint 3** · schema 검증 → 의미 검증 → prepare → ready를 정렬 → 선행 결과 검사 → 실행 또는 block → terminal 처리 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_scheduler.py`. 선형, fork/join, 독립 작업, 없는 dependency, 순환, 거절 응답, 한 Task 실패를 검증한다.
- **경계** · 작업 없는 Plan은 명시적으로 거절한다. 동일 ID 두 개와 외부 효과가 필요한 Plan이 시작 전에 걸러지는지 확인한다. blocked Task의 handler 호출 횟수는 0이어야 한다.
- **Live 선택** · 단일 계획 생성 요청으로 parsed TaskSpec을 점검할 수 있다. Plan은 실제 실행 전에 예산과 작업 범위를 다시 검증한다.

## 11. 디버깅 가이드

아무 Task도 준비되지 않으면 edge 방향과 `prepare()` 호출을 확인한다. 종료되지 않으면 terminal Task가 `done` 처리됐는지와 실행 큐가 비었는지 확인한다. 형식에 맞는 Plan이 실행되지 않으면 ID 참조와 criteria 결과를 따로 출력한다.

## 12. 이해도 확인

1. topological order가 정해져도 성공 조건은 Scheduler가 따로 관리해야 하는 이유는 무엇인가?
2. 진행 중 Task가 있으면 Plan 교체 전에 어떤 증거와 상태가 필요한가?

## 13. 완료 체크리스트

- [ ] TaskSpec 계약의 구조·참조·순환 검증을 구현했다.
- [ ] 순차 demo와 실패 전파 테스트를 실행했다.
- [ ] Structured Outputs 검증 방식과 결과를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- predecessor 모델과 ready/done lifecycle을 읽는다. [Python graphlib](https://docs.python.org/3.12/library/graphlib.html)
- Pydantic 연동, refusal 및 incomplete 처리 사례를 확인한다. [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

## 15. 심화 과제

실행 중 Dynamic Replanning의 정책을 문서화한다. 완료 작업과 side effect를 보존하고 이후 Task만 바꾸는 검증은 복구 경계가 완성된 뒤 구현한다.
