---
description: Mechanical design CONTINUE · 설계 이어서 [모듈] — 최신 핸드오프를 읽고 현재 상태를 5줄로 보고한 뒤 이어서 진행
argument-hint: [모듈]
---

설계 이어서 명령이다. 인자: $ARGUMENTS

1. Google Drive `00_규칙` 폴더(`1-ioOHxJwon2dXXT7gqgBFuQ8r0HI02Ea`)에서 Rev가 가장 큰 `#YYYYMMDD_공통_설계 규칙_RevN`(2026-12-30 기준 Rev12, ID `12RTLwOowj12eNXfc1d16VCi_gXevKO03`)과 `#YYYYMMDD_공통_사용 가이드_RevN`(Rev7, ID `1JXUPQNAywQcOdv2NTr9FUPA062e79siL`)을 읽는다.
2. 대시보드 https://claude.ai/artifact/SpewTfA39w8nvXMfmCx19F 의 `refs` 컬렉션 `r00-guide`와 `modules` 컬렉션의 해당 모듈 문서를 ArtifactData로 읽는다.
3. 해당 프로젝트 `00_공통`(종검II는 아직 운영판 `00_공통` `15u06EtC0vnFFmyq2Yp0gJsORWnM7vSH_`)과 모듈 폴더에서 제목에 `핸드오프`가 들어간 해당 모듈의 최신 파일(날짜·Rev가 가장 큰 것)을 읽는다.
   - 같은 `00_공통`에 `통합 지시·현황판`이 있으면 Rev가 가장 큰 것도 읽는다. 이 모듈에 `대기` 지시가 있으면 보고 맨 앞에 보여 주고, 사용자가 이 방에서 확인한 뒤에만 진행한다.
4. **현재 상태를 5줄로 보고**한다 (결정된 것, 진행 중인 것, 남은 질문, 다음 할 일).
5. 사용자가 확인하면 하던 곳부터 이어서 진행한다. 승인은 워크플로의 2단계(전부 전달)와 4단계(바꿀 자료 질문)에서 받는다.
6. **유지보수:** `.claude/skills/drawing-set/references/maintenance.md`를 읽는다. 이 모듈에 유지보수 표가 없으면 보고에 "유지보수 표 없음"이라고 적고 다음 할 일에 넣는다. 고칠 곳은 제안만 한다.

인자가 없으면 어느 모듈인지 먼저 묻는다. 지시 없이 Drive 파일을 고치지 않는다.
