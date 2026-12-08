# Day 15 · Final Integration

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

작은 Python 프로젝트 사본에서 버그를 찾고 한 부분을 수정해 제한 환경에서 테스트한다. 실행 상태·승인·근거를 CLI에 표시하고 Session을 재시작해 결과를 조회한다. MCP, 병렬 Worker, Verification과 Evaluation이 같은 Harness 경계를 사용하는지 확인한다.

## 2. 선행 지식

[Day 8](day-08-mcp-integration.md)의 MCP, [Day 9](day-09-security-sandbox.md)의 승인·Docker, [Day 10–11](day-11-multi-agent.md)의 Plan/Worktree, [Day 12](day-12-persistence-recovery.md)의 Resume, [Day 13–14](day-14-evaluation-observability.md)의 Gate/Eval을 연결한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    config["02 Configuration"] --> cli["01 CLI"]
    cli --> plan["11 Orchestration"]
    plan --> agent["04 Agent Core"]
    agent --> ctx["05 Context"]
    knowledge["06 Instructions"] --> ctx
    agent --> model["03 Model Interface"]
    agent --> tools["07 Tool Execution"]
    tools --> security["09 Security"]
    security --> workspace["08 Workspace"]
    security --> mcp["10 MCP"]
    agent --> session["12 Persistence"]
    agent --> gate["13 Reliability"]
```

## 4. 핵심 개념

- Streaming은 텍스트와 상태를 점진적으로 표시하는 I/O 기능이다. `AsyncOpenAI`에서 `await client.responses.create(..., stream=True)`를 열어 `async for`로 이벤트를 소비한다. 텍스트 delta는 표시용이고, ToolCall은 완결된 항목과 성공 상태의 응답을 검증한 뒤에만 Dispatcher에 넘긴다. [Responses streaming events](https://developers.openai.com/api/reference/resources/responses/streaming-events)
- CLI Presenter는 모델 텍스트, 승인 대기, 도구 실행, Gate 통과 또는 보류를 구분한다. 모델 스트림이 끊겼을 때 성공을 출력하거나 부분 인자로 도구를 실행하면 UI와 실제 상태가 불일치한다.
- E2E test는 CLI 진입에서 작업 결과와 상태 저장까지를 모은다. scripted backend가 자연어 응답을 제공해도 실제 검색, patch, 테스트, 근거·복구 동작은 결과물로 검사한다.
- 완료 보고는 수정 경로, 테스트 명령, Evidence ID, Session/Run ID, 실패 또는 미실행 상태를 포함한다. 계획·통합 성공은 충돌 검사와 해당 Workspace의 Verification 이후 결정한다.

## 5. 필요한 Python 문법

`async for`는 비동기 iterator의 다음 항목을 await한다. Java의 event Publisher 구독과 비슷하게 UI가 이벤트를 소비하지만, Tool의 실행 시점은 Runtime 상태 전이가 결정한다.

```python
async def display(events) -> None:
    async for event in events:
        print(type(event).__name__)
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `cli.py` | `run`, `resume`, `session list`, `eval` 조립. `--stream`, `--parallel`을 run에 연결 |
| `openai_model.py`, `scripted_model.py` | `ModelStreamEvent`를 렌더링 경로로 전달하고 최종 `ModelReply`를 Runtime에 전달 |
| `agent.py`, `supervisor.py`, `verification.py` | 실행 상태·통합 후 검증·예산 제어 |
| `tests/test_e2e.py`, `tests/fixtures/discount_project/` | 사본에서 할인 경계 오류를 재현하고 독립 테스트의 결과를 증거로 확인 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    actor U as User
    participant C as CLI
    participant A as Runtime
    participant D as Dispatcher
    participant V as Verifier
    participant S as SessionStore
    U->>C: fixture 버그 수정 요청
    C->>A: Workspace와 backend와 Run 설정
    A-->>C: 스트림과 상태 이벤트
    A->>D: 검색, MCP, 변경 도구 또는 Worker 결과
    D-->>C: 승인 필요 상태
    U-->>C: 승인 범위 확인
    D-->>A: 변경 결과
    A->>V: 사후 테스트 및 Gate
    V-->>A: Evidence와 판정
    A->>S: 완료 또는 보류 checkpoint
    C-->>U: diff, 검증, Run ID
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. Streaming과 CLI | `openai_model.py`, `cli.py`, `tests/test_e2e.py`. async iterator의 delta는 Rich에 표시하고, 완료 응답에서만 도구 요청을 채택한다. 예외·EOF 시 Run 실패 상태 및 checkpoint를 처리한다. | 쪼개진 텍스트와 call → 텍스트 표시, 승인 후 도구 한 번 실행 | `uv run pytest -q tests/test_e2e.py -k stream` |
| 2. 단일 Run 통합 | `cli.py`, `tests/fixtures/discount_project/`, `tests/test_e2e.py`. 사본에서 경계 조건 수정, 승인, Sandbox 테스트, 실제 Evidence, SQLite 저장을 연결한다. 새 프로세스에서 저장한 Run을 조회·재개한다. | 버그 있는 할인 프로젝트 → 실패 재현, 최소 diff, 승인된 검사 통과 및 저장 | `uv run pytest -q tests/test_e2e.py -k bugfix -m 'not docker and not live'` |
| 3. 전체 연결 | `supervisor.py`, `cli.py`, `tests/test_e2e.py`. MCP 읽기 전용 보조 조사와 독립 Task의 worktree 결과를 통합 후 검증한다. 최종 실행과 trace를 평가 리포트에 연결한다. | 독립 두 Task 결과 → 통합에서 검증. 충돌이나 승인 거절 → 보류/실패 | `uv run pytest -q tests/test_e2e.py -k orchestration -m 'not docker and not live'`, `uv run pycodex eval --backend scripted` |

## 9. 힌트

1. **Hint 1** · 단일 scripted 경로에서 파일 변경과 실제 검사 결과를 먼저 확인한다.
2. **Hint 2** · stream terminal event, `call_id`, Rich 출력과 종료 코드, Session checkpoint, Worktree commit, Evidence ID를 연결한다.
3. **Hint 3** · CLI 파싱 → 연결 범위 조립 → 작업·승인·검증 → durable 저장 → 안전한 종료 또는 복원 → trace 리포트 순서다.

## 10. 테스트 및 검증

- **Scripted E2E** · `uv run pytest -q -m 'not docker and not live'`. CLI, 실패 재현, 사본의 정확한 diff, 프로세스 경계의 조회/Resume, 제한된 승인과 완료 상태를 확인한다. 중단된 stream에 부분 인자만 있으면 도구 호출 횟수는 0이어야 한다. 병렬 성공, 충돌, 도구 거절을 각각 실행한다. 단위 테스트에서 Mock으로 검증한 실행기와 실제 통합에서 사용한 실행기의 차이를 기록한다.
- **실제 Docker E2E** · 로컬 이미지와 daemon 준비 후 `uv run pytest -q tests/test_e2e.py -m docker`. fixture의 원래 실패를 재현하고 수정 후 승인된 실제 테스트가 통과하는지, 완료 근거가 정확한지, 원본 checkout이 유지됐는지 확인한다.
- **Live 선택** · 인증정보를 환경에 주입하고 실습 프로젝트의 임시 Git 사본과 별도 상태 디렉터리를 준비한다. 모델과 요청 상한을 확인하고, 예시의 경로를 실제 사본으로 바꾼다. 두 번째 명령은 로컬 조회이고, 세 번째는 출력된 Run ID를 사용한다.
  ```bash
  uv run pycodex run "할인 경계 버그를 수정하고 승인된 테스트를 실행해" --backend openai --workspace /tmp/pycodex-discount --state-dir /tmp/pycodex-state --stream --mcp-demo
  uv run pycodex session list --state-dir /tmp/pycodex-state
  uv run pycodex resume RUN_ID --state-dir /tmp/pycodex-state
  ```
  이미 완료된 Run의 `resume`은 저장된 결과만 반환한다. 중단된 Run은 남은 예산과 승인 조건을 확인한다. 실제 API/Docker 시험을 생략한 경우 해당 범위를 미검증으로 기록한다.

## 11. 디버깅 가이드

CLI 중간 출력과 최종 상태가 다르면 모델 stream 상태와 Gate 이벤트를 비교한다. Resume 시 ID를 찾지 못하면 state dir와 SQLite 파일을 확인한다. 통합 후 Evidence가 무효라면 fingerprint가 Worker checkout에 매여 있는지 확인한다.

## 12. 이해도 확인

1. [13개 레이어](../architecture/layer-responsibilities.md)를 버그 수정 Run의 입력, 도구 실행, 검증, 재시작 순서로 설명할 수 있는가?
2. 통합 성공, verified 테스트, Run 완료 사이에 어떤 상태와 증거를 두어야 하는가?

## 13. 완료 체크리스트

- [ ] 패키지 CLI에서 streaming, 승인, 실행 상태, Session 명령을 실행했다.
- [ ] 소규모 Python 프로젝트 사본에서 버그 수정, 테스트, 세션 저장과 결과 보고를 확인했다.
- [ ] MCP 호출, 병렬 Worktree 통합, Gate, 평가 요약을 확인했다.
- [ ] 실행한 명령·근거와 미검증 범위를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- 응답 완료 이벤트와 Function Call argument delta를 구분하고 async API 사용법을 확인한다. [OpenAI streaming guide](https://developers.openai.com/api/docs/guides/streaming-responses) · [Streaming event reference](https://developers.openai.com/api/reference/resources/responses/streaming-events)
- CLI 테스트로 출력과 종료 코드가 함께 확인되는 방식과 terminal rendering을 읽는다. [Typer testing](https://typer.tiangolo.com/tutorial/testing/) · [Rich Live display](https://rich.readthedocs.io/en/stable/live.html)

## 15. 심화 과제

실패가 관측된 병목 하나를 고르고 변경 전후의 비교 실험을 계획한다. 여러 프로젝트의 공통 경로를 확인한 다음에만 배포와 플러그인 확장을 고려한다.
