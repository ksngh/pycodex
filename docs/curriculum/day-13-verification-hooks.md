# Day 13 · Hooks & Verification

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

Lifecycle Hook을 연결하고 현재 Workspace에서 유효한 실제 근거가 있을 때에만 `COMPLETED` 상태로 전환한다. 동일 조건의 검증 근거를 재사용한다.

## 2. 선행 지식

[Day 7](day-07-instruction-knowledge.md)의 Skill, [Day 9](day-09-security-sandbox.md)의 policy 및 실행기, [Day 12](day-12-persistence-recovery.md)의 Run 이벤트와 저장소를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    core["04 Agent Core"] --> gate["13 Completion Gate"]
    tools["07 Tool Execution"] --> hooks["13 Lifecycle Hooks"]
    sandbox["09 Sandbox"] --> evidence["13 Verification Evidence"]
    evidence --> gate
    gate --> persistence["12 Persistence"]
```

## 4. 핵심 개념

- Hook은 정해진 지점에 PyCodex가 등록한 동작을 호출한다. `PreToolUse`는 실행 전 guardrail, `PostToolUse`는 결과 정제와 관측, `Stop`은 최종 응답 후보에 대한 검증 요청 지점이다. Permission 판정은 [보안 레이어](../architecture/layer-responsibilities.md)의 독립 책임이다.
- TDD Skill은 실패를 재현하는 회귀 테스트를 먼저 만들고 수정 후 다시 실행하는 진행 방식을 안내한다. Verification Skill은 diff와 Acceptance Criteria에 맞는 검사와 Evidence 보고를 요청한다. Completion Gate는 코드에서 실제 Evidence를 확인해 상태 전이를 제어한다.
- Evidence는 실행한 명령 ID, 테스트 대상과 환경, Workspace fingerprint, run/trace 식별자, 종료 코드·검사 개수·결과를 포함한다. 테스트 의존성, 테스트 데이터, 설정이나 기준이 바뀌면 이전 근거를 폐기한다.
- Unit은 규칙 단위를, Integration은 여러 컴포넌트의 접점을, Regression은 재현한 문제의 재발을 검사한다. 실행 명령이 통과했어도 필요한 테스트를 수집했는지와 Coverage 범위를 확인한다. 평가 Grader는 다음 날짜에 별도 실행으로 성공을 재판정한다.

## 5. 필요한 Python 문법

`Callable`과 Enum으로 허용된 Hook과 판단을 표현한다. Spring interceptor와 비교하면 lifecycle 지점에 정책을 연결한다는 구조가 유사하다. Evidence key에는 순서가 일정한 hash를 사용하고 test 결과를 문자열 보고와 분리한다.

```python
from enum import StrEnum

class CheckStatus(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    MISSING = "missing"
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `hooks.py` | `HookRegistry`, `HookEvent`, `HookDecision`, `emit(event) -> list[HookDecision]` |
| `verification.py` | `VerificationSpec`, `Evidence`, `Verifier.run_checks(spec, workspace)`, `CompletionGate.evaluate(spec, evidence, workspace) -> GateResult` |
| `tools.py`, `agent.py`, `session_store.py` | 실제 lifecycle 지점 호출, gate 실패 상태·근거 저장 |
| `tests/test_verification.py`, `skills/tdd/SKILL.md`, `skills/verification/SKILL.md` | Gate 및 Hook 테스트, 두 학습용 Playbook의 차이 |

## 7. 실행 흐름

```mermaid
flowchart TD
    tool["검증 및 승인된 ToolCall"] --> pre["PreToolUse"]
    pre --> executor["실행기"]
    executor --> post["PostToolUse와 Evidence 저장"]
    candidate["최종 답변 후보"] --> stop["Stop hook"]
    stop --> gate{"Gate에 현재 유효한 Evidence가 있는가"}
    post --> gate
    gate -->|충족| success["COMPLETED"]
    gate -->|부족 또는 실패| pending["NEEDS_VERIFICATION 또는 검증 실패"]
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. Lifecycle | `hooks.py`, `tools.py`, `agent.py`. blocking hook 실패의 상태를 기록하고 실행을 막는다. post hook은 실행의 결과를 보존한다. | PreToolUse 거절 → executor 0회. PostToolUse 실행 → 결과 메타데이터 | `uv run pytest -q tests/test_verification.py -k hook` |
| 2. 검증·근거 재사용 | `verification.py`, `session_store.py`. 승인된 테스트 runner만 사용하고 현재 코드·테스트·명령·환경 fingerprint로 근거를 찾는다. | 같은 상태 2회 → 한 번 실행. 파일 변경 → 기존 근거 무효 | `uv run pytest -q tests/test_verification.py -k evidence` |
| 3. Gate·Skill | `agent.py`, `skills/`, `tests/test_verification.py`. 최종 텍스트만 있는 Run을 완료 처리하지 않는다. Skill 두 개를 각각 읽되 Gate 판정은 실제 근거를 쓴다. | 누락/실패 근거 → 성공 거절. 모든 근거 충족 → 완료 | `uv run pytest -q tests/test_verification.py -k 'gate or skill'` |

## 9. 힌트

1. **Hint 1** · `"테스트 통과"`라는 모델 문구 없이 판정 가능한 정보를 정한다.
2. **Hint 2** · fingerprint, test command ID, 예상 최소 테스트 수, immutable Evidence, Stop 전이가 필요하다.
3. **Hint 3** · 완료 후보 → 필요한 검사 목록 → 유효 근거 조회 → 일부 없으면 안전한 검사 요청 또는 보류 → 전이 판정 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_verification.py`. 정상/실패 명령, 없거나 구식인 근거, 수집 0건, pre hook block, 동일 근거 재사용, 테스트 파일 변경에 따른 무효화를 확인한다.
- **로컬 회귀** · 고정 fixture에 failing test를 두고 종료 코드가 실제로 바뀌는지 본다. Docker 경로를 연결한 경우 Day 9의 실행기 검증도 실행한다. fixture 또는 보호된 테스트 명세가 도구에 의해 바뀌어 위조되지 않는지 확인한다.
- **Live API** · 불필요하다. `완료했습니다`를 반환하는 scripted 모델로 Gate 차단을 확인한다.

## 11. 디버깅 가이드

일치하는 근거가 있어도 검증이 반복되면 fingerprint에 넣은 시간이나 임시 경로처럼 불안정한 값을 확인한다. 테스트가 실패했는데 완료되면 상태 전이의 Gate 호출과 예외 경로를 살핀다. PostToolUse가 오류를 내면 원래 ToolResult와 hook 오류가 분리돼 기록되는지 본다.

## 12. 이해도 확인

1. TDD Skill을 추가해도 Gate가 필요할 수 있는 이유는 무엇인가?
2. 같은 파일과 같은 명령으로 실행했지만 근거가 다시 필요한 상황은 무엇인가?

## 13. 완료 체크리스트

- [ ] Pre/Post/Stop lifecycle, Evidence, Gate를 구현했다.
- [ ] 정상·실패·오래된 근거와 중복 검증 방지 테스트를 실행했다.
- [ ] 실제 테스트 코드와 판정 근거를 [진행 기록](../learning/progress.md)에 연결했다.

## 14. 공식 참고 자료

- Codex가 제공하는 lifecycle과 이벤트별 책임을 비교한다. [OpenAI Hooks](https://learn.chatgpt.com/docs/hooks)
- 성공, 실패, 테스트 수집 없음의 종료 코드와 assertion 표시를 확인한다. [pytest exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html) · [pytest assertions](https://docs.pytest.org/en/stable/how-to/assert.html)

## 15. 심화 과제

변경 영향 범위에 맞춰 부분 verification을 선택하고, 외부 의존성 때문에 전체 검증이 필요한 사례를 찾는다. 증거 누락 위험과 실행 시간을 Day 14의 측정 방식으로 비교한다.
