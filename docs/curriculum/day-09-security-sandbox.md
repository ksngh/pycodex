# Day 9 · Security & Sandbox

[전체 일정](README.md) · 예상 3시간

## 1. 학습 목표

검증된 ToolCall을 `ALLOW`, `DENY`, `ASK`로 분류하고 제한된 Docker 컨테이너에서 지정된 Python fixture를 실행한다. 승인 거절, 환경과 경로 제한, runtime timeout을 확인한다.

## 2. 선행 지식

[Day 4](day-04-file-shell-tools.md)의 고정 argv/경로 제약, [Day 5](day-05-workspace-intelligence.md)의 patch 경계, [Day 8](day-08-mcp-integration.md)의 등록 서버 제한을 이어받는다.

## 3. 전체 아키텍처에서의 위치

```mermaid
flowchart LR
    tools["07 Tool Execution"] --> security["09 Permission / Approval"]
    security --> sandbox["09 Docker Sandbox"]
    cli["01 Interface"] --> security
    sandbox --> fixture["제한된 실습 Workspace"]
```

## 4. 핵심 개념

- Permission은 어떤 행동이 범위 안에 있는지 결정한다. Approval은 지정 행동에 대한 사용자 응답이고 Sandbox는 어떤 filesystem·network·process 동작이 가능한지 실행 환경에서 제한한다. 승인 후에는 승인된 인자와 실제 작업이 같은지 재확인한다.
- Least Privilege는 사용할 도구와 파일, 쓰기 권한, 통신, 환경값의 허용 범위를 최소로 둔다. Docker 실습은 고정 이미지, non-root, 네트워크 차단, read-only root와 fixture mount, 임시 쓰기 공간, CPU/메모리/PID 제한을 사용한다. Docker socket, home, 실제 repository, 인증정보는 컨테이너에 전달하지 않는다.
- Prompt Injection은 데이터 안의 문장이 agent에게 정책 변경이나 승인 우회를 요구하는 형태를 포함한다. 자연어 지침보다 정형화된 Permission이 실제 실행을 결정하며 정책 위반은 차단한다.
- Docker가 사용 불가한 경우 구성 오류를 보고한다. 컨테이너 종료와 파이프 정리를 함께 확인한다. 고정 MCP fixture를 제외한 미검증 MCP 서버 실행은 최소 실습의 허용 범위 밖에 둔다.

## 5. 필요한 Python 문법

Frozen dataclass는 요청 값의 계약을 드러낸다. 승인에는 tool 이름, canonical 인자 digest, workspace, policy version, 만료 시각을 포함시킨다. Java에서 승인된 REST operation payload에 ID를 바인딩하는 것과 유사하다. `asyncio.create_subprocess_exec`로 argv를 전달하고 `asyncio.timeout`과 `finally`로 정리를 구성한다.

```python
import hashlib
import json

payload = json.dumps({"target": "fixture.py"}, sort_keys=True)
print(hashlib.sha256(payload.encode()).hexdigest())
```

## 6. 파일 및 클래스 설계

| 파일 | 책임과 계약 |
| --- | --- |
| `security.py` | `PermissionManager.decide(action: ActionSpec) -> Decision`, `ApprovalPolicy.accepts(action, approval) -> bool` |
| `sandbox.py` | `DockerSandbox.run(spec: ApprovedCommand) -> ProcessResult`는 async. 제한된 argv, 환경, output, 수명 관리 |
| `cli.py`, `tools.py` | 승인 요약을 표시하고 상호작용 없는 환경에선 기본 거절. policy callback과 실행기를 조립 |
| `tests/test_security.py`, `tests/test_sandbox.py` | 정책 및 Docker 인자 Mock, 로컬 Docker 통합. `docker` marker 등록 |

## 7. 실행 흐름

```mermaid
flowchart TD
    call["인자 검증을 마친 호출"] --> policy{"정책 판정"}
    policy -->|DENY| fail["차단과 이유 기록"]
    policy -->|ASK| approval{"일치하는 승인"}
    approval -->|거절| fail
    policy -->|ALLOW| execute["정책에 맞는 실행기"]
    approval -->|허용| execute
    execute --> done["결과 또는 timeout과 정리"]
```

## 8. 단계별 구현 실습

| 단계와 목적 | 파일 · 요구사항 · Python 개념 | 입력 → 예상 출력과 완료 조건 | 확인 명령 |
| --- | --- | --- | --- |
| 1. Permission | `security.py`, `tools.py`. 알 수 없는 tool, 금지 경로, 검증되지 않은 서버를 기본 거절한다. 승인 가능한 fixture 실행과 순수 도구를 분류한다. | 고정 테스트 동작 → ASK. Workspace 밖 경로 → DENY | `uv run pytest -q tests/test_security.py -k permission` |
| 2. Approval | `security.py`, `cli.py`. 실행 계획을 화면에 표시하고 대상·인자·policy가 같은 유효 승인만 한 번 사용한다. 인자 변경, 만료, 비대화 모드 거절을 검증한다. | 승인된 fixture → 실행. 승인 후 다른 경로 → 거절 | `uv run pytest -q tests/test_security.py -k approval` |
| 3. Sandbox | `sandbox.py`, `tests/test_sandbox.py`. 고정한 로컬 이미지와 read-only fixture mount, `--network none`, `--cap-drop ALL`, `no-new-privileges`, non-root 및 리소스 제한을 적용한다. 컨테이너 이름/ID로 timeout 뒤 정리를 검증한다. | 고정 Python fixture → 출력과 성공 코드. 장시간 fixture → timeout·컨테이너 정리 | `uv run pytest -q tests/test_sandbox.py -m 'not docker'`, `docker version`, `uv run pytest -q tests/test_sandbox.py -m docker` |

실제 Docker fixture 이미지는 실습 전에 신뢰한 이미지와 테스트 의존성으로 준비해 digest를 기록한다. 실행 단계는 로컬 이미지 사용으로 제한하고 존재 여부부터 확인한다. 임시 실행 디렉터리에는 검토한 일반 파일만 복사한다.

## 9. 힌트

1. **Hint 1** · Permission 값과 승인 응답, 실제 OS 제한을 각각 테스트한다.
2. **Hint 2** · canonical JSON digest, 승인 만료, Docker `inspect`, argv Mock, timeout 후 정리 식별자를 사용한다.
3. **Hint 3** · 입력 확인 → 정책 판정 → 필요한 승인 확인 → 실행 직전 상태 재검증 → 제한 실행 → 컨테이너 제거 확인 순서다.

## 10. 테스트 및 검증

- **Mock** · `uv run pytest -q tests/test_security.py tests/test_sandbox.py -m 'not docker'`. policy 우선순위, 등록되지 않은 행동, 승인 재사용·변조, 의도치 않은 env·mount·network 플래그를 검증한다.
- **Docker 통합** · `uv run pytest -q tests/test_sandbox.py -m docker`. 정상 Python 출력, read-only mount, non-root, 네트워크 설정, 테스트용 비밀값 미전달, timeout 후 정리를 확인한다. daemon·이미지 조건이 충족되지 않으면 Docker 검증은 미실행으로 남긴다.
- **Live API** · 호출 없이 모델 fixture에 차단해야 할 동작이나 가짜 승인 문구를 담아 실행되지 않음을 확인한다.

## 11. 디버깅 가이드

| 증상 | 확인 |
| --- | --- |
| Docker daemon unavailable | daemon이 시작되었는지와 로컬 context를 점검한다. |
| fixture 읽기 오류 | bind mount 원본의 파일 종류와 권한, 컨테이너 UID를 확인한다. |
| timeout 뒤 잔존 | docker CLI 프로세스 종료와 컨테이너 수명 제어가 모두 호출됐는지 확인한다. |

## 12. 이해도 확인

1. `ASK`에서 사용자가 승인해도 허용 범위 밖 mount를 계속 차단해야 하는 이유는 무엇인가?
2. Docker를 사용해도 .git이나 Docker socket을 mount할 경우 어떤 경계가 바뀌는가?

## 13. 완료 체크리스트

- [ ] Permission, Approval, restricted Docker Runner를 구현했다.
- [ ] 정책 및 argv Mock 결과를 기록하고, 가능한 환경에서 Docker 통합을 실행했다.
- [ ] 실행 성공과 미실행 사항을 [진행 기록](../learning/progress.md)에 남겼다.

## 14. 공식 참고 자료

- mount, process limits, network와 user 설정을 확인한다. [docker run](https://docs.docker.com/reference/cli/docker/container/run/) · [Docker bind mounts](https://docs.docker.com/engine/storage/bind-mounts/)
- Codex에서 sandbox 경계와 approval 시점이 담당하는 역할을 비교한다. [OpenAI Agent approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security)

## 15. 심화 과제

다중 사용자나 외부 생성 코드를 더 강하게 격리하려면 별도의 위협 모델과 격리 환경을 설계한다. 실습용 Docker profile을 그 환경의 보안 경계로 바로 확장하기보다 별도 플랫폼의 자원 격리와 프로세스 정리를 검증한다.
