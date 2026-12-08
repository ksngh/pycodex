# Day 5 · Workspace Intelligence

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

`rg`로 관련 파일과 텍스트를 찾고 Python AST로 함수의 위치를 확인한다. 허용된 파일에 한정한 Unified Diff를 검사하고 적용한다.

## 2. 선행 지식

[Day 4](day-04-file-shell-tools.md)의 Workspace 정책과 파일 도구를 유지한다. [Day 3](day-03-agent-core.md)의 Runtime이 검색 → 읽기 → 변경을 여러 회에 걸쳐 실행한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    core["04 Agent Core"] --> tools["07 Tool Execution"]
    tools --> search["08 Workspace Intelligence"]
    guard["09 Security: Workspace 정책"] --> search
    search --> repo["rg / AST / Git"]
```

## 4. 핵심 개념

- File Discovery는 검색할 범위를 정하고 lexical search는 문자열과 일치한 위치를 찾는다. ripgrep의 ignore 설정은 편의 필터다. 후보와 결과 경로 모두 Workspace 정책으로 검사해야 보호 파일을 숨길 수 있다.
- AST는 소스의 구문 구조를 분석하며 계산을 실행하지 않는다. `FunctionDef`와 `AsyncFunctionDef`의 위치를 출력하면 텍스트 히트가 주석인지 함수 정의인지 구별할 수 있다. 동적 import나 dispatch의 해석에는 추가 정보가 필요하다.
- Unified Diff는 바뀐 행과 Context 행을 표현한다. 오래된 원본에 적용하면 Context가 어긋날 수 있다. 실습에서는 기존 파일 하나를 수정하는 텍스트 diff만 허용하고, 허용한 경로를 검사한 후 `git apply --check`를 거친다.
- Repository Map은 주요 symbol/경로의 요약이고 Dependency Graph는 module 관계, Call Graph는 호출 관계다. 작은 코딩 실습에서는 검색결과와 파일 단위 symbol 목록이 먼저 필요하다.

## 5. 필요한 Python 문법

`ast.parse`는 문자열을 tree로 만들며 잘못된 소스에는 `SyntaxError`를 낸다. `ast.walk`와 `isinstance`로 유형별 노드를 고를 수 있다. `subprocess` argv에서 `--` 뒤 검색어를 전달해 옵션 해석을 피하도록 구성한다.

```python
import ast

tree = ast.parse("def ping():\n    return 'pong'\n")
print([type(node).__name__ for node in ast.walk(tree)])
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `search.py` | `find_files(workspace) -> list[Path]`, `search_literal(query, workspace) -> list[SearchHit]`; path, line, preview |
| `symbols.py` | `list_symbols(source: str) -> list[Symbol]`; 이름, 종류, 시작·종료 행 |
| `patch.py` | `apply_patch(diff: str, workspace: Workspace) -> PatchResult`; 수정 대상, 사전검사, 실제 적용 결과 |
| `tests/test_search.py`, `tests/test_patch.py` | 관련 검색, AST 및 패치 fixture 검증 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    participant A as Agent
    participant W as Workspace tools
    participant G as Git
    A->>W: 파일 후보 검색과 symbol 조회
    W-->>A: 경로와 행과 함수 정의
    A->>W: 기존 파일 하나의 Unified Diff
    W->>W: 경로와 지원 diff 형식 검증
    W->>G: git apply --check
    G-->>W: 적용 가능 여부
    W->>G: 동일 patch 적용
    W-->>A: 변경 결과 또는 오류
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 탐색과 lexical search | `search.py`, `tests/test_search.py`. 안전한 후보 파일만 대상으로 `rg --files` 및 `rg --json --fixed-strings`의 고정 옵션을 쓴다. JSONL 출력과 종료 코드를 분류한다. | `calculate` → 해당 파일/행. 단어 없음 → 빈 결과 | `rg --version`, `uv run pytest -q tests/test_search.py -k lexical` |
| 2. symbol 인덱스 | `symbols.py`, `tests/test_search.py`. 함수·async 함수·클래스의 위치를 추출한다. `SyntaxError`는 결과에서 구별한다. | 함수, 클래스, 주석이 섞인 소스 → 선언 위치만 | `uv run pytest -q tests/test_search.py -k ast` |
| 3. 패치 검증·적용 | `patch.py`, `tests/test_patch.py`, `tools.py`. 단일 일반 파일의 일치하는 old/new 경로만 허용한다. rename, mode 변경, binary, 절대 경로와 지원하지 않는 헤더를 거부한다. `--unsafe-paths` 없이 검증한 동일 입력을 적용한다. | fixture 함수 한 줄 수정 → 해당 파일만 변경. 오래된 hunk → 오류와 파일 보존 | `uv run pytest -q tests/test_patch.py` |

최소 구현은 통제된 단일 writer Git fixture에서 순차 실행한다. 실제 apply 전에 Workspace 정책을 다시 확인하고 패치가 실패한 경우 파일 내용을 비교한다.

## 9. 힌트

1. **Hint 1** · 검색 결과의 경로와 행을 읽기 도구, 변경 도구에서 재사용한다.
2. **Hint 2** · `rg` 코드 1과 에러 코드, `ast.walk`, `lineno`, `git apply --check`를 확인한다.
3. **Hint 3** · 후보 파일 제한 → 문자열 히트 → AST 심볼 → diff header 검사 → check → 같은 diff 적용 순서로 구성한다.

## 10. 테스트 및 검증

- **로컬·Mock** · `uv run pytest -q tests/test_search.py tests/test_patch.py`. rg 없는 환경은 의존성 오류를 표시하고 mock 테스트를 분리한다. fixture에는 ignore 필터, 경로 보호 정책, 한글 검색어, 문법 오류, 경로 순회를 포함한다.
- **OpenAI API 불필요** · scripted 응답으로 관련 함수 찾기 → 한 줄 패치 → diff 확인을 시도한다. 변경 외 파일의 내용이 같고 종료 사유가 기록되어야 한다.
- **경계** · 검색 결과가 너무 많으면 제한과 잘림 표시를 확인한다. 패치 사전검사 실패 시 원본 비교까지 수행한다.

## 11. 디버깅 가이드

검색이 비면 `rg`의 ignore 및 종료 코드를 먼저 확인한다. AST 행이 맞지 않으면 Python 3.12에서 파싱 가능한 문법과 인코딩을 확인한다. 패치 검사 실패는 diff Context와 현재 파일을 비교해 원인을 찾는다.

## 12. 이해도 확인

1. 파일 읽기 정책이 올바르더라도 rg 출력에서 다른 경로가 드러날 수 있는 이유는 무엇인가?
2. AST에서 함수 이름을 얻은 뒤 해당 함수의 모든 호출자를 확정하기 어려운 이유는 무엇인가?

## 13. 완료 체크리스트

- [ ] lexical search와 symbol 조회를 구현했다.
- [ ] 제한된 패치의 성공·실패에서 파일 효과를 확인했다.
- [ ] scripted 검색-변경 흐름의 결과를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- ignore 정책, fixed string과 machine-readable 출력을 확인한다. [ripgrep 공식 저장소](https://github.com/BurntSushi/ripgrep)
- 노드와 위치 정보, 적용 검사 옵션을 읽는다. [Python AST](https://docs.python.org/3.12/library/ast.html) · [git apply](https://git-scm.com/docs/git-apply)

## 15. 심화 과제

module import 관계로 Repository Map의 범위를 넓힌다. 다중 언어의 정적 구문 분석이 필요할 때 Tree-sitter를 검토하고 동적 코드에서 Call Graph 정확도의 한계를 측정한다.
