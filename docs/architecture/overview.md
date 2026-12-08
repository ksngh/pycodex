# 아키텍처 개요

## 현재 상태

Git 저장소가 초기화되어 있으며 커리큘럼과 설계 문서가 있다. 애플리케이션 패키지, 테스트, lockfile은 Day 0에서 작성한다. 아래 구성도는 PyCodex의 목표 설계이며, Codex의 공개 기능 문서는 학습용 참조다. [Day 0](../curriculum/day-00-project-setup.md)

## 목표 13개 레이어

화살표는 대표 실행 요청이나 데이터 전달 방향이다. import 방향은 [모듈 의존 관계](module-dependencies.md)에 정의한다.

```mermaid
flowchart LR
    cli["01 Interface"] --> orchestration["11 Orchestration"]
    cli --> agent["04 Agent Core"]
    config["02 Configuration & Environment"] --> cli
    config --> model["03 Model Interface"]
    orchestration --> agent
    agent --> context["05 Context"]
    context --> instructions["06 Instruction & Knowledge"]
    agent --> model
    agent --> tools["07 Tool Execution"]
    tools --> security["09 Security"]
    security --> workspace["08 Workspace Intelligence"]
    security --> integration["10 Integration"]
    agent --> persistence["12 Persistence"]
    agent --> reliability["13 Reliability"]
    tools --> reliability
    reliability --> persistence
```

- Day 0–3에서 CLI·설정·모델·도구·Loop 입출력 계약을 연결한다.
- Day 4–9에서 Workspace·Context·Instruction·MCP와 실행 정책을 연결한다.
- Day 10–12에서 Scheduler와 Worker가 공통 Runtime을 이용하고, Run 진행을 SQLite에 저장한다.
- Day 13–15에서 Completion Gate가 검증 근거를 확인하고, Trace와 평가 결과를 통해 변경 효과를 비교한다.

[레이어별 책임](layer-responsibilities.md) · [실행 흐름](execution-flow.md) · [설계 결정](design-decisions.md) · [전체 일정](../curriculum/README.md)
