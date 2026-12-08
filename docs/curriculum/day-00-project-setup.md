# Day 0 · Project Setup

[전체 일정](README.md) · 예상 2시간 · 시작 지점

## 1. 학습 목표

Python 3.12 이상에서 `src` 패키지를 설치하고 Typer의 `doctor` 명령을 실행한다. uv로 의존성을 잠그고 pytest에서 CLI와 import를 확인한다.

## 2. 선행 지식

터미널에서 Git 저장소 루트를 확인할 수 있으면 된다. 저장소에는 Git 초기화와 이 학습 문서가 있다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    terminal["Terminal"] --> cli["01 Interface"]
    config["02 Configuration & Environment"] --> cli
    test["pytest"] --> cli
```

## 4. 핵심 개념

- Interpreter는 Python을 실행하고 `.venv`는 그 프로젝트에서 사용할 패키지와 실행 진입점을 분리한다. 전역 Python에 의존성을 설치하면 서로 다른 프로젝트가 동일 패키지 버전을 공유하게 된다.
- `pyproject.toml`은 패키지 메타데이터, 직접 의존성, entry point를 선언한다. `uv.lock`은 해결된 의존성 집합을 기록한다. Spring 프로젝트의 빌드 선언과 dependency lock을 함께 버전 관리하는 이유와 비슷하다.
- Module은 import할 수 있는 코드 단위이고 Package는 Module을 조직한다. `src` layout은 패키지 설치 설정이 빠졌을 때 현재 디렉터리 덕분에 import가 우연히 성공하는 상황을 줄인다.
- `os.environ`으로 프로세스 환경 설정을 읽을 수 있다. Day 0의 명령은 Python 버전과 준비 상태만 표시한다. 이후 자격증명은 필요할 때 주입하며 환경 전체를 출력하지 않는다.

## 5. 필요한 Python 문법

함수 선언의 `-> str`은 반환 타입을 설명한다. Java 컴파일러의 강제 형 검사와 달리 Python 자체는 일반 호출에서 annotation을 강제하지 않으므로 IDE, type checker, 테스트가 각각 역할을 한다.

```python
def greet(name: str) -> str:
    return f"Hello, {name}"
```

`from package import name`에서 import 경로는 설치된 패키지 이름 기준이다. 실행 명령 이름은 `[project.scripts]`에서 지정한다.

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `pyproject.toml`, `uv.lock`, `.python-version` | Python 하한, 로컬 interpreter, build backend, 런타임/개발 의존성, CLI entry point |
| `.gitignore` | `.venv/`, `.env*`, 캐시, 추후 로컬 상태 파일을 Git에서 제외 |
| `src/pycodex/__init__.py`, `src/pycodex/cli.py` | Package와 진입점. `doctor() -> None`은 Python 버전과 준비 상태를 출력 |
| `tests/test_cli.py` | Package import, 명령의 출력과 종료 코드 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    actor U as Learner
    participant V as uv
    participant C as Typer
    U->>V: uv run pycodex doctor
    V->>C: 가상 환경에서 entry point 호출
    C-->>U: Python 버전과 준비 상태
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 패키지 초기화 | `pyproject.toml`, `.python-version`, `src/pycodex/`. 기존 Git과 문서를 보존하고 package layout을 생성한다. interpreter와 Python 버전 제약을 구분한다. | Python 3.12 기준 → 3.12 이상의 interpreter와 package layout 확인 | `uv python install 3.12`, `uv init --package --name pycodex --python 3.12`, `uv run python --version` |
| 2. CLI 진입점 연결 | `cli.py`, `pyproject.toml`. Typer, Rich를 추가하고 `doctor`를 명시적 subcommand로 노출한다. decorator와 callable entry point를 확인한다. | `doctor` → 버전과 `ready`, 종료 코드 0 | `uv add typer rich`, `uv run pycodex doctor` |
| 3. 재현성과 테스트 | `uv.lock`, `.gitignore`, `tests/test_cli.py`. pytest를 dev group에 추가한다. `CliRunner`로 정상 인자와 잘못된 인자를 검증한다. | CLI 명령 → 성공/실패가 각각 테스트로 확인되고 lock에 변경 없음 | `uv add --dev pytest`, `uv lock --check`, `uv sync --locked`, `uv run pytest -q` |

이미 package가 초기화된 상태라면 단계 1에서 생성 명령을 반복하는 대신 기존 layout과 metadata를 확인한다. uv가 필요하면 공식 설치 문서를 사용한다.

## 9. 힌트

1. **Hint 1** · 패키지 import와 CLI 인자 파싱을 따로 검증한다.
2. **Hint 2** · `[project.scripts]`, Typer callback 및 `CliRunner.invoke`를 살펴본다. `doctor`가 단일 기본 명령으로 승격되면 Typer 앱을 명시적 그룹으로 구성한다.
3. **Hint 3** · entry point 로드 → subcommand 선택 → 버전 조회 → 짧은 결과 출력 → 종료 코드 검증 순서로 생각한다.

## 10. 테스트 및 검증

- **로컬** · `uv run pytest -q tests/test_cli.py`. `doctor` 성공 코드 0과 `ready`를 확인한다. 등록되지 않은 명령은 0이 아닌 코드이며 `--help`에는 `doctor`가 나온다.
- **경계** · `uv run python -c 'import pycodex; print(pycodex.__file__)'`로 import가 `src/pycodex`를 가리키는지 확인한다. `uv sync --locked` 성공까지가 재현성 확인이다.
- **Live API** · 이 날짜의 검증에는 API 호출이 없다.

## 11. 디버깅 가이드

| 증상 | 확인 |
| --- | --- |
| `No module named pycodex` | `uv run`으로 실행했는지와 build backend의 package discovery를 확인한다. |
| `Got unexpected extra argument (doctor)` | Typer가 단일 함수를 루트 명령으로 해석했는지 `--help`에서 확인한다. |
| lock 불일치 | metadata 또는 의존성 변경이 의도된 것인지 확인한 후 lock을 갱신한다. |

## 12. 이해도 확인

1. 전역 Python에는 import가 되는데 새 Clone에서 실패하는 이유를 두 가지 설명할 수 있는가?
2. `.venv`와 `uv.lock` 중 저장소에서 공유할 대상을 어떻게 정하는가?

## 13. 완료 체크리스트

- [ ] `src` 패키지와 `doctor`를 작성했다.
- [ ] lock, 환경 파일 제외, import 경로를 확인했다.
- [ ] CLI 테스트를 실행하고 명령과 종료 코드를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- uv 설치 경로와 플랫폼 요구사항을 확인한다. [Installing uv](https://docs.astral.sh/uv/getting-started/installation/)
- `pyproject.toml`, 환경, lock의 책임과 `--locked` 동작을 비교한다. [uv project layout](https://docs.astral.sh/uv/concepts/projects/layout/) · [Locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/)
- 패키지 탐색과 CLI 종료 코드 테스트를 확인한다. [Python Packaging User Guide](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) · [Typer testing](https://typer.tiangolo.com/tutorial/testing/) · [Rich](https://rich.readthedocs.io/en/stable/introduction.html)

## 15. 심화 과제

wheel을 빌드해 별도 가상 환경에서 실행한다. editable 설치와 배포 산출물의 차이는 실습 진입점 확인 이후에 다룬다.
