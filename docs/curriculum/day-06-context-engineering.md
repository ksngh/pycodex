# Day 6 · Context Engineering

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

긴 대화와 도구 출력에서 모델이 볼 입력을 예산에 맞게 조립한다. 현재 사용자 목적, 적용 지침, 불완전한 도구 상호작용을 보호하고 오래된 작업 이력은 결정적으로 요약한다.

## 2. 선행 지식

[Day 3](day-03-agent-core.md)의 명시적 입력 Item 이력과 [Day 5](day-05-workspace-intelligence.md)의 file search·짧은 결과를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    agent["04 Agent Core"] --> builder["05 Context Builder"]
    workspace["08 Workspace Intelligence"] --> builder
    builder --> model["03 Model Interface"]
```

## 4. 핵심 개념

- Context Window는 모델이 한 요청에서 처리할 수 있는 규모다. 입력, tool schema, 지침과 출력 예약을 함께 계산한다. 추정치는 모델 Token Usage와 다를 수 있어 보수적 여백을 둔다. 글자 수만으로 한글과 코드를 동일하게 처리하지 않는다.
- Working Memory는 현재 작업 목적, 수정한 파일, 확인한 사실, 열린 문제를 짧게 유지한다. Context Selection은 관련 항목을 골라 보내고 Compaction은 이전 항목을 손실을 감수해 압축한다. 도구의 원본 이력을 함께 보관하면 검증과 복구에 활용할 수 있다.
- 한 Function Call과 응답, 이를 포함한 provider Output Items는 상호작용 단위로 다룬다. 오래된 완료 turn만 압축하고 현재 진행 중인 도구 결과의 연결을 보존한다. 필수 항목만으로 예산을 넘으면 응답을 요청하기 전에 제한 오류를 낸다.
- Progressive Disclosure는 필요한 파일이나 Skill을 요청해 현재 입력에 필요한 만큼만 넣는다. 출력 원문을 매번 삽입하면 관련 없는 내용과 명령문이 Context를 오염시킨다.
- Prompt Caching은 공급자가 동일한 입력 prefix를 재사용하는 기능이다. Context 선택과는 책임이 다르다. 안정된 prefix를 유지하고 실제 cache Usage를 관찰한다. [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)

## 5. 필요한 Python 문법

`tuple`과 `@dataclass(frozen=True)`를 사용하면 테스트에서 Context 스냅샷 비교가 쉬워진다. 내부 목록처럼 변경 가능한 값은 별도로 관리한다. `Protocol`로 estimator를 치환하면 예산 단위 테스트에서 결과를 일정하게 유지할 수 있다.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Limits:
    input_units: int
    reserved_output: int
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `context.py` | `HistoryGroup`, `WorkingMemory`, `ContextBudget`, `ContextBuilder.build(history, memory, budget) -> ModelRequest` |
| `agent.py`, `model.py` | 모델 호출 이전에 입력 구성. 이력과 정제된 요약을 구별하고 원본 Item을 유지 |
| `tests/test_context.py` | 고정 estimator, oversized history, call/result 관계, 한글 fixture |

## 7. 실행 흐름

```mermaid
flowchart TD
    history["이력과 Working Memory"] --> required["보호 항목과 출력 예산 계산"]
    required --> fits{"필수 항목이 예산 내인가"}
    fits -->|예| select["완료된 이력과 관련 파일 선택"]
    fits -->|아니오| limit["Context 제한 오류"]
    select --> compact["오래된 완료 turn 요약"]
    compact --> request["검증된 ModelRequest"]
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. Context 예산 | `context.py`, `tests/test_context.py`. estimator를 주입하고 기본 지침, tool schema, 출력 예약을 함께 계산한다. | 작은 창과 큰 요청 → 예산 내 입력 또는 명시적 제한 오류 | `uv run pytest -q tests/test_context.py -k budget` |
| 2. 선택과 요약 | `context.py`, `agent.py`. 완료 turn 그룹 단위로 선택하고 제외 그룹에서 파일·검증 상태의 짧은 결정적 요약을 만든다. | 반복된 출력과 진행 중인 call → 요약과 유효한 call/result 쌍 | `uv run pytest -q tests/test_context.py -k compact` |
| 3. Retrieval | `context.py`, `search.py`. 현재 task의 파일 참조를 사용하고 상위 N개 짧은 스니펫을 출처와 함께 삽입한다. | 관련/무관한 코드 fixture → 관련 입력만 예산 내로 편입 | `uv run pytest -q tests/test_context.py -k retrieval` |

## 9. 힌트

1. **Hint 1** · 내용을 지우기 전에 protected 그룹을 분류한다.
2. **Hint 2** · 도구 결과 byte limit, 그룹 식별자, estimator와 실제 `usage`를 별도로 기록한다.
3. **Hint 3** · 보호 항목 계산 → 최근 완료 그룹 선택 → 제거 그룹의 핵심 사실 요약 → 필요시 retrieval 추가 → 최종 예산 재검사 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_context.py`. 짧은 이력 유지, 예산 초과 시 Compaction, 초대형 보호 항목 차단, 고아 call/result 방지, 같은 입력의 동일 요약을 확인한다.
- **경계** · 직전 모델 응답에 여러 call이 있거나 output item이 텍스트 외 유형인 경우를 사용한다. 오래된 출력에 포함된 명령문을 상위 Instructions에 편입하지 않음을 확인한다.
- **Live 선택** · 모델 입력 한 건의 추정치와 실제 Usage를 비교할 수 있다. 캐시 효과를 주장하려면 cache 토큰 등 실제 Usage와 반복 조건이 필요하다.

## 11. 디버깅 가이드

Context overflow가 발생하면 schema 크기와 예약량이 계산에 들어갔는지 확인한다. 다음 요청의 API 오류가 발생하면 Function Call과 결과의 원래 순서를 비교한다. 요약이 동일 사실을 반복하면 원본 그룹 ID와 요약 버전을 비교한다.

## 12. 이해도 확인

1. 원본 이력 전체를 잃지 않고 모델 입력만 줄이는 설계는 복구와 평가에 어떤 효과가 있는가?
2. 출력 예약이 늘어나면 어떤 순서로 입력을 줄이고 그 이유는 무엇인가?

## 13. 완료 체크리스트

- [ ] Context Builder, 예산, Working Memory 요약을 구현했다.
- [ ] 긴 fixture와 call/result 경계의 검증을 실행했다.
- [ ] 추정치와 실제 호출 유무를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- 명시적 대화 이력 재사용과 window 관리 방법을 확인한다. [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state)
- Provider Compaction의 반환 항목과 API가 요구하는 재전송 범위를 읽는다. [Compaction](https://developers.openai.com/api/docs/guides/compaction)
- cache 조건과 Cached Usage 필드를 읽는다. [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)

## 15. 심화 과제

현재 로컬 Compaction과 `/responses/compact`를 같은 task에서 비교한다. 공식 문서에 따라 반환을 정식 입력 창으로 사용한다. 검색 품질의 병목이 측정되면 임베딩과 Vector Database 필요성을 검토한다.
