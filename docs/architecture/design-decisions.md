# 설계 결정

상태는 커리큘럼의 초기 설계다. 실습에서 대안과 결과를 확인하면 [구현 메모](../learning/implementation-notes.md)에 결정을 기록한다.

| 결정 | 근거와 채택 범위 | 재검토 조건 |
| --- | --- | --- |
| SDK 직접 호출과 async Protocol | OpenAI SDK에 HTTP, 직렬화, transport를 맡긴다. PyCodex가 Loop, Registry, Dispatcher, Context, 상태와 Scheduler를 구현한다. Day 1의 async 호출 경계를 Day 11에서 여러 Task가 재사용한다. | 반복되는 SDK 수명 관리 또는 교체할 provider가 생길 때 |
| 명시적 Item 이력 | Output Items를 원형과 순서에 맞게 후속 입력에 이어붙이고 요청마다 instructions를 구성한다. `store=False` 실습에서는 모델에 따라 문서의 encrypted reasoning 재전송 옵션을 확인한다. | provider별 대화 상태를 실측 비교할 때 |
| 전이와 예산을 Core에서 소유 | 모델 라운드, tool 횟수, deadline, 공용 실행 예산을 런타임이 확인한다. SDK retry를 끄고 Agent Core의 모델 retry를 한곳에 둔다. 사용자 취소와 런타임 실패를 다른 종료 사유로 기록한다. | 다른 취소·타임아웃 보장이 필요한 실행기를 도입할 때 |
| 초기 파일 제한을 먼저 도입 | 실습 fixture root와 고정 작업을 Day 4에 적용한다. Day 9에서 Permission Manager와 Docker profile을 추가한다. Worktree는 코드 작업의 분리 단위로 쓴다. | 신뢰할 수 없는 프로젝트나 다중 사용자 실행을 지원할 때 |
| Instruction 출처 관리 | 하네스 정책, 사용자 요청, 적용 가능한 프로젝트 지침, Skill 지침을 Context에 출처와 함께 둔다. 도구 결과와 외부 리소스는 데이터로 다루고 권한은 코드에서 판단한다. | 신뢰 설정을 여러 프로젝트에 전파할 때 |
| 로컬 MCP SDK v2 | 고정된 등록 서버와 검토한 도구만 연결한다. SDK가 transport와 프로토콜을 처리하고 PyCodex가 namespace, 검증, 승인 및 결과 수명을 관리한다. | 인증된 원격 서버, transport 재연결 또는 추가 Capability가 필요할 때 |
| 순차 DAG 후 bounded fan-out | 먼저 ready set과 실패 전파를 검증한다. Worker별 Context와 Worktree를 두고 결과를 안정된 순서로 통합한다. | 여러 작업이 동일 파일을 수정하는 사례가 잦아질 때 |
| SQLite를 복구 기준으로 사용 | 상태·이벤트·체크포인트를 한 트랜잭션에 두고 JSONL은 내보내기로 만든다. 외부 효과는 불명확한 실패를 복구 과정에서 조정한다. | 이벤트만으로 상태를 재생하거나 다중 writer를 지원할 때 |
| 완료 판정에 Evidence 요구 | Verification Skill은 모델의 진행 방식을 안내한다. Hook은 시점에 실행할 정책을 연결하고 Gate는 현재 근거로 상태 전이를 결정한다. Grader는 Gate 외부에서 결과를 확인한다. | 변경 범위별 근거 선택으로 비용 절감 실험을 할 때 |
| 로그를 작은 안전한 레코드로 유지 | 원본 인자·결과 대신 크기, 마스킹된 미리보기, 안정된 식별자를 기록한다. 모델의 비공개 추론은 수집 대상에서 제외하며 API Usage나 도구 이벤트로 궤적을 설명한다. | 민감도 정책이 정립되고 별도 저장소가 필요할 때 |

[전체 구성도](overview.md) · [실행 흐름](execution-flow.md) · [커리큘럼](../curriculum/README.md)
