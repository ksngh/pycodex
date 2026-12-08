# PyCodex 커리큘럼

Java/Spring 개발자가 Python으로 Coding Agent Harness를 직접 설계하고 구현하는 과정이다. Day 0 준비 과정과 Day 1–15 실습이 있으며, 하루 2–3시간씩 총 32–48시간을 기준으로 한다. 각 날짜는 이전 날짜의 실행 가능한 결과를 이어받는다. 확인 명령은 각 단계의 구현과 테스트를 작성한 뒤 실행한다.

이 저장소는 문서 작성 전 Git 초기화 상태였으며 첫 커밋과 애플리케이션 파일이 없었다. 시작 지점은 **Day 0의 1단계**다. [진행 기록](../learning/progress.md), [전체 아키텍처](../architecture/overview.md), [설계 결정](../architecture/design-decisions.md)을 함께 사용한다.

## 학습 일정

| 날짜 | 목표 | 직접 선행 | 시간 | 실행 결과 |
| --- | --- | --- | --- | --- |
| [Day 0](day-00-project-setup.md) | 패키지, CLI, pytest 준비 | Git 초기화 | 2시간 | `doctor`와 smoke test |
| [Day 1](day-01-model-interface.md) | Responses API와 내부 응답 계약 | 0 | 2.5시간 | `ask`의 scripted 응답과 선택적 API smoke |
| [Day 2](day-02-function-calling.md) | 순수 함수 등록·검증·호출 | 1 | 2.5시간 | `tool-demo`에서 한 차례 호출과 후속 응답 확인 |
| [Day 3](day-03-agent-core.md) | 반복 실행과 상태 전이 | 2 | 3시간 | `run`에서 여러 라운드와 종료 사유 확인 |
| [Day 4](day-04-file-shell-tools.md) | 실습용 파일 도구와 고정 명령 | 3 | 2.5시간 | 임시 Workspace 파일 수정 및 고정 명령 테스트 |
| [Day 5](day-05-workspace-intelligence.md) | 검색, AST, Unified Diff | 4 | 3시간 | 관련 함수 검색과 제한된 패치 적용 |
| [Day 6](day-06-context-engineering.md) | 토큰 예산과 로컬 Compaction | 3, 5 | 2.5시간 | 긴 fixture에서도 필수 Context와 예산 유지 |
| [Day 7](day-07-instruction-knowledge.md) | 지침 탐색과 Skill 활성화 | 5, 6 | 2.5시간 | 두 경로의 지침과 명시적 Skill 선택 확인 |
| [Day 8](day-08-mcp-integration.md) | MCP Client와 Registry 연결 | 2, 3, 7 | 2.5시간 | 로컬 stdio 서버의 순수 도구 호출 |
| [Day 9](day-09-security-sandbox.md) | Permission, Approval, Docker | 4, 5, 8 | 3시간 | 차단 경로와 격리된 정상 명령 확인 |
| [Day 10](day-10-planning-scheduling.md) | Plan 검증과 DAG 실행 | 3, 9 | 2.5시간 | 독립 작업 및 의존 실패의 상태 확인 |
| [Day 11](day-11-multi-agent.md) | asyncio 병렬 실행과 Worktree | 9, 10 | 3시간 | 분리된 두 작업의 결과 수집과 통합 검사 |
| [Day 12](day-12-persistence-recovery.md) | SQLite, JSONL, Checkpoint, Resume | 3, 6, 11 | 3시간 | 재시작 이후 상태 복원과 불명확한 작업 보류 |
| [Day 13](day-13-verification-hooks.md) | Hook, Evidence, Completion Gate | 9, 12 | 2.5시간 | 실패 테스트를 통과로 표시하지 않는 Gate |
| [Day 14](day-14-evaluation-observability.md) | Trace와 네 가지 조건 비교 | 12, 13 | 3시간 | 오프라인 비교 리포트와 선택적 실측 설계 |
| [Day 15](day-15-final-integration.md) | CLI 및 버그 수정 E2E | 8–14 | 3시간 | 버그 수정, 테스트, 재시작, 결과 보고 |

## 구현과 검증 순서

1. Day 0–3에서 설치 가능한 패키지, 모델 경계, 도구 계약, Agent Loop를 차례로 만든다. 외부 API 대신 정해진 응답을 반환하는 scripted backend를 기본 실습 경로로 둔다.
2. Day 4–9에서 실습용 Workspace를 다루고, Context를 제한하고, 신뢰 범위 안에서 Instruction과 MCP를 연결한다. Day 4–8의 프로세스 실행은 테스트 fixture와 코드에 고정된 동작을 사용하며 Day 9에서 Docker 실행 경계를 도입한다.
3. Day 10–12에서 순차 DAG 실행을 먼저 검증한 뒤 병렬 실행, Worktree, 재시작 복구를 연결한다.
4. Day 13–15에서 현재 작업 상태에 유효한 검증 근거를 요구하고, 실행을 측정하고, 실제 형태의 작은 프로젝트로 통합한다.

예시 명령은 저장소 루트에서 실행한다. `uv run pytest -m 'not docker and not live'`는 Docker와 OpenAI API 호출을 제외한 기본 검증이다. Day 1에 `live`, Day 9에 `docker` marker를 등록한다. 키는 환경에서만 주입한다. Docker나 로컬 MCP 프로세스가 필요한 검증은 각 날짜에 별도로 적었다. 해당 환경이 없으면 미실행으로 기록한다. 네트워크가 필요한 실측을 하기 전에 대상 모델의 접근 권한, 모델 ID, 호출 상한을 확인한다.

아키텍처와 파일 설계는 향후 학습에서 사용할 계약이다. 인터페이스를 직접 구현하고 SDK에는 HTTP, 직렬화, MCP transport와 프로토콜 처리처럼 검증된 기능을 위임한다. Python 표준 라이브러리를 먼저 사용한다. [모듈 의존 관계](../architecture/module-dependencies.md)

## 심화로 분리한 범위

| 주제 | 기본 과정 | 심화로 분리한 이유 |
| --- | --- | --- |
| Repository Map과 Call Graph | `rg` 및 Python AST의 파일 단위 symbol | 동적 호출, import, 여러 언어를 처리하려면 별도 분석 모델과 Tree-sitter 검증이 필요하다. |
| Retrieval과 Compaction | 파일 검색, 보호할 항목 선택, 결정적 요약 | Vector Database와 provider compaction은 품질·비용 평가 및 추가 의존성이 필요하다. |
| 원격 MCP | 명시적으로 등록한 로컬 stdio 서버 한 개 | Streamable HTTP 운영에는 인증, 네트워크 정책, pagination과 이질적 서버 조합 검증이 필요하다. |
| 실행 격리 | 신뢰한 fixture와 제한된 Docker profile | 다중 사용자 격리나 강한 적대적 코드 격리에는 별도 인프라 위협 모델이 필요하다. |
| Dynamic Replanning과 병렬 통합 | 순차 DAG 검증 후 bounded fan-out, 순차 통합 | 실행 중 그래프 교체와 자동 충돌 해소에는 상태·부작용의 일관성 검증이 필요하다. |
| Event Sourcing | SQLite 기반 체크포인트, 보조 JSONL 내보내기 | 전체 재생, schema migration, 외부 효과 조정까지 다루면 복구 실습의 범위를 넘는다. |
| 대규모 Evaluation과 관측 도구 | 오프라인 회귀 비교, 통제된 소규모 실험 설계 | 반복 호출 비용과 judge 신뢰성 검증이 필요하다. OpenTelemetry, Promptfoo, Langfuse는 연동 필요성이 확인될 때 도입한다. |
| Property-based testing | 명시적 경계값과 재현 가능한 fixture | 작은 상태 전이와 고정된 경로 계약을 확인한 뒤 Hypothesis로 입력 공간을 확장한다. |
