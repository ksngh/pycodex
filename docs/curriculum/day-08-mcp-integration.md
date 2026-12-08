# Day 8 · MCP Integration

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

MCP Python SDK Client로 신뢰한 로컬 stdio 서버 하나를 연결한다. Capability와 tool 목록을 확인한 다음 `mcp_demo_title_case`를 Registry에 추가하고, 기존 Agent Loop로 실행 결과를 연결한다.

## 2. 선행 지식

[Day 2](day-02-function-calling.md)의 Tool 계약, [Day 3](day-03-agent-core.md)의 async 실행 수명, [Day 7](day-07-instruction-knowledge.md)의 출처 신뢰를 사용한다. Day 4의 Workspace 경로 제한은 파일 도구에도 계속 적용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    host["PyCodex Host"] --> tools["07 Tool Execution"]
    policy["09 Security: 승인된 서버 설정"] --> mcp["10 Integration"]
    tools --> mcp
    mcp --> server["로컬 stdio MCP Server"]
```

## 4. 핵심 개념

- Host는 모델·UI·정책을 묶고, SDK Client는 해당 Server와의 transport 및 프로토콜 메시지를 관리한다. stdio는 로컬 subprocess의 stdin/stdout에 JSON-RPC를 전달하고, Streamable HTTP는 HTTP endpoint를 쓴다. stdio 로그는 stderr로 보내 프로토콜 스트림을 보존한다.
- 문서 확인 기준일은 2026-12-08이다. 실습은 `mcp==2.3.0`의 high-level `Client`와 `2026-07-28` 프로토콜을 기준으로 한다. `async with Client(params)` 진입 후 `protocol_version`과 `server_capabilities`를 읽는다. 현대 stdio 경로에서 SDK는 `server/discover`로 탐색하고 요청별 metadata를 사용한다. `2025-11-25` 이하 서버와 연결할 때 초기화 기반 프로토콜을 SDK가 협상하고 `initialize`, `notifications/initialized` 흐름을 처리한다. [MCP v2.3.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.3.0) · [현대 버전 호환](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) · [이전 Lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- Capability는 기능 지원 여부이고 사용 승인은 Host 정책이 결정한다. `tools/list` 결과의 schema와 설명을 그대로 권한으로 사용하지 않는다. 이 실습은 확인한 순수 함수 한 개의 schema를 로컬 Pydantic 모델과 대조하고, 더 복잡한 JSON Schema는 확장 대상으로 남긴다.
- Tool은 호출할 동작, Resource는 읽을 데이터 URI, Prompt는 서버가 제공하는 템플릿이다. 최소 구현은 Tool만 모델에 제공하고 Resource나 Prompt의 본문도 외부 출처의 데이터로 다룬다.

## 5. 필요한 Python 문법

`async with`는 비동기 연결의 진입·종료를 관리한다. Spring의 bean lifecycle과 비교하면 초기화/정리 책임을 어느 객체가 소유하는지 결정하는 부분이 비슷하다. `AsyncExitStack`은 여러 자원을 나중에 한꺼번에 닫는 확장에 쓴다.

```python
from contextlib import AsyncExitStack

async def inspect(resource) -> None:
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(resource)
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `mcp_adapter.py` | `McpAdapter.discover(client) -> list[ToolDefinition]`, `McpAdapter.invoke(client, name, validated_args) -> ToolResult`는 async |
| `tests/fixtures/mcp_demo_server.py` | SDK `MCPServer`의 고정 stdio 진입점과 `title_case(text)` 순수 함수 |
| `cli.py`, `tools.py` | `run --mcp-demo`에서 연결을 소유하고 알려진 Tool의 namespace를 역매핑 |
| `tests/test_mcp_adapter.py` | 가짜 연결과 실제 로컬 stdio 통합을 각각 포함 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    participant H as Host
    participant C as SDK Client
    participant S as Local Server
    H->>C: StdioServerParameters로 진입
    C->>S: server/discover 또는 호환 초기화
    H->>C: Capability 확인 후 list_tools
    C->>S: tools/list
    S-->>H: 도구 정의
    H->>C: 규칙 검사 후 call_tool
    C->>S: tools/call
    S-->>H: content, structured_content, is_error
    H->>C: async context 종료
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 연결과 발견 | `mcp_adapter.py`, local fixture. 기존 Python 실행 파일과 고정 fixture 경로를 사용한다. 모델은 서버 명령·인자를 선택할 수 없고 키는 전달하지 않는다. | stdio 연결 → 버전, tools capability, `title_case` | `uv add "mcp==2.3.0"`, `uv run pytest -q tests/test_mcp_adapter.py -k stdio` |
| 2. Adapter 연결 | `mcp_adapter.py`, `tools.py`. `await client.list_tools()`의 entries와 cursor를 처리하고 schema가 맞는 허용 이름만 등록한다. `await client.call_tool(name, arguments)` 결과를 정제한다. | `text="hello world"` → `Hello World`. `is_error`나 연결 오류 → 실패 | `uv run pytest -q tests/test_mcp_adapter.py -k adapter` |
| 3. Loop 사용 | `cli.py`, `scripted_model.py`. `async with` 연결 범위 안에서 Runtime을 실행하고 종료 때 리소스를 정리한다. | scripted call → 같은 OpenAI 형식 `call_id`의 output | `uv run pycodex run "제목 대문자 변환" --backend scripted --mcp-demo` |

## 9. 힌트

1. **Hint 1** · 서버 도구의 정의와 실제 등록 권한을 따로 검사한다.
2. **Hint 2** · v2 `StdioServerParameters`, `client.server_capabilities`, `result.next_cursor`, `TextContent`, `result.is_error`를 확인한다.
3. **Hint 3** · 연결 → version/Capability → 목록 수집 → allowlist/schema 검사 → alias 등록 → dispatch → 결과 정제 → 연결 종료 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_mcp_adapter.py -k 'not stdio'`. Capability 없음, 잘못된 schema, namespace 충돌, 중복 cursor, `is_error`, timeout을 검증한다.
- **로컬 통합** · `uv run pytest -q tests/test_mcp_adapter.py -k stdio`. 서버 fixture에서 version과 결과를 확인하고 연결 종료 후 프로세스가 정리되는지 검증한다.
- **Live API** · 불필요하다. stdio 통합은 실제 로컬 프로세스를 실행한다.

## 11. 디버깅 가이드

`Client must be used within an async context manager`가 나오면 호출이 context 밖에 있는지 확인한다. 핸드셰이크 지연은 고정 진입점의 transport, stdout 잡음, SDK·프로토콜 버전과 stderr를 확인한다. Tool 결과가 비어 있으면 text content와 structured content의 형태를 확인한다.

## 12. 이해도 확인

1. `tools/list`에 나타난 새 이름을 곧바로 모델에게 제공하면 어떤 정책 확인이 빠지는가?
2. v2 Client 연결 단계에서 버전을 관측하는 것과 v1의 `initialize()`를 직접 호출하는 것은 어떻게 다른가?

## 13. 완료 체크리스트

- [ ] 고정 stdio 프로세스와 SDK Adapter를 연결했다.
- [ ] protocol version과 Capability를 확인하고 Registry 경유 호출을 검증했다.
- [ ] Mock과 stdio 통합 결과를 [진행 기록](../learning/progress.md)에 별도로 남겼다.

## 14. 공식 참고 자료

- v2의 Client와 결과 형태, 기능 탐색을 확인한다. [MCP SDK Client](https://py.sdk.modelcontextprotocol.io/client/) · [Client transports](https://py.sdk.modelcontextprotocol.io/client/transports/)
- 버전 협상과 이전 서버 동작을 비교한다. [SDK v2 변경사항](https://py.sdk.modelcontextprotocol.io/whats-new/) · [MCP 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)

## 15. 심화 과제

승인된 테스트 endpoint에서 Streamable HTTP와 인증을 별도로 검증한다. 원격 Resource/Prompt는 출처, 크기, 사용자 승인에 관한 정책을 준비한 후 추가한다.
