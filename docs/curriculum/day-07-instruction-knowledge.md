# Day 7 · Instruction & Knowledge

[전체 일정](README.md) · 예상 2.5시간

## 1. 학습 목표

허용된 Workspace에서 경로별 AGENTS.md를 발견하고, 신뢰한 Skill metadata에서 사용자가 선택한 SKILL.md 본문을 Context에 반영한다. 지침의 출처, 범위, 충돌을 표시한다.

## 2. 선행 지식

[Day 5](day-05-workspace-intelligence.md)의 경로·파일 정책, [Day 6](day-06-context-engineering.md)의 보호 입력과 Progressive Disclosure를 활용한다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    workspace["08 Workspace Intelligence"] --> knowledge["06 Instruction & Knowledge"]
    knowledge --> context["05 Context"]
    policy["09 Security"] --> knowledge
    context --> model["03 Model Interface"]
```

## 4. 핵심 개념

- Instruction Hierarchy는 하네스의 상위 정책을 먼저 적용하고 사용자 요청의 범위 안에서 프로젝트 지침을 반영한다. PyCodex는 root부터 대상 디렉터리까지 순서대로 지침을 읽고 같은 신뢰 등급의 지역 설정은 가까운 경로를 우선한다. 충돌을 기록하고 보안 제약은 코드에서 집행한다.
- Skill은 이름·설명 등 discovery metadata와 실제 Playbook으로 구성한다. 첫 스캔은 신뢰한 경로의 제한된 header만 읽고, 명시적 선택 시 본문을 제공한다. reference는 필요한 경로만 읽고 script는 별도 실행 정책을 거친다.
- Codex 공개 문서는 AGENTS.md와 Skill 사용 사례를 설명한다. PyCodex 실습은 한 Workspace와 명시적 Skill 선택을 구현한다. 실제 Codex의 조회 범위와 우선순위는 사용 환경의 공식 문서를 확인한다. [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Build skills](https://learn.chatgpt.com/docs/build-skills)
- 저장소 파일과 tool output 안에 요청이나 명령처럼 보이는 텍스트가 있어도 신뢰 수준은 출처로 정한다. 자유형 본문 충돌은 출처와 우선순위를 제시하고, 최소 실습의 기계적 충돌 처리는 지정된 구조화 키에 한정한다.

## 5. 필요한 Python 문법

`Path.parents`와 `relative_to`로 Workspace root에서 대상까지의 경로를 만든다. Path와 원본의 hash를 immutable dataclass로 보존하면 어떤 버전의 지침이 선택됐는지 비교할 수 있다. metadata는 `name`, `description`만 허용하는 제한된 문자열 header로 시작하고 YAML 전체가 필요할 때 안전한 parser를 추가한다.

```python
from pathlib import Path

target = Path("package/submodule")
print(list(target.parents))
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `instructions.py` | `discover_instructions(workspace, target: Path) -> list[InstructionSource]`와 구조화 규칙의 병합 |
| `skills.py` | `discover_skills(trusted_root) -> list[SkillMetadata]`, `activate(name: str) -> SkillContext` |
| `context.py`, `cli.py` | source tag와 활성화 Evidence를 저장. `run`에 `--target`, `--skill` 옵션 추가 |
| `tests/test_instructions.py`, `tests/test_skills.py` | 중첩 경로, 상충, 선택되지 않은 Skill의 읽기 범위 |

## 7. 실행 흐름

```mermaid
sequenceDiagram
    actor U as User
    participant C as CLI
    participant I as Instruction Loader
    participant S as Skill Loader
    participant B as Context Builder
    U->>C: workspace와 target과 skill 선택
    C->>I: root에서 target까지 적용 지침 조회
    C->>S: metadata 스캔 및 요청 Skill 활성화
    I-->>B: 지침 본문과 경로와 우선순위
    S-->>B: 선택한 본문과 활성화 Evidence
    B-->>C: 조립된 instructions
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. 범위별 탐색 | `instructions.py`, `tests/test_instructions.py`. target root 경로 순서를 구한 뒤 읽기 정책과 길이 제한을 적용한다. | `src/service.py` → root와 `src` 지침. sibling 지침은 수집 대상에서 제외 | `uv run pytest -q tests/test_instructions.py -k discovery` |
| 2. 메타데이터와 활성화 | `skills.py`, `tests/test_skills.py`. header 크기를 제한하고 고유 이름을 검사한다. 명시적으로 활성화한 본문과 references 위치만 기록한다. | `--skill verification` → 선택 본문과 경로·digest | `uv run pytest -q tests/test_skills.py` |
| 3. 충돌과 Context 연결 | `context.py`, `cli.py`, `tests/test_instructions.py`. 우선순위와 출처를 표시한다. scope가 바뀌면 적용 지침을 다시 결정하고 fixture에서는 target 밖 변경을 막는다. | 다른 명령으로 충돌한 fixture → 우선 규칙과 경고 이벤트 | `uv run pytest -q tests/test_instructions.py -k conflict` |

## 9. 힌트

1. **Hint 1** · 발견 단계와 실제 모델 입력 편입 단계를 분리한다.
2. **Hint 2** · root 기준 경로, 깊이, 신뢰 등급, source digest, Skill namespace를 데이터로 둔다.
3. **Hint 3** · 경로 정규화 → root에서 target까지 읽기 → 우선순위 적용 → 선택한 Skill 열기 → 출처와 함께 Context에 넣는다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_instructions.py tests/test_skills.py`. root·중첩 경로의 순서, sibling 격리, 중복 Skill, malformed header, oversized 본문과 symlink를 확인한다.
- **경계** · fixture가 실행 정책을 무시하라는 문구를 담고 있어도 기존 제한이 적용되어야 한다. 선택하지 않은 Skill의 본문 미열람은 reader 호출을 기록해 확인한다.
- **Live API** · 호출 없이 Capture Model로 실제 Context 항목과 출처를 검사한다.

## 11. 디버깅 가이드

예상 지침이 없으면 target이 파일인지 디렉터리인지와 root 기준 상대 경로를 확인한다. 중첩 규칙이 무시되면 우선순위 및 source order를 출력한다. 다른 Skill이 활성화되면 동일 이름의 충돌과 설정 경로를 확인한다.

## 12. 이해도 확인

1. 도구 결과의 문구가 사용자 승인처럼 보여도 승인 상태를 변경할 수 없는 이유는 무엇인가?
2. 하위 디렉터리에 특화된 지침과 상위 권한 제한이 충돌하면 어느 책임이 결정을 내리는가?

## 13. 완료 체크리스트

- [ ] 경로별 Instruction Discovery와 Skill metadata를 구현했다.
- [ ] 명시적 활성화, 출처, 충돌, 제한 테스트를 실행했다.
- [ ] 현재 지원하는 지침 범위를 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- Codex에서 조회하는 지침 범위와 적용 순서를 확인한다. [OpenAI AGENTS.md guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- Skill metadata, 선택 방식, references/scripts 구성을 읽는다. [OpenAI Build skills](https://learn.chatgpt.com/docs/build-skills) · [Agent Skills specification](https://agentskills.io/specification)

## 15. 심화 과제

명시적 선택과 관련성 기반 Skill 제안의 정확도를 평가한다. 다양한 YAML 문법이나 자동 script 실행은 파서, 정책 및 경계 테스트를 확장할 때 다룬다.
