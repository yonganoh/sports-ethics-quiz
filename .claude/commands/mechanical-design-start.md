---
description: Mechanical design START · 설계 시작 [프로젝트] [모듈] — 질문·컨셉 3안 → 에이전트 끝까지 → 승인 1번 → 사용자 설계 → 바뀐 자료만 재제작
argument-hint: [프로젝트] [모듈]
---

설계 시작 명령이다. 인자: $ARGUMENTS

1. Google Drive `00_규칙` 폴더(`1-ioOHxJwon2dXXT7gqgBFuQ8r0HI02Ea`)에서 Rev가 가장 큰 `#YYYYMMDD_공통_설계 규칙_RevN`(2026-12-30 기준 Rev12, ID `12RTLwOowj12eNXfc1d16VCi_gXevKO03`)과 `#YYYYMMDD_공통_사용 가이드_RevN`(Rev7, ID `1JXUPQNAywQcOdv2NTr9FUPA062e79siL`)을 읽는다.
2. 대시보드 https://claude.ai/artifact/SpewTfA39w8nvXMfmCx19F 의 `refs` 컬렉션 `r00-guide`를 ArtifactData로 읽는다.
3. 설계 규칙 4장의 워크플로대로 진행한다. 새 프로젝트면 사용 가이드 1장 구조로 폴더를 묻지 않고 만든다 (위치를 모르면 그것만 묻는다).
   - **0단계:** 필요 정보를 한 번에 모아 선택형으로 묻는다(이미 아는 것은 묻지 않는다). 실행 방식(에이전트 7명 실행 / 절약)도 같이 묻는다. 답을 받으면 컨셉 3안을 그림으로 보여 주고 사용자가 한 안을 고른다.
   - **1단계 (중간 승인 없음):** `system-design` → `mech-design-assist` → 메인(컨셉 그림·3D·도면 PDF·DWG) → `electrical-liaison`(프로젝트 전기협의표 `70_전기협의`에 모듈 행 추가) → `assembly-reviewer` → `install-reviewer`(설치 방법 · 인원 편성) → `design-reviewer`(설계 검토 보고서 + 설계 지침서) → `docs-presenter` + 메인(BOM · 조립설명서 초안 · 조립 동영상).
   - **2단계:** 모든 도면과 자료를 한꺼번에 전달하고 승인을 한 번 받는다.
   - **3단계:** 사용자가 직접 설계해 변경된 STEP과 변경된 자료를 전달한다. 메인이 가장 먼저 시스템설계 DWG의 화각과 대조하고(바뀌면 안 된다), 그다음 변경 목록을 정리한다.
   - **4단계:** 메인이 간섭 검사를 하고 `design-reviewer`가 짧게 확인한다. 바꿔야 하는 자료만 사용자에게 묻는다.
   - **5단계:** 고른 자료만 새 Rev로 다시 만든다. 발표 PPT는 이 단계에서 만든다.
   - **유지보수 (모든 단계):** `.claude/skills/drawing-set/references/maintenance.md`를 읽고 단계마다 할 일을 한다. 0단계 질문과 3안 비교에도 넣고, 에이전트 지시문에 그 파일을 읽으라고 적는다. 2단계 전달물에 유지보수 표를 넣는다.
4. 에이전트가 부족 정보 목록을 돌려주면 그때는 멈추고 사용자에게 묻는다.

우선순위: 사용자의 그 자리 지시 > 설계 규칙 > 대시보드 작업 지침 > 에이전트 역할 정의.
설계 작업물(STEP, 도면, BOM, PPT)은 "작업물 만들까요?"라고 먼저 묻는다. 단 이 명령의 1단계 흐름 안에서는 0단계 답을 받은 뒤 끝까지 진행한다.
이 파일에는 설계 값, 도면, 사양, 업체·사람 이름을 적지 않는다 (공개 저장소).
