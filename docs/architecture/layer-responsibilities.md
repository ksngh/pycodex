# 레이어별 책임

| 번호 | Layer | 입력 → 출력 | 책임과 경계 | 도입 |
| --- | --- | --- | --- | --- |
| 01 | Interface | 사용자 요청·승인 → 실행 이벤트·종료 코드 | Typer 명령, Rich 렌더링, 승인 응답. Runtime 상태는 이벤트에서 읽는다. | 0, 15 |
| 02 | Configuration & Environment | CLI 옵션·환경·기본값 → Settings | 우선순위, 필수 설정 검사, SDK 및 실행기 연결. 인증정보의 표시·저장을 차단한다. | 0–1 |
| 03 | Model Interface | ModelRequest → ModelReply | SDK 요청, 오류 매핑, Output Item 손실 없는 보관, Usage 및 Streaming 이벤트. | 1–2, 15 |
| 04 | Agent Core | Run 요청·reply·tool result → Run 상태·결과 | Loop, 상태 전이, 예산, 취소, 종료 사유. 모델 호출과 도구 실행을 순서대로 조정한다. | 3 |
| 05 | Context | turn·활성 지침·도구 결과 → ModelRequest input | 선택, 토큰 예산, 그룹 단위 Compaction 및 Working Memory. | 6 |
| 06 | Instruction & Knowledge | 실행 대상 경로·요청된 Skill → 지침과 출처 | 신뢰한 설정, 범위별 AGENTS.md, SKILL.md 메타데이터·활성화. | 7 |
| 07 | Tool Execution | ToolCall → ToolResult | Registry 조회, 인자 검증, 정책·Hook 호출, 오류 정규화, `call_id` 보존. | 2, 13 |
| 08 | Workspace Intelligence | 제한된 경로·검색어·패치 → 파일·symbol·변경 내역 | 경로 해석, 탐색, ripgrep, AST, diff 사전 점검 및 적용. | 4–5 |
| 09 | Security | 실행 계획·정책·승인 → 실행 허가 또는 차단 | 권한 결정, 작업 범위에 고정된 승인, 환경·프로세스 격리. | 4, 8–9 |
| 10 | Integration | 허용된 서버 설정·tool 호출 → 외부 응답 | MCP 연결 수명, Capability, namespace, 결과 매핑. 원격 실행 경계는 서버 운영 정책에 의존한다. | 8 |
| 11 | Orchestration | TaskSpec·의존성·예산 → Task 상태·통합 결과 | Plan 검증, DAG, Supervisor, Worker 수명, Worktree 관리. | 10–11 |
| 12 | Persistence | 상태 변경·이벤트·결과 식별자 → durable checkpoint | Session/Turn/Run, SQLite 트랜잭션, JSONL 내보내기, 재시작 조정. | 12 |
| 13 | Reliability | lifecycle event·Evidence·평가 케이스 → Gate 판정·Trace·비교 | Hook, 검증 근거와 유효성, Completion Gate, metrics, 독립 grader. | 13–14 |

[전체 구성도](overview.md) · [의존 관계](module-dependencies.md) · [실행 흐름](execution-flow.md)
