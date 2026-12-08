# Day 12 · Persistence & Recovery

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

SQLite에서 Session·Turn·Run의 상태, Event와 Checkpoint를 저장한다. 프로세스를 재시작한 뒤 안전한 경계에서 재개하고 미확정 도구 실행은 조정한다. 조회용 JSONL을 내보낸다.

## 2. 선행 지식

[Day 3](day-03-agent-core.md)의 전이·예산, [Day 6](day-06-context-engineering.md)의 이력 그룹, [Day 11](day-11-multi-agent.md)의 작업 ID와 통합 정보를 사용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    cli["01 Session 명령"] --> agent["04 Agent Core"]
    agent --> storage["12 Persistence: SQLite"]
    storage --> export["정제된 JSONL"]
    orchestration["11 Orchestration"] --> storage
```

## 4. 핵심 개념

- Session은 지속되는 작업 단위이며 최소 구현에서 하나의 대화 Thread를 가진다. Turn은 사용자 요청과 그 결과의 묶음이고 Run은 그 Turn의 실행 상태다. 동일 Run을 재개할 때에는 시도 번호를 남기며 별도 재시도 Run은 기존 Run을 참조할 수 있다.
- Event는 이미 일어난 사실을, Snapshot은 한 시점의 상태를, Checkpoint는 다시 시작할 수 있도록 커밋된 상태를 담는다. 한 SQLite transaction에 Event와 Checkpoint를 함께 커밋하면 일부만 반영되는 경우를 줄인다.
- WAL은 reader와 writer의 동시성을 개선하고 SQLite checkpoint는 WAL을 DB에 반영하는 작업을 가리킨다. 애플리케이션의 Run Checkpoint와 별개다. SQLite에는 동시에 한 writer만 커밋할 수 있으므로 트랜잭션을 짧게 하고 갱신을 직렬화한다. [SQLite WAL](https://www.sqlite.org/wal.html)
- DB와 filesystem/MCP의 부작용은 하나의 SQLite transaction으로 같이 커밋할 수 없다. 부작용 전 intent, 완료 후 outcome을 기록한다. intent만 남으면 파일 before/after digest 또는 확인 가능한 artifact로 조정하고 불명확한 상태는 `NEEDS_RECONCILIATION`으로 보류한다.
- JSONL은 조회·평가용 export다. SQLite를 복구 기준으로 삼고 완료 이벤트를 재전송할 수 있게 안정적인 event sequence를 둔다. 도구 결과 자료는 Session에 연결한 보호된 artifact에 둘 수 있고 secret이 포함된 payload는 저장 범위에서 제외한다.

## 5. 필요한 Python 문법

`sqlite3`의 parameter binding으로 값을 전달한다. `with connection`은 트랜잭션 종료를 관리하고, 연결 수명은 `close()`나 별도 context로 관리한다. Python 3.12의 transaction 설정을 명시한다. WAL을 쓰는 경우에는 트랜잭션 밖에서 활성화 상태를 확인한다. Spring의 `@Transactional`과 비교할 때 DB에 커밋되는 범위와 filesystem 효과의 범위를 구별한다. macOS·Linux 실습에서는 `fcntl.flock`을 사용해 동일 Run의 두 프로세스가 실행을 동시에 소유하지 않게 한다.

```python
import json

line = json.dumps({"event_type": "checkpoint", "sequence": 3})
assert json.loads(line)["sequence"] == 3
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `session_store.py` | `SessionStore.commit_event_and_checkpoint(run_id, event, snapshot) -> int`, `load(run_id) -> Checkpoint`. PK, FK, 고유 시퀀스와 실행 소유권 |
| `recovery.py` | `reconcile(checkpoint, workspace) -> ResumeDecision`; pending intent·commit/파일 근거·환경 검사 |
| `cli.py`, `agent.py` | `run --state-dir PATH`, `session list --state-dir PATH`, `resume RUN_ID --state-dir PATH` |
| `tests/test_session_store.py`, `tests/test_recovery.py` | 트랜잭션, 중단·재시작, 중복 실행, JSONL 내보내기 |

Checkpoint에는 schema version, session/turn/run 식별자, 활성 상태, 남은 예산, 다음 예정 단계, 원본 Workspace 식별자와 안전하게 보관한 Context를 포함한다. 저장 가능한 Context는 실습 fixture 데이터로 한정하고 정제 후 원본의 재생 의미가 달라지는 경우 자동 재개를 보류한다.

## 7. 실행 흐름

```mermaid
sequenceDiagram
    participant A as Agent
    participant D as SQLite
    participant W as Workspace
    A->>D: intent와 checkpoint commit
    A->>W: 작업 수행
    A->>D: outcome과 checkpoint commit
    Note over A,D: 프로세스 재시작
    A->>D: 마지막 커밋 상태와 미확정 intent 요청
    D-->>A: Snapshot과 Event
    A->>W: 필요한 파일 또는 commit 근거 확인
    W-->>A: 현재 상태
    A->>D: 재개 또는 조정 필요 상태 기록
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. durable 저장 | `session_store.py`, `tests/test_session_store.py`. session/turn/run/event/checkpoint 테이블을 만든다. WAL과 FK 활성화, 고유 시퀀스 및 중복 이벤트 처리, rollback을 확인한다. | 상태 전이 → event와 snapshot 동시 커밋 | `uv run pytest -q tests/test_session_store.py` |
| 2. Resume | `recovery.py`, `agent.py`, `cli.py`. 예산과 작업 입력을 복원한다. `run`과 `resume`은 동일한 Run 잠금을 실행 수명 동안 보유하며 강제 종료 시 OS가 잠금을 해제한다. 연결 및 Workspace 변경 시 다시 검사한다. | 중단된 mock Run → 다음 안전 상태로 진입 | `uv run pytest -q tests/test_recovery.py -k resume` |
| 3. 효과 조정·export | `recovery.py`, `session_store.py`. 부작용 작업의 idempotency key와 intent를 먼저 남긴다. DB에서 정제된 JSONL을 시퀀스 순서로 생성한다. | 결과 직전 강제 중단 → 상태 확인·보류, 재생성된 JSONL의 이벤트 순서 일치 | `uv run pytest -q tests/test_recovery.py -k 'reconcile or export'` |

동일 가공 작업의 복구를 여러 번 실행해도 상태나 파일 효과가 중복되지 않는지 확인한다. 외부 도구가 확인 API나 멱등 키를 제공하는 경우에만 그 보장을 활용한다.

## 9. 힌트

1. **Hint 1** · crash 경계를 효과 전, 효과 후, outcome 커밋 후로 나눈다.
2. **Hint 2** · event sequence, unique idempotency key, 짧은 transaction, file hash, optimistic version을 검토한다.
3. **Hint 3** · 최신 커밋 로드 → workspace와 소유권 확인 → pending intent 조정 → 예산/입력 복원 → 새 전이 커밋 순서다.

## 10. 테스트 및 검증

- **로컬·Mock** · `uv run pytest -q tests/test_session_store.py tests/test_recovery.py`. 정상 저장, 중간 rollback, concurrent Run claim, 고유 이벤트 위반, JSONL 재생성을 확인한다.
- **프로세스 경계** · fixture 실행을 별도 프로세스에서 Checkpoint 전후로 중단하고 같은 DB를 읽는 새 실행으로 재개한다. 이미 기록된 작업이 중복 수행되지 않고 미확정 효과에 안전한 대응이 있어야 한다.
- **Live API** · 필요한 단계에서 scripted history를 사용한다. 기존 요청을 재현할 수 없는 경우는 명시적으로 보류하도록 검증한다.

## 11. 디버깅 가이드

`database is locked`가 나면 transaction이 블로킹 작업을 포함하는지 확인한다. 마지막 출력은 존재하는데 DB에 없다면 intent와 outcome 커밋 사이의 중단을 재현한다. export 중복이 있으면 Run ID와 이벤트 고유키로 추적한다.

## 12. 이해도 확인

1. SQLite transaction으로 파일 변경과 checkpoint를 동시에 보장할 수 없는 이유는 무엇인가?
2. intent만 남은 실행에서 재개할 수 있는 증거와 사람이 판단해야 하는 경우를 각각 설명할 수 있는가?

## 13. 완료 체크리스트

- [ ] SQLite와 JSONL 내보내기를 구현했다.
- [ ] 프로세스 재시작과 crash 시나리오를 실제 실행했다.
- [ ] 미해결 intent와 테스트 결과를 [진행 기록](../learning/progress.md)에 기록했다.

## 14. 공식 참고 자료

- parameter binding, transaction 제어, 연결 수명과 동시성 옵션을 확인한다. [Python sqlite3](https://docs.python.org/3.12/library/sqlite3.html)
- WAL 동작과 checkpoint, reader/writer 한계를 확인한다. [SQLite WAL](https://www.sqlite.org/wal.html)
- Unix 파일 잠금의 획득과 충돌 처리를 확인한다. [Python fcntl](https://docs.python.org/3.12/library/fcntl.html#fcntl.flock)
- 여러 곳에서 사용할 수 있는 line 단위 형식을 읽는다. [JSON Lines specification](https://jsonlines.org/)

## 15. 심화 과제

순수 Event Sourcing에서 schema version이 다른 이벤트를 재생해 상태를 재구성한다. 외부 시스템과의 조정 및 마이그레이션이 복구 범위를 넓힐 때 별도로 실험한다.
