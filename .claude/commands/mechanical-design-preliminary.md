---
description: Mechanical design PRELIMINARY · 선행설계 [프로젝트] [모듈] — 에이전트를 전부 실행, 산출물은 3D(STEP)와 2D 도면 PDF·DWG
argument-hint: [프로젝트] [모듈]
---

선행설계 명령이다. 인자: $ARGUMENTS

설계 시작과 같은 질문을 한 번에 모아 묻고, 답을 받으면 에이전트를 **전부** 실행한다.

1. Google Drive `00_규칙` 폴더(`1-ioOHxJwon2dXXT7gqgBFuQ8r0HI02Ea`)에서 Rev가 가장 큰 `#YYYYMMDD_공통_설계 규칙_RevN`(2026-12-30 기준 Rev11, ID `1bykNkcvvad5rDvW8SQNomm8c3MZ1C2Uw`)과 `#YYYYMMDD_공통_사용 가이드_RevN`(Rev7, ID `1JXUPQNAywQcOdv2NTr9FUPA062e79siL`)을 읽는다.
2. 대시보드 https://claude.ai/artifact/SpewTfA39w8nvXMfmCx19F 의 `refs` 컬렉션 `r00-guide`(19번 · 20번)와 `r01-rules`를 ArtifactData로 읽는다.
3. 필요 정보를 한 번에 모아 선택형으로 묻는다. 이미 아는 것은 묻지 않는다. **실행 방식은 묻지 않는다** (에이전트 전부 실행).
4. 편성: 기본 7명 전원. 최소 `mech-design-assist`(기구설계 보조) + `design-reviewer`(설계 검토자)는 뺄 수 없다. 사용자가 "최소로" · "절약"이라고 하면 이 2명만 실행한다.
5. 답을 받으면 컨셉 3안을 그림으로 보여 주고 사용자가 한 안을 고른다. 그 뒤 설계 규칙 4장 워크플로의 1단계를 중간 승인 없이 끝까지 진행하고, **2단계(모든 자료를 한꺼번에 전달, 승인 한 번)에서 멈춘다.** 3단계(사용자 직접 설계) 이후는 `설계 시작` 흐름을 따른다.
6. 산출물은 **3D**(조립체 STEP 1개 + 부품별 STEP, 3D 뷰어, 간섭 검사)와 **2D 도면 PDF와 DWG**(A3, 3각법) 둘 다다. 3D는 요청하지 않아도 만든다. 설계 검토자는 간섭 검사 결과와 도면 PDF를 함께 검토한다. STEP·간섭 검사는 CadQuery(pip 설치, 참고용 형상)로 만든다.
7. **유지보수:** `.claude/skills/drawing-set/references/maintenance.md`를 읽고 단계마다 할 일을 한다. 에이전트 지시문에 그 파일을 읽으라고 적고, 전달물에 유지보수 표를 넣는다.
8. 그림 먼저, 공차는 숫자로만, 산출물에 AI·도구 이름을 적지 않는다.

우선순위: 사용자의 그 자리 지시 > 설계 규칙 > 대시보드 작업 지침 > 에이전트 역할 정의.
설계 작업물(STEP, 도면, BOM, PPT)은 "작업물 만들까요?"라고 먼저 묻는다. 단 이 명령의 1단계 흐름 안에서는 0단계 답을 받은 뒤 끝까지 진행한다.
이 파일에는 설계 값, 도면, 사양, 업체·사람 이름을 적지 않는다 (공개 저장소).
