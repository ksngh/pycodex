# 학습 진행

[Day 0](../curriculum/day-00-project-setup.md)의 실행 검증을 마쳤다. 다음 실습은 [Day 1 · Model Interface](../curriculum/day-01-model-interface.md)다.

| 상태 | 전환 기준 |
| --- | --- |
| `NOT_STARTED` | 날짜의 실습 시작 전 |
| `IN_PROGRESS` | 현재 작업 단계와 목표를 정하고 작업을 시작함 |
| `IMPLEMENTED` | 최소 구현 코드가 있으며 실행 검증 대기 |
| `VERIFIED` | 필수 검증 명령을 실제로 실행해 결과와 관련 파일을 기록함 |
| `COMPLETED` | 검증 근거가 유효하고 날짜별 체크리스트와 이해도 점검을 마침 |

선택한 live 검증, Docker, 로컬 서버 테스트는 실행 여부와 사유를 구분해 적는다. 코드·fixture·환경이 바뀌어 근거가 오래되면 진행 상태를 갱신한다.

| 날짜 | 상태 | 실습 또는 검증 근거 |
| --- | --- | --- |
| [00](../curriculum/day-00-project-setup.md) | VERIFIED | `codex/day-00-project-setup`에서 CLI, lockfile, 설치와 import, 테스트 3개를 검증했다. |
| [01](../curriculum/day-01-model-interface.md) | NOT_STARTED | — |
| [02](../curriculum/day-02-function-calling.md) | NOT_STARTED | — |
| [03](../curriculum/day-03-agent-core.md) | NOT_STARTED | — |
| [04](../curriculum/day-04-file-shell-tools.md) | NOT_STARTED | — |
| [05](../curriculum/day-05-workspace-intelligence.md) | NOT_STARTED | — |
| [06](../curriculum/day-06-context-engineering.md) | NOT_STARTED | — |
| [07](../curriculum/day-07-instruction-knowledge.md) | NOT_STARTED | — |
| [08](../curriculum/day-08-mcp-integration.md) | NOT_STARTED | — |
| [09](../curriculum/day-09-security-sandbox.md) | NOT_STARTED | — |
| [10](../curriculum/day-10-planning-scheduling.md) | NOT_STARTED | — |
| [11](../curriculum/day-11-multi-agent.md) | NOT_STARTED | — |
| [12](../curriculum/day-12-persistence-recovery.md) | NOT_STARTED | — |
| [13](../curriculum/day-13-verification-hooks.md) | NOT_STARTED | — |
| [14](../curriculum/day-14-evaluation-observability.md) | NOT_STARTED | — |
| [15](../curriculum/day-15-final-integration.md) | NOT_STARTED | — |

| 날짜·단계 | 명령 | 결과·종료 코드 | 관련 파일·상태 식별자 | 미실행 범위·사유 |
| --- | --- | --- | --- | --- |
| 00·1단계 | `uv --version` | 학습자 보고 `0.13.13` | VS Code 통합 터미널 | — |
| 00·1단계 | `uv python install 3.12`, `uv run --no-project --python 3.12 python --version` | 학습자가 설치 및 실행 성공을 확인함 | VS Code 통합 터미널 | — |
| 00·1단계 | `pwd`, `ls -l pyproject.toml`, `cp -Rn …` | 초기화 위치를 확인한 뒤 공유 저장소에 초기 파일 6개를 복사했다. 파일 존재 확인 완료 | `pyproject.toml`, `.python-version`, `.gitignore`, `README.md`, `uv.lock`, `src/pycodex/__init__.py` | — |
| 00·1단계 | `.venv/bin/python --version` | `Python 3.12.16`, 종료 코드 0 | 공유 저장소의 `.venv` | — |
| 00·2단계 | `uv run pycodex doctor`, `.venv/bin/pycodex doctor` | 학습자가 첫 명령 성공을 보고했다. 두 번째 실행에서 `ready`, `Python 3.12.16`, 종료 코드 0을 확인했다. | `src/pycodex/cli.py`, `pyproject.toml` | — |
| 00·3단계 | `uv lock --check --offline`, `uv sync --locked --offline`, `uv run --locked --offline python -c 'import pycodex; print(pycodex.__file__)'` | 모두 종료 코드 0. import 위치는 `src/pycodex/__init__.py` | `uv.lock`, `pyproject.toml`, `src/pycodex/__init__.py` | — |
| 00·3단계 | `uv run --locked --offline pytest -q`, `uv run --locked --offline pycodex doctor` | `3 passed`. CLI에서 `ready`, `Python 3.12.16`을 출력하고 종료 코드 0 | `tests/test_cli.py`, `src/pycodex/cli.py` | — |

[커리큘럼](../curriculum/README.md)
