# Day 4 · File System & Shell Tools

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

격리된 테스트 Workspace에서 제한된 텍스트를 읽고 쓰며 승인 범위가 코드에 고정된 진단 명령을 실행한다. 경로 오류, timeout, 종료 코드와 출력 경계를 직접 검증한다.

## 2. 선행 지식

[Day 3](day-03-agent-core.md)의 순차 도구 실행과 timeout, [Day 2](day-02-function-calling.md)의 schema·Dispatcher 경계를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    tools["07 Tool Execution"] --> guard["09 Security: 기본 경로 제한"]
    guard --> fs["08 Workspace Intelligence"]
    fs --> fixture["임시 Workspace"]
```

## 4. 핵심 개념

- `pathlib.Path`는 경로 구성과 filesystem 작업을 표현한다. 문자열 prefix 비교는 `project-other` 같은 이웃 경로를 잘못 허용할 수 있다. 경로 성분을 확인하고 최소 실습에서 symlink 및 `.git`, `.venv`, `.env*` 같은 보호 경로는 제외한다.
- `subprocess`는 실행 파일과 argv로 프로세스를 생성한다. 사용자 인자를 shell 문자열로 보간하면 해석 단계가 추가된다. 실습 도구는 명령 ID만 받으며 실행 파일과 모든 인자를 내부 allowlist에서 고른다.
- stdout과 stderr는 별도 채널이고 종료 코드는 작업 상태다. timeout은 예외와 정리를 동반한다. fixture용 명령은 고정된 작은 출력만 내고 자식 프로세스를 만들지 않는다. 일반 명령의 프로세스 트리와 스트리밍 출력 제한은 실행 경계를 확장할 때 다룬다.
- 경로의 정규화와 실제 접근 사이에 파일이 바뀔 수 있다. 테스트 소유의 비공유 임시 디렉터리에서 실습하고 Day 9에서 별도 실행 환경을 적용한다.

## 5. 필요한 Python 문법

`Path.read_text(encoding="utf-8")`는 인코딩을 명시한다. `with`는 Java의 try-with-resources처럼 성공과 예외 경로에서 자원 정리를 보장한다. `os.environ` 전체 대신 도구 실행에 필요한 값으로 새 env를 구성한다. 짧은 blocking I/O부터 `asyncio.to_thread`로 분리해 보고, 코루틴 취소가 이미 시작된 thread 작업을 멈추지 않는 한계를 기록한다.

```python
from pathlib import Path

sample = Path("fixtures") / "example.txt"
print(sample.parts)
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `workspace.py` | `Workspace.resolve(relative_path: str) -> Path`, `read_text`, `write_text`. root, 상대 경로, 파일 종류, 크기 검증 |
| `commands.py` | `run_fixed(command_id: str, workspace: Workspace) -> ProcessResult`. argv·cwd·env·시간 제한 구성 |
| `cli.py`, `tools.py` | `run --workspace PATH`로 fixture root 전달. Workspace가 없는 호출은 순수 도구만 등록 |
| `tests/test_workspace.py`, `tests/test_commands.py` | `tmp_path`로 파일과 프로세스 결과 검증 |

## 7. 실행 흐름

```mermaid
flowchart TD
    call["검증된 ToolCall"] --> kind{"파일 또는 고정 명령"}
    kind --> path["Workspace 정책으로 경로 확인"]
    kind --> id["내부 allowlist에서 argv 선택"]
    path --> file["크기 제한을 적용한 파일 작업"]
    id --> subprocess["timeout과 필터링한 환경으로 실행"]
    file --> result["정규화한 ToolResult"]
    subprocess --> result
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 경로 경계 | `workspace.py`. `Path.resolve`, 성분 검사, 절대·상위 경로와 symlink 거절, 보호 이름 및 파일 종류 검사 | fixture의 `notes.txt` → 허용. `../outside.txt` → 차단 | `uv run pytest -q tests/test_workspace.py -k path` |
| 2. 파일 도구 | `workspace.py`, `tools.py`. 크기를 제한해 UTF-8 파일만 처리한다. 쓰기 전에 제한을 확인하고 통제된 디렉터리에서 임시 파일 후 교체로 실패 시 기존 파일을 보존한다. | fixture UTF-8 내용 → 읽기 결과와 바뀐 파일. 크기 초과 → 파일 그대로 | `uv run pytest -q tests/test_workspace.py -k 'read or write'` |
| 3. 고정 실행 | `commands.py`, `tests/test_commands.py`, `cli.py`. 예로 `python_version`만 선택할 수 있게 하고 fixed argv, `shell=False`, 좁은 env를 사용한다. | 등록 ID → 종료 코드와 출력. 미등록 ID·timeout → 오류 | `uv run pytest -q tests/test_commands.py` |

## 9. 힌트

1. **Hint 1** · 경로를 문자열 하나로 보지 말고 root 안의 성분으로 분리한다.
2. **Hint 2** · `Path.is_relative_to`, `Path.is_symlink`, `subprocess.run`, `TimeoutExpired`, `tempfile`을 확인한다.
3. **Hint 3** · root와 상대 경로 검증 → 파일 크기 또는 명령 ID 검사 → 제한된 작업 → 출력과 종료 상태 정제 순서로 구성한다.

## 10. 테스트 및 검증

- **로컬·Mock** · `uv run pytest -q tests/test_workspace.py tests/test_commands.py`. 임시 Workspace 읽기/쓰기, missing file, 최대 크기 경계, 비 UTF-8, 디렉터리 접근, 밖을 가리키는 symlink, 경로 거절을 포함한다.
- **프로세스** · 정상 명령은 Python 버전과 코드 0을 반환한다. Mock으로 nonzero와 timeout을 검증하고 고정된 sleep fixture로 timeout과 정리를 한 번 확인한다.
- **Live API** · 호출 없음. Scripted call로 Dispatcher까지 연결하고 차단된 파일에 효과가 생기지 않는지 확인한다.

## 11. 디버깅 가이드

`FileNotFoundError` 발생 시 실행 파일 경로와 `cwd`를 구별한다. 빈 stdout이 나오면 stderr와 종료 코드를 확인한다. macOS 등에서 경로를 비교할 때 root 자체가 정규화된 경로인지 확인한다.

## 12. 이해도 확인

1. path validation과 OS 수준 isolation이 방어하는 범위는 어떻게 다른가?
2. 프로세스 종료 코드가 0인데 stderr가 있는 경우 어떤 결과를 기록할 것인가?

## 13. 완료 체크리스트

- [ ] 임시 Workspace에서 파일 도구를 작성하고 정상 동작을 확인했다.
- [ ] 미등록 명령과 Workspace 범위 밖 경로가 차단됨을 테스트했다.
- [ ] 실행 명령, 실제 결과, 제한 범위를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- 상대 경로, symlink 처리와 I/O 동작을 읽는다. [Python pathlib](https://docs.python.org/3.12/library/pathlib.html)
- argv, `cwd`, `env`, timeout과 종료 동작을 확인한다. [Python subprocess](https://docs.python.org/3.12/library/subprocess.html)

## 15. 심화 과제

비공유 디렉터리 전제를 완화할 때 OS별 파일 열기 옵션과 race 방어를 학습한다. process tree 관리와 Docker 실행기는 [Day 9](day-09-security-sandbox.md)에 연결한다.
