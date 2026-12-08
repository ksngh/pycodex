# Day 2 · Function Calling & Tool Execution

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

순수 Python 함수 `add_numbers`를 등록하고 모델의 Function Call을 실제 함수 호출로 바꾼다. 결과를 같은 `call_id`의 `function_call_output`으로 다음 요청에 이어 최종 응답까지 확인한다.

## 2. 선행 지식

[Day 1](day-01-model-interface.md)의 `ModelClient`, Output Items, scripted backend, SDK 호출을 재사용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    model["03 Model Interface"] --> dispatch["07 Tool Execution"]
    registry["Tool Registry"] --> dispatch
    dispatch --> function["순수 함수"]
    dispatch --> model
```

## 4. 핵심 개념

- Function Calling은 모델이 제공된 이름과 JSON 인자를 선택하고 Host가 실행하는 왕복이다. 모델이 보낸 `arguments`는 JSON 문자열이므로 파싱과 검증이 필요하다. strict schema를 설정해도 실제 실행 권한과 허용 범위는 Host가 판단한다. [Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- Registry는 이름과 정의를 연결하고 Dispatcher는 조회 → Pydantic 검증 → handler 호출 → 결과 정규화를 수행한다. Java의 Bean Validation과 controller/service 경계를 떠올리면 schema 공시와 실제 실행 책임을 분리하기 쉽다.
- Function Call Item의 `id`는 항목 자체를, `call_id`는 호출과 결과의 상관관계를 식별한다. 사용한 response의 원래 Output Items를 후속 입력에 포함하고 각 호출에 같은 `call_id`의 결과를 추가한다. `store=False`로 reasoning 모델을 사용할 때 원본 reasoning item과 필요한 경우 `include=["reasoning.encrypted_content"]`로 받은 불투명 데이터를 SDK 경계에서 전달한다. [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state) · [Responses create API reference](https://developers.openai.com/api/reference/resources/responses/methods/create)
- 예제는 정수 두 개만 받고 기본값 없이 필수 필드와 `additionalProperties: false`를 갖도록 한다. 임의 함수의 JSON Schema가 공급자의 strict subset과 항상 호환된다고 가정하면 경계에서 오류가 난다.

## 5. 필요한 Python 문법

`dict[str, Callable]`은 이름으로 함수 객체를 조회하는 구조다. 로컬 Python 타입 검사와 외부 JSON의 런타임 검증은 다른 시점에 작동한다. Pydantic v2의 `model_json_schema()`는 schema를 생성하고 `model_validate_json()`은 값을 검증한다. `ConfigDict(strict=True, extra="forbid")` 설정의 영향을 실습에서 확인한다.

```python
from collections.abc import Callable

handlers: dict[str, Callable[[int], int]] = {"length_in_bits": int.bit_length}
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `tools.py` | `ToolDefinition`, `ToolCall`, `ToolResult`; `ToolRegistry.register(definition) -> None`, `ToolDispatcher.dispatch(call) -> ToolResult`는 async |
| `example_tools.py` | 엄격한 `AddArgs`와 순수 함수 `add_numbers(a: int, b: int) -> int` |
| `openai_model.py` | function descriptor와 call 변환. provider 재전송 payload 유지 |
| `cli.py`, `tests/test_tools.py` | `tool-demo`와 한 라운드 왕복 fixture. Backend는 `--backend scripted` 또는 `--backend openai`로 선택 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    participant C as CLI demo
    participant M as Model
    participant D as Dispatcher
    C->>M: input와 tool schema
    M-->>C: Output Items와 function_call
    C->>D: 이름과 arguments와 call_id
    D-->>C: 성공 또는 구조화 오류
    C->>M: 기존 items와 function_call_output
    M-->>C: 최종 텍스트
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 등록과 schema | `example_tools.py`, `tools.py`, `tests/test_tools.py`. Pydantic 모델을 ToolDefinition에 연결하고 이름 중복 거절 규칙을 둔다. | `a`, `b` 정수 → schema에 둘 다 required, 추가 키 금지 | `uv add pydantic`, `uv run pytest -q tests/test_tools.py -k registry` |
| 2. 호출 경계 | `tools.py`, `tests/test_tools.py`. 검증 성공 후에만 callable을 실행한다. 예상 가능한 오류를 정제된 code로 구분한다. | `{"a":2,"b":3}` → 5, 문자열 인수나 미등록 도구 → 실패 결과 | `uv run pytest -q tests/test_tools.py -k dispatch` |
| 3. 모델 왕복 | `openai_model.py`, `cli.py`, `tests/test_tools.py`. 원래 items 뒤에 실행 결과를 넣어 두 번째 모델 요청을 보낸다. 목록 순서를 유지한다. | fake call `sum-1` → 동일 ID로 결과 첨부, 다음 텍스트 | `uv run pycodex tool-demo --backend scripted` |

## 9. 힌트

1. **Hint 1** · model adapter 없이 Registry와 Dispatcher를 먼저 검증한다.
2. **Hint 2** · `model_validate_json`, `ValidationError`, `dict` 조회, `json.dumps`, `call_id`를 확인한다.
3. **Hint 3** · 이름 찾기 → 인자 검증 → 등록 함수 실행 또는 오류 생성 → 결과 직렬화 → 해당 call의 ID로 이후 요청에 추가한다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_tools.py -m 'not live'`. 정상 합산, malformed JSON, 누락/초과 필드, bool에 대한 strict 정수 검증, 미등록 이름과 중복 등록, handler 예외를 검증한다. 실패 인자에서 handler가 실행되지 않아야 한다.
- **경계** · 응답 ID와 `call_id`가 다른 fixture를 사용하고, 여러 call을 정해진 순서와 ID로 대응시킨다. 최소 데모는 한 도구 라운드까지만 처리한다.
- **Live 선택** · `uv run pycodex tool-demo --backend openai`로 한 번의 도구 왕복을 관찰한다. 데모의 첫 요청에 지정된 함수를 선택하도록 설정하고 후속 요청에서 선택 강제를 해제한다. 도구 입력과 결과가 연결되는지 확인한다. 이 데모는 정상 경로에서 모델 요청 두 번을 사용한다.

## 11. 디버깅 가이드

- Schema가 거절되면 필수 필드, 추가 필드 설정, strict 지원 JSON Schema 하위 집합을 확인한다.
- API가 결과에 대응하는 호출을 찾지 못하면 `id`와 `call_id` 혼동, 원래 Output Items 누락, 순서 변경을 확인한다.

## 12. 이해도 확인

1. Pydantic 검증에 성공한 호출을 정책에서 거부할 수 있는 예를 설명할 수 있는가?
2. 이름과 인자가 같은 두 호출을 구별하려면 어떤 값과 순서가 필요한가?

## 13. 완료 체크리스트

- [ ] Registry, local tool, Dispatcher를 작성했다.
- [ ] 호출 식별자와 오류 경계를 fixture로 확인했다.
- [ ] 두 번째 요청에서 결과를 다시 모델로 보냈고 근거를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- 응답의 function item과 output payload, strict requirements를 확인한다. [OpenAI Function calling](https://developers.openai.com/api/docs/guides/function-calling)
- JSON Schema 생성과 런타임 검증을 각각 확인한다. [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/) · [Pydantic JSON Schema](https://docs.pydantic.dev/latest/concepts/json_schema/)

## 15. 심화 과제

schema 조합을 지원할 때 공급자의 지원 범위를 검증한다. 여러 schema dialect를 변환하는 일반화는 MCP 외부 도구 대상이 늘어났을 때 검토한다.
