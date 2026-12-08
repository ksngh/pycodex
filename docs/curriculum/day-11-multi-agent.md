# Day 11 · Multi-Agent Orchestration

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

Supervisor가 준비된 독립 Task를 여러 Agent Runtime으로 실행한다. Worker마다 Context와 Git Worktree를 분리하고 결과를 정해진 순서로 통합한다.

## 2. 선행 지식

[Day 10](day-10-planning-scheduling.md)의 DAG 및 Task 상태, [Day 9](day-09-security-sandbox.md)의 실행 정책, [Day 6](day-06-context-engineering.md)의 Context Builder를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    scheduler["11 Scheduler / Supervisor"] --> a["04 Worker A"]
    scheduler --> b["04 Worker B"]
    a --> workspaceA["08 Worktree A"]
    b --> workspaceB["08 Worktree B"]
    a --> result["11 Result Aggregation"]
    b --> result
```

## 4. 핵심 개념

- Agent Definition은 역할·도구·예산 정책이고 Agent Instance는 특정 Task에서 상태와 Context를 소유한다. Delegation은 Supervisor가 명세를 전달하는 과정이고 Handoff는 검증된 결과·근거·남은 문제를 전달하는 과정이다.
- `TaskGroup`은 child 수명과 취소를 함께 관리한다. 예상되는 Task 실패는 작업 결과로 변환하여 독립 Worker가 계속하게 하고, 예상 밖의 예외와 취소는 전파해 전체 수명을 정리한다. `Semaphore`는 동시 실행 수를 제한하고 `Lock`은 공유 예산의 확인과 예약 같은 짧은 임계 구간에 사용한다.
- `await`로 제어권을 넘길 때 다른 coroutine이 실행된다. blocking subprocess나 디스크 호출을 이벤트 루프 안에 그대로 두면 동시 실행이 멈춘다. CPU 중심 AST 분석의 처리량 개선은 별도 측정이 필요하다.
- Worktree는 같은 Git 저장소에 연결된 별도 checkout과 index를 제공한다. Worker는 base commit에서 전용 Worktree를 사용하며 공통 통합은 별도 checkout에서 순차로 한다. 장기간 유지되거나 충돌한 Worktree의 경로를 결과에 남긴다.

## 5. 필요한 Python 문법

Coroutine 객체는 실행 예약 대상이고 `Task`는 이벤트 루프에서 그 coroutine을 관리한다. Java의 structured concurrency와 역할이 비슷하며 Python 이벤트 루프는 await 단위로 스케줄링한다. `asyncio.Event`를 두 Worker의 시작 확인에 쓰면 벽시계에 덜 민감한 테스트를 만들 수 있다.

```python
import asyncio

async def wait_for_signal(signal: asyncio.Event) -> None:
    await signal.wait()
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `supervisor.py` | `AgentDefinition`, Worker instance 구성. `Supervisor.run_batch(tasks) -> list[TaskResult]`는 async |
| `worktrees.py` | `create(task_id, base_commit) -> Worktree`, `collect_commit(worktree) -> str`, `integrate(results) -> IntegrationResult` |
| `scheduler.py`, `cli.py` | Ready batch 위임, 결과 상태 반영, `plan-demo --parallel` |
| `tests/test_supervisor.py`, `tests/test_worktrees.py` | 동시성, Context 격리, 임시 Git 통합 및 충돌 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    participant S as Supervisor
    participant A as Worker A
    participant B as Worker B
    participant I as Integration
    S->>S: base commit과 예산 예약
    par Task A
        S->>A: Context와 Worktree A
        A-->>S: TaskResult와 commit A
    and Task B
        S->>B: Context와 Worktree B
        B-->>S: TaskResult와 commit B
    end
    S->>I: 안정된 순서로 commit 전달
    I-->>S: 통합 결과 또는 충돌
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. bounded fan-out | `supervisor.py`, `tests/test_supervisor.py`. TaskGroup, Semaphore, Lock으로 공용 예산과 동시성 상한을 지킨다. Worker마다 새 Context를 주입한다. | 독립 A/B → 둘의 시작·종료 관측, limit 1에서는 직렬 | `uv run pytest -q tests/test_supervisor.py -k parallel` |
| 2. Worktree 수명 | `worktrees.py`, `tests/test_worktrees.py`. 초기 commit이 있는 임시 Git repo에서 `git worktree add --detach`로 Worker와 통합 checkout을 분리한다. 정리할 경로와 책임자를 기록한다. | 두 Task가 각각 파일 변경 → 원본 checkout에 변화 없음 | `uv run pytest -q tests/test_worktrees.py -k isolation` |
| 3. fan-in 통합 | `supervisor.py`, `scheduler.py`, `cli.py`. 허용된 파일 변경과 실제 commit ID를 수집하고, 별도 integration Worktree에서 순차 cherry-pick한다. 충돌은 남은 Task 결과와 함께 보고한다. | 독립 변경 두 개 → 통합 성공. 동일 부분 충돌 → 근거와 통합 보류 | `uv run pycodex plan-demo --parallel`, `uv run pytest -q tests/test_worktrees.py -k integrate` |

Writer Task의 결과는 통합에 채택된 뒤 후속 작업의 성공 선행조건으로 계산한다. 읽기 Task는 보고서를 결과물로 삼을 수 있다. fixture에서 Git 사용자 정보는 테스트 repo 로컬에 설정한다.

## 9. 힌트

1. **Hint 1** · 병렬성, Context 변경 범위, Git 변경 범위를 각자 확인한다.
2. **Hint 2** · `TaskGroup`, `Semaphore`, `Lock`, `git worktree list --porcelain`, `git cherry-pick`을 확인한다.
3. **Hint 3** · ready batch → 예산 예약 → Worker별 환경 → 병렬 실행 → 결과 정렬 → 순차 통합 → Scheduler 상태 반영 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_supervisor.py`. 두 Worker overlap, 동시 실행 상한, Context 섞임 방지, 한 Task의 운영 실패에서 독립 Task 지속, 전체 취소 시 정리를 검증한다.
- **로컬 Git** · `uv run pytest -q tests/test_worktrees.py`. 서로 다른 파일과 동일 hunk를 각각 수정한다. base repo가 변경되지 않고, 성공과 충돌에서 통합 상태를 명시해야 한다.
- **Live API** · scripted Worker로 충분하다. 실제 모델을 비교하려면 전체 Worker의 모델 호출과 토큰 예산을 합산하고 범위를 먼저 정한다.

## 11. 디버깅 가이드

병렬 실행이 직렬처럼 보이면 `await`가 없는 blocking 작업과 Semaphore 크기를 확인한다. Git에서 이미 checkout 중이라는 오류가 나면 Worker별 detach 또는 별도 branch를 확인한다. 취소 후 Worktree가 남으면 cleanup 정책과 dirty checkout의 보존 여부를 확인한다.

## 12. 이해도 확인

1. Lock으로 공용 예산을 보호하면서 모델 호출 시간을 임계 구간에 포함하면 어떤 결과가 생기는가?
2. Task 실행 성공과 통합 성공에 서로 다른 증거를 요구해야 하는 이유는 무엇인가?

## 13. 완료 체크리스트

- [ ] Supervisor, Context 격리, Worktree 관리를 구현했다.
- [ ] 병렬성과 통합 충돌 테스트를 실제 실행했다.
- [ ] 통합 결과와 정리 상태를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- 구조적 동시성, synchronization primitive와 취소 전달을 확인한다. [asyncio TaskGroup](https://docs.python.org/3.12/library/asyncio-task.html#task-groups) · [asyncio synchronization](https://docs.python.org/3.12/library/asyncio-sync.html)
- Git checkout 분리와 충돌 시퀀스 제어를 확인한다. [git worktree](https://git-scm.com/docs/git-worktree) · [git cherry-pick](https://git-scm.com/docs/git-cherry-pick)
- Codex의 공개 Worktree 흐름과 PyCodex의 실습용 Worker checkout을 비교한다. [OpenAI Worktrees](https://learn.chatgpt.com/docs/environments/git-worktrees)

## 15. 심화 과제

Task별 비용 예산과 동적 큐 우선순위를 비교한다. 자동 merge conflict 해결은 실패 fixture에서 증거를 모아 실제로 필요한 경우 도입한다.
