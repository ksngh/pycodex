# 실행 흐름

아래 흐름은 Day 15의 목표 상태다. 도입 날짜는 [레이어별 책임](layer-responsibilities.md)에 있다.

## Agent Loop Sequence Diagram

```mermaid
sequenceDiagram
    actor U as User
    participant C as CLI
    participant A as Agent Core
    participant X as Context Builder
    participant M as ModelClient
    participant T as Dispatcher
    participant G as Completion Gate
    U->>C: run 또는 resume
    C->>A: Run과 의존성 전달
    loop 예산과 상태가 허용하는 동안
        A->>X: 현재 입력 창 생성
        X-->>A: instructions와 Input Items
        A->>M: 응답 요청
        M-->>A: Output Items와 Usage
        alt Function Call을 포함한 응답
            A->>T: 완결된 인자를 가진 호출 전달
            T-->>A: call_id가 포함된 결과
        else 최종 응답 후보
            A->>G: 현재 Workspace의 검증 근거 검사
            G-->>A: 통과 또는 부족한 조건
        end
    end
    A-->>C: 상태, 종료 사유, 근거 식별자
    C-->>U: 결과와 종료 코드
```

## Tool Execution Flow

```mermaid
flowchart LR
    call["ToolCall"] --> validation["Registry 조회와 schema 검증"]
    validation --> policy{"Permission"}
    policy -->|승인 필요| approval{"일치하는 사용자 승인"}
    policy -->|허용| pre["PreToolUse"]
    approval -->|승인| pre
    policy -->|차단| result["ToolResult"]
    approval -->|거절 또는 만료| result
    pre -->|계속| run["제한된 실행기"]
    pre -->|중단| result
    run --> post["PostToolUse 및 결과 정제"]
    post --> result
```

승인은 검증된 인자와 작업 범위에 묶인다. 사용자 응답 이후 실제 실행 조건이 바뀌었는지 다시 검사한다. 쓰기와 외부 효과는 Day 12부터 intent를 먼저 저장한다.

## MCP Integration Flow

```mermaid
sequenceDiagram
    participant H as PyCodex Host
    participant C as SDK Client
    participant S as 등록된 로컬 MCP Server
    participant R as Tool Registry
    H->>C: async context 진입
    C->>S: 버전과 Capability 탐색
    C-->>H: protocol_version과 server_capabilities
    C->>S: tools/list
    S-->>C: 여러 페이지의 tool schema
    H->>R: 허용된 도구에 namespace 부여
    H->>R: 검증과 정책 통과 후 dispatch
    R->>C: call_tool에 원래 이름과 인자 전달
    C->>S: tools/call
    S-->>C: content와 structured_content 또는 오류
    C-->>H: 정규화할 결과
    H->>C: async context 종료
```

Client v2는 최신 프로토콜을 탐색하고 이전 서버에서는 handshake로 내려간다. 구체 모델과 버전은 [Day 8](../curriculum/day-08-mcp-integration.md)에 있다.

## Multi-Agent Orchestration Flow

```mermaid
flowchart TD
    plan["검증된 Plan"] --> scheduler["Graph ready set"]
    scheduler --> supervisor["Supervisor와 Semaphore"]
    supervisor --> workerA["Worker A / Context A / Worktree A"]
    supervisor --> workerB["Worker B / Context B / Worktree B"]
    workerA --> results["TaskResult와 커밋 ID"]
    workerB --> results
    results --> merge["별도 통합 Worktree에서 순차 적용"]
    merge --> gate["충돌 검사와 최종 검증"]
    results --> scheduler
```

두 작업의 성공 기준은 해당 Task 결과를 채택하는 시점에 적용한다. 공통 브랜치의 성공은 통합과 검증 뒤 결정한다.

## Session Persistence Flow

```mermaid
flowchart LR
    runtime["Runtime 상태 전이"] --> txn["SQLite 트랜잭션"]
    txn --> state["Event와 Checkpoint 저장"]
    state --> export["정제된 JSONL export"]
    state --> load["재시작 시 마지막 커밋 복원"]
    load --> check{"미확정 실행 intent"}
    check -->|없음| resume["안전한 경계에서 계속"]
    check -->|있음| reconcile["증거 확인 후 조정 또는 보류"]
    reconcile --> resume
```

## Reliability 및 Evaluation Flow

```mermaid
flowchart LR
    runtime["Run과 Tool lifecycle"] --> hooks["Hooks"]
    hooks --> trace["Trace, Span, Metrics"]
    workspace["Workspace 및 테스트 출력"] --> evidence["Verification Evidence"]
    evidence --> gate["Completion Gate"]
    gate --> runtime
    runtime --> result["변경 결과와 실행 이력"]
    result --> grader["독립 Deterministic Grader"]
    trace --> comparison["조건별 비교"]
    grader --> comparison
```

[설계 결정](design-decisions.md) · [Day 13](../curriculum/day-13-verification-hooks.md) · [Day 14](../curriculum/day-14-evaluation-observability.md)
