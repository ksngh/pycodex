# Day 3 · Agent Core

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

Day 2의 고정 왕복을 상태와 예산이 있는 Agent Loop로 확장한다. 여러 도구 라운드를 완료하고 최종 응답, 실패, 예산 소진, 취소를 구분한다.

## 2. 선행 지식

[Day 2](day-02-function-calling.md)의 async Dispatcher, `call_id`, Output Item 이력과 [Day 1](day-01-model-interface.md)의 provider 오류를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    cli["01 Interface"] --> core["04 Agent Core"]
    core --> model["03 Model Interface"]
    core --> tools["07 Tool Execution"]
    core --> history["입력 이력"]
```

## 4. 핵심 개념

- Reason–Act–Observe에서 구현으로 관측하는 값은 모델이 공개한 응답과 도구 호출·결과의 반복이다. Loop는 매 iteration에서 모델이 다음 행동을 명시할 수 있게 한다.
- State Machine은 가능한 전이와 terminal reason을 제한한다. 종료 조건을 텍스트 유무에만 맡기면 무한 도구 호출, incomplete 응답, 취소를 구조적으로 구별할 수 없다.
- 모델 요청 횟수, 도구 수, 시간 제한을 각각 센다. transient 모델 오류에만 제한된 retry를 적용한다. 부작용 도구는 응답이 유실된 상태에서 자동 재시도할 경우 효과가 중복될 수 있다.
- 취소는 협력적이다. coroutine은 대기 지점에서 취소 신호를 받고 `finally`에서 자원을 정리한다. 취소 사실을 기록한 후 상위 호출자의 취소 의미를 보존한다.

## 5. 필요한 Python 문법

`StrEnum`은 로그에 쓸 수 있는 명명된 상태를 표현한다. `time.monotonic()`은 시계 설정 변경의 영향을 받지 않는 경과 시간에 적합하다. `asyncio.timeout`은 제어 가능한 await 범위를 제한한다. Java의 enum과 Deadline을 둔 Future 제어와 비교할 수 있다.

```python
from enum import StrEnum

class Phase(StrEnum):
    READY = "ready"
    FINISHED = "finished"
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `agent.py` | `AgentRuntime.run(request: RunRequest) -> RunResult`는 async. `RunState`, `ExecutionBudget`, transition 및 종료 사유 |
| `scripted_model.py`, `tools.py` | 여러 reply fixture와 순차 Dispatcher 재사용 |
| `cli.py`, `tests/test_agent.py` | `run PROMPT`와 상태 전이 테스트. Backend는 `--backend scripted` 또는 `--backend openai`로 선택 |

`RunResult`는 최종 문구, 상태, 종료 사유, 요청/도구 집계와 관측 가능한 상태 전이 목록을 제공한다.

## 7. 실행 흐름

```mermaid
stateDiagram-v2
    [*] --> Ready
    Ready --> WaitingModel
    WaitingModel --> WaitingModel: 제한된 transient retry
    WaitingModel --> ExecutingTools: 완결된 function call
    ExecutingTools --> WaitingModel: tool results
    WaitingModel --> Completed: 유효한 최종 응답
    WaitingModel --> Failed: 복구 불가 응답
    WaitingModel --> Exhausted: 모델 또는 시간 예산
    ExecutingTools --> Exhausted: 도구 또는 시간 예산
    WaitingModel --> Cancelled: 취소
    ExecutingTools --> Cancelled: 취소
```

Day 13에서 최종 응답과 `Completed` 사이에 Completion Gate를 추가한다.

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 전이와 종료 | `agent.py`, `tests/test_agent.py`. Enum, dataclass, 허용 전이와 terminal reason을 정의한다. | 도구 없는 완료 reply → `COMPLETED`, incomplete → `FAILED` | `uv run pytest -q tests/test_agent.py -k transition` |
| 2. 여러 라운드 | `agent.py`, `scripted_model.py`, `cli.py`. 전이별 입력 목록을 조립하고 일관된 순서로 도구 결과를 붙인다. | 두 번의 도구 라운드와 최종 reply → 모델 요청 3회 및 terminal state | `uv run pycodex run "두 차례 계산" --backend scripted` |
| 3. 예산과 복구 | `agent.py`, `tests/test_agent.py`. 시도 전에 남은 횟수와 deadline을 확인한다. retry에도 모델 요청 예산을 쓰고 sleep과 시계는 테스트에서 치환한다. | 반복 호출, transient 오류, 사용자 취소 → 각각 예산 종료, 제한된 재시도, 취소 이벤트 | `uv run pytest -q tests/test_agent.py -k 'budget or retry or cancel'` |

## 9. 힌트

1. **Hint 1** · 우선 Loop 한 회의 입력과 결과를 정의한다.
2. **Hint 2** · transition table, request counter, monotonic deadline, `asyncio.CancelledError`와 `finally`를 확인한다.
3. **Hint 3** · 예산 확인 → 모델 요청 → call 여부 분기 → 검증 후 도구 순차 실행 → 결과 추가 → 다음 상태 또는 종료 이유 반환 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_agent.py -m 'not live'`. 연속 성공, 복구 가능한 모델 오류 1회, 인증 실패 즉시 종료, 중간 사용자 취소와 정리 여부를 확인한다.
- **경계** · 예산이 0인 상태, 마지막 허용 라운드, 호출 batch가 남은 예산을 넘는 상태를 테스트한다. 최소 구현은 batch의 효과가 일부만 실행되는 상황을 피하도록 시작 전에 전체 도구 수를 예약한다.
- **Live** · 필요할 경우 순수 도구에 한해 낮은 모델·도구 상한으로 별도 확인한다. mock은 retry 횟수와 순서를 정확히 검증하는 기본 경로다.

## 11. 디버깅 가이드

- 종료하지 않으면 각 iteration의 예산 감소, 유효한 최종 출력 분기, retry 제한을 확인한다.
- 취소 후 결과가 성공으로 바뀌면 cleanup과 전이 기록 시점, 내부 catch 범위를 확인한다.
- 응답이 예상보다 느리면 기본 SDK retry가 활성화되었는지와 deadline 범위를 확인한다.

## 12. 이해도 확인

1. transient 모델 요청 재시도와 쓰기 도구 재시도의 안전성이 왜 다른가?
2. 모델 reply가 텍스트와 Function Call을 같이 담으면 상태 전이를 어떻게 결정할 것인가?

## 13. 완료 체크리스트

- [ ] Loop와 상태 전이를 직접 구현했다.
- [ ] 정상, 실패, 예산 소진, 취소를 스크립트와 테스트로 확인했다.
- [ ] 실행 근거를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- Coroutine timeout과 취소 전파의 관계를 읽는다. [Python asyncio tasks](https://docs.python.org/3.12/library/asyncio-task.html)
- SDK retry 분류와 timeout 설정을 확인하고 Runtime의 고유 정책과 연결한다. [OpenAI Python SDK](https://github.com/openai/openai-python)

## 15. 심화 과제

요청/도구 횟수와 deadline에 더해 토큰 예산과 공급자별 오류 정책을 실측으로 조정한다. 토큰 예산은 Day 6에서 모델 입력 구성부터 시작한다.
