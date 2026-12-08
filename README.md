# PyCodex

Java/Spring 개발자가 Python으로 Coding Agent Harness를 직접 구현하는 학습 프로젝트입니다. OpenAI Responses API를 호출하는 CLI에서 시작해 도구 실행, Context 관리, MCP, 병렬 작업, 세션 복구, 검증과 평가까지 확장합니다.

Python 3.12와 `uv`를 사용합니다. 하루 2–3시간을 기준으로 준비 과정부터 순서대로 실습합니다. 각 날짜 문서에는 구현 단계, 힌트, 테스트 명령과 완료 조건이 있습니다. [상세 일정](docs/curriculum/README.md) · [현재 진행 상황](docs/learning/progress.md) · [13개 레이어 아키텍처](docs/architecture/overview.md)

## 커리큘럼

| 날짜 | 실습 목표 | 작업 브랜치 |
| --- | --- | --- |
| [Day 0](docs/curriculum/day-00-project-setup.md) | Python 환경, 패키지, CLI와 pytest 준비 | `codex/day-00-project-setup` |
| [Day 1](docs/curriculum/day-01-model-interface.md) | Responses API와 비동기 Model Client | `codex/day-01-model-interface` |
| [Day 2](docs/curriculum/day-02-function-calling.md) | Function Calling, 도구 등록과 인자 검증 | `codex/day-02-function-calling` |
| [Day 3](docs/curriculum/day-03-agent-core.md) | Agent Loop, 상태 전이, 실행 예산과 취소 | `codex/day-03-agent-core` |
| [Day 4](docs/curriculum/day-04-file-shell-tools.md) | 실습 Workspace의 파일 작업과 고정 명령 | `codex/day-04-file-shell-tools` |
| [Day 5](docs/curriculum/day-05-workspace-intelligence.md) | ripgrep, Python AST, Unified Diff | `codex/day-05-workspace-intelligence` |
| [Day 6](docs/curriculum/day-06-context-engineering.md) | Context 선택, 토큰 예산과 Compaction | `codex/day-06-context-engineering` |
| [Day 7](docs/curriculum/day-07-instruction-knowledge.md) | AGENTS.md 탐색과 Skill 활성화 | `codex/day-07-instruction-knowledge` |
| [Day 8](docs/curriculum/day-08-mcp-integration.md) | 로컬 MCP 서버를 Tool Registry에 연결 | `codex/day-08-mcp-integration` |
| [Day 9](docs/curriculum/day-09-security-sandbox.md) | Permission, 사용자 승인, Docker Sandbox | `codex/day-09-security-sandbox` |
| [Day 10](docs/curriculum/day-10-planning-scheduling.md) | Structured Outputs로 작업을 나누고 DAG로 실행 | `codex/day-10-planning-scheduling` |
| [Day 11](docs/curriculum/day-11-multi-agent.md) | asyncio 기반 병렬 Worker와 Git Worktree | `codex/day-11-multi-agent` |
| [Day 12](docs/curriculum/day-12-persistence-recovery.md) | SQLite, JSONL, Checkpoint와 Resume | `codex/day-12-persistence-recovery` |
| [Day 13](docs/curriculum/day-13-verification-hooks.md) | Hooks, 검증 근거, Completion Gate | `codex/day-13-verification-hooks` |
| [Day 14](docs/curriculum/day-14-evaluation-observability.md) | Trace 수집과 Harness·Skill 평가 | `codex/day-14-evaluation-observability` |
| [Day 15](docs/curriculum/day-15-final-integration.md) | CLI 통합과 소규모 프로젝트의 버그 수정 검증 | `codex/day-15-final-integration` |

## 브랜치 사용

`main`에는 공통 문서와 검증을 마친 실습을 모읍니다. 당일 구현과 테스트는 표에 적힌 브랜치에서 진행합니다. 하루 실습을 검증한 뒤 `main`에 병합하고, 그 `main`에서 다음 날 브랜치를 만듭니다. 이렇게 하면 Day 1은 Day 0의 패키지와 CLI를 이어서 사용할 수 있습니다.
