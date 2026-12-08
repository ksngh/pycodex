# Day 1 · Model Interface

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

`ask` 명령에서 OpenAI Responses API를 직접 호출하고 Output Items, 출력 텍스트, 상태, Token Usage를 내부 모델로 변환한다. 동일한 CLI 흐름을 네트워크 없이 검증한다.

## 2. 선행 지식

[Day 0](day-00-project-setup.md)의 package, CLI, pytest를 사용한다. 운영체제 환경변수 주입 방식과 HTTP 상태의 의미를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    cli["01 Interface"] --> client["03 Model Interface"]
    settings["02 Configuration & Environment"] --> client
    client --> openai["Responses API 또는 Scripted backend"]
```

## 4. 핵심 개념

- Responses API의 `instructions`는 모델 동작 지침이며 `input`은 처리할 메시지와 항목이다. `output`은 메시지 외 항목도 담을 수 있다. `output_text`는 텍스트 표시용 편의 속성으로 쓰고 후속 도구 호출에 필요한 항목은 별도로 보존한다. [Responses API quickstart](https://developers.openai.com/api/docs/quickstart)
- Adapter에서 provider 모델을 도메인 DTO로 변환하면 Runtime 테스트에 실제 SDK 응답 전체를 복제할 필요가 줄어든다. SDK attribute와 타입이 바뀌면 Adapter 테스트에서 영향을 확인한다.
- 호출 timeout, 연결 오류, 인증 오류, rate limit, incomplete 응답을 구분한다. 인증 오류는 설정 수정으로 해결한다. Day 3에 retry 소유권을 두므로 이 실습은 SDK `max_retries=0`으로 시작한다. `usage`가 비어 있으면 미측정으로 둔다. [OpenAI Python SDK](https://github.com/openai/openai-python)
- 공식 모델 페이지에서 `gpt-6.2-sol`의 Responses API, Function Calling, Structured Outputs, Streaming 지원을 확인했다. 2026-12-08 문서 확인 기준의 예시이며 실제 계정 접근은 실습 시 확인한다. 모델 ID는 `PYCODEX_MODEL` 설정으로 받는다. [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

## 5. 필요한 Python 문법

`async def` 호출은 coroutine을 만든다. `await`할 때 실행되며, I/O 대기 중 같은 이벤트 루프가 다른 coroutine을 진행할 수 있다. Spring의 비동기 HTTP 클라이언트와 역할은 비슷하다. `Protocol`은 Java의 `implements` 선언 없이 필요한 형태를 갖췄는지 정적 검사를 지원하고, `ABC`는 명시적 상속이 필요한 공통 기반에 유용하다. 이 실습은 생성자 또는 함수 인자로 의존성을 주입한다.

```python
from dataclasses import dataclass
from typing import Protocol

@dataclass(frozen=True)
class Label:
    text: str

class LabelReader(Protocol):
    async def read(self) -> Label: ...
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `config.py` | `Settings.from_env() -> Settings`. 선택한 backend에만 필요한 설정을 검증 |
| `model.py` | `ModelRequest`, `ModelReply`, `Usage`, `ModelClient` Protocol. `async complete(request: ModelRequest) -> ModelReply` |
| `openai_model.py` | `OpenAIModelClient`가 SDK 응답을 상태·순서 있는 items·텍스트·usage로 변환 |
| `scripted_model.py`, `cli.py` | 정해진 응답열을 반환하는 Adapter와 `ask PROMPT`. Backend는 `--backend scripted` 또는 `--backend openai`로 선택 |
| `tests/test_model.py` | scripted 및 SDK AsyncMock 테스트, `live` smoke 선택 |

이 날짜의 모듈 경로 기준은 `src/pycodex/`다. 이후 날짜의 설계 표도 같은 기준을 사용한다.

## 7. 실행 흐름

```mermaid
sequenceDiagram
    actor U as User
    participant C as CLI
    participant M as ModelClient
    participant S as Responses API
    U->>C: ask PROMPT
    C->>M: await complete(ModelRequest)
    opt OpenAI backend
        M->>S: responses.create
        S-->>M: Response
    end
    M-->>C: ModelReply
    C-->>U: 텍스트와 종료 상태
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 도메인 경계 | `model.py`, `scripted_model.py`, `tests/test_model.py`. dataclass와 Protocol을 정의하고 async fake를 주입한다. | 문자열 prompt → 텍스트와 상태가 고정된 reply | `uv run pytest -q tests/test_model.py -k scripted` |
| 2. SDK 연결 | `openai_model.py`, `config.py`. `AsyncOpenAI`의 `async with`와 `await client.responses.create(...)`를 연결한다. `store=False`, timeout, `max_retries=0`의 의도를 테스트한다. | mocked SDK 응답 → items, ID, usage를 보존한 DTO. SDK 오류 → 정제된 예외 | `uv add openai`, `uv run pytest -q tests/test_model.py -k adapter -m 'not live'` |
| 3. CLI 연결 | `cli.py`, `pyproject.toml`, `tests/test_model.py`. 진입점에서 `asyncio.run` 한 번으로 요청을 실행한다. `live` marker를 등록하고 실제 호출 검증을 별도로 둔다. | scripted `ping` → fixture 문구. key 없는 OpenAI 설정 → 값 노출 없이 실패 | `uv run pycodex ask ping --backend scripted` |

## 9. 힌트

1. **Hint 1** · 입력과 반환 DTO부터 작성하고 한 개의 fake 응답으로 CLI를 연결한다.
2. **Hint 2** · `AsyncMock`, `asyncio.run`, `response.output`, `response.output_text`, optional usage 필드를 확인한다.
3. **Hint 3** · 설정 검사 → 요청 조립 → await → SDK 상태·items 변환 → 성공 또는 정제 오류를 반환한다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_model.py -m 'not live'`. 정상 응답의 출력 및 Usage, 빈 Usage, non-text item 보존, incomplete, 인증 실패, 연결 실패를 검증한다. fake 경로에서 키와 네트워크 요청이 없어야 한다.
- **Live 선택** · 계정 모델 접근을 확인한 후 `OPENAI_API_KEY`와 `PYCODEX_MODEL`을 환경에 주입하고 `uv run pycodex ask "Hello 한 단어만 출력해" --backend openai`를 1회 실행한다. 또는 동일 조건으로 `uv run pytest -q tests/test_model.py -m live`를 실행한다. 네트워크가 필요한 두 경로 중 하나만 확인하면 된다. 정확한 문구 일치보다 완료 상태, 응답 ID, 출력과 Usage 존재 여부를 기록한다.

## 11. 디버깅 가이드

| 증상 | 확인 |
| --- | --- |
| coroutine was never awaited | 호출부에 `await`가 있는지, CLI 바깥에서 await 경계에 진입하는지 확인한다. |
| 401 / 403 / 모델 접근 오류 | 설정을 주입한 프로세스인지, 대상 프로젝트의 모델 접근 여부를 확인한다. 키를 출력하지 않는다. |
| output text가 비어 있음 | Output Items와 응답 상태를 먼저 확인한다. |

## 12. 이해도 확인

1. `ModelClient` Protocol과 `ABC` 중 여러 mock을 쉽게 주입할 때 어떤 경계를 선택할 것인가?
2. Token Usage가 생략된 호출에서 0을 기록하면 평가 지표가 어떻게 달라지는가?

## 13. 완료 체크리스트

- [ ] ModelRequest와 ModelReply, scripted 및 OpenAI Adapter를 작성했다.
- [ ] `ask`와 mock 오류 테스트를 실행했다.
- [ ] 실제 API 실행 여부를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- 첫 요청과 API Key 환경 설정을 확인한다. [OpenAI quickstart](https://developers.openai.com/api/docs/quickstart)
- Async client, error taxonomy, timeout과 retry 정책을 읽는다. [OpenAI Python SDK](https://github.com/openai/openai-python)
- 구조적 타이핑과 비동기 mock이 검증할 수 있는 범위를 확인한다. [Python typing](https://docs.python.org/3.12/library/typing.html#typing.Protocol) · [AsyncMock](https://docs.python.org/3.12/library/unittest.mock.html#unittest.mock.AsyncMock)

## 15. 심화 과제

기록된 SDK 응답의 호환성 fixture를 추가한다. 다른 provider Adapter는 도입할 실제 요구가 생길 때 작성한다.
