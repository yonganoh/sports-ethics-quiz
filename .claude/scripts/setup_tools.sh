#!/usr/bin/env bash
# 설계·PPT 검사 도구 설치. 있는 것은 건너뛴다. 방을 새로 열었을 때 한 번 실행한다.
set -u
need=()
for p in cadquery ezdxf ezdwg python-pptx; do
  m=${p/python-pptx/pptx}
  python3 -c "import importlib.util,sys;sys.exit(importlib.util.find_spec('$m') is None)" || need+=("$p")
done
[ ${#need[@]} -gt 0 ] && { echo "설치: ${need[*]}"; pip install -q "${need[@]}" 2>&1 | grep -iv 'warning' ; }
if ! fc-list | grep -qi 'NotoSansCJK\|Noto Sans KR'; then
  echo "설치: 한글 글꼴"; (apt-get install -y -qq fonts-noto-cjk || { apt-get update -qq; apt-get install -y -qq fonts-noto-cjk; }) >/dev/null 2>&1
fi
rc=0
python3 -c 'import cadquery, ezdxf, ezdwg, pptx' || rc=1
fc-list | grep -qi 'NotoSansCJK\|Noto Sans KR' || { echo "한글 글꼴 설치 안 됨"; rc=1; }
[ $rc = 0 ] && echo "도구 준비됨" || echo "일부 설치 실패: 위 내용을 사용자에게 알린다"
exit $rc
