# 모듈 의존 관계

모듈은 필요한 날짜에만 추가한다. `src/pycodex/` 아래 파일 이름은 커리큘럼의 실습 기준이다. 화살표는 import 또는 생성 시점에 알려진 계약을 가리킨다.

```mermaid
flowchart TD
    cli["cli.py: 조립 지점"] --> config["config.py"]
    cli --> planner["planner.py / scheduler.py / supervisor.py"]
    cli --> agent["agent.py"]
    cli --> model["openai_model.py"]
    cli --> dispatch["tools.py"]
    cli --> adapters["workspace.py / search.py / patch.py / mcp_adapter.py"]
    cli --> storage["session_store.py"]
    cli --> verify["verification.py / trace.py"]
    planner --> agent
    planner --> worktrees["worktrees.py"]
    agent --> contract["model.py"]
    agent --> ctx["context.py"]
    agent --> dispatch
    ctx --> instruction["instructions.py / skills.py"]
    ctx --> contract
    model --> contract
    cli --> security["security.py / sandbox.py"]
    dispatch --> contract
    adapters --> dispatch
    security --> dispatch
    verify --> dispatch
    evals["evals.py"] --> agent
```

- `model.py`의 `ModelClient` Protocol과 DTO가 provider 경계를 정의한다. CLI는 `OpenAIModelClient` 또는 scripted 구현을 주입한다. Core와 Scheduler는 OpenAI SDK 타입의 동작을 호출하지 않는다. Adapter는 재전송에 필요한 Output Item을 경계 DTO의 payload로 보존한다.
- `tools.py`가 도구 DTO, Registry, Dispatcher와 실행 경계의 계약을 소유한다. CLI가 파일/MCP 도구 정의와 정책 및 Hook 콜백을 등록한다. `security.py`가 권한 정책을, `sandbox.py`가 실행 격리를 구현한다.
- `agent.py`에는 체크포인트 및 Gate 호출에 필요한 입력과 콜백 계약을 둔다. `session_store.py`, `verification.py`, `trace.py`의 구체 구현은 CLI에서 연결한다. `evals.py`는 같은 Runtime을 주입받고 별도 grader를 사용한다.
- CLI는 동기 엔트리에서 `asyncio.run`을 한 번 호출한다. 이벤트 루프 안에서 SDK I/O를 `await`하고, blocking 디스크/프로세스/SQLite 작업은 수명이 관리되는 worker thread에서 호출하거나 async subprocess를 사용한다. SQLite 연결은 같은 스레드 안에서 열고 사용한다.

[레이어별 책임](layer-responsibilities.md) · [설계 결정](design-decisions.md)
