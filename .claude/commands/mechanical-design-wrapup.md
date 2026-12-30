---
description: Mechanical design WRAP-UP · 설계 정리 — 그날 결정·변경·남은 질문을 핸드오프 파일로 저장하고 대시보드 갱신
---

설계 정리 명령이다. 인자: $ARGUMENTS

0. `.claude/skills/drawing-set/references/design-doc-standard.md`를 읽는다. 핸드오프는 5번 순서로 쓴다.
1. 이번 대화에서 나온 **결정, 변경, 남은 질문**을 모은다. [확정] [가정] [미확인] 표시를 유지한다.
   - **유지보수 표**를 최신으로 고쳐 같이 넣는다 (`.claude/skills/drawing-set/references/maintenance.md`). 그날 바뀐 것 때문에 떼거나 점검하기 어려워진 곳이 있으면 적는다. 표가 없으면 남은 일에 올린다.
2. 저장 전에 핸드오프 내용을 사용자에게 보여 주고 확인을 받는다.
3. 확인되면 `#YYYYMMDD_프로젝트 이름_모듈 이름 핸드오프_RevN.md`로 해당 프로젝트 `00_공통`(종검II는 운영판 `00_공통` `15u06EtC0vnFFmyq2Yp0gJsORWnM7vSH_`)에 저장한다. 이전 Rev는 같은 폴더 `99_이력`으로 옮긴다.
   - 핸드오프 맨 위에 **상위 방 보고 5줄**을 넣는다: 확정, 바뀐 값(이전 → 지금), 막힌 것, 결론을 뒤집을 수 있는 [미확인]과 그 범위(아래·위 한계), 다른 모듈에 주는 영향.
   - `통합 지시·현황판`은 이 방에서 고치지 않는다. 상위 방이 핸드오프를 읽고 고친다.
4. 대시보드 https://claude.ai/artifact/SpewTfA39w8nvXMfmCx19F 의 `modules` 컬렉션 해당 모듈 메모를 갱신한다 (ArtifactData).

글은 적게, 결론 먼저. 산출물에 AI·도구 이름을 적지 않는다. 설계 문제점은 채팅으로 끝내지 않고 설계검토서로 남긴다.
