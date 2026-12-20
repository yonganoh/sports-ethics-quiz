#!/usr/bin/env bash
# PreToolUse(Bash) 훅: git commit / git push 직전에 공개 저장소 보호 검사.
# 걸리면 exit 2 (명령 차단, 사유는 stderr). 해당 없는 명령은 조용히 통과.
set -u
input=$(cat)
cmd=$(printf '%s' "$input" | python3 -I -c 'import sys,json;print(json.load(sys.stdin).get("tool_input",{}).get("command",""))' 2>/dev/null || true)
case "$cmd" in
  *"git commit"*|*"git push"*) ;;
  *) exit 0 ;;
esac

root=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0
cd "$root" || exit 0
here=$(cd "$(dirname "$0")" && pwd)
cfg="$here/public-guard.toml"
terms="${GUARD_TERMS_FILE:-$HOME/.config/public-guard/terms.txt}"   # 저장소 밖: 한 줄에 정규식 하나(이름·ID 등)

if command -v gitleaks >/dev/null 2>&1; then
  tmp=$(mktemp); cp "$cfg" "$tmp"
  if [ -f "$terms" ]; then
    i=0
    while IFS= read -r line; do
      [ -z "$line" ] && continue; case "$line" in \#*) continue;; esac
      i=$((i+1))
      printf '\n[[rules]]\nid = "private-term-%s"\ndescription = "비공개 용어"\nregex = '"'''"'%s'"'''"'\n' "$i" "$line" >> "$tmp"
    done < "$terms"
  fi
  case "$cmd" in
    *"git push"*)
      range="@{u}..HEAD"; git rev-parse --verify -q '@{u}' >/dev/null 2>&1 || range="origin/main..HEAD"
      git rev-parse --verify -q "${range%%..*}" >/dev/null 2>&1 || { rm -f "$tmp"; exit 0; }
      out=$(gitleaks git --no-banner --redact -c "$tmp" --log-opts="$range" 2>&1); rc=$? ;;
    *)            out=$(gitleaks git --no-banner --redact -c "$tmp" --staged 2>&1); rc=$? ;;
  esac
  rm -f "$tmp"
  if [ $rc -ne 0 ]; then
    printf '공개 저장소 보호: 커밋·푸시를 막았습니다. 아래 항목을 빼거나 비공개 위치(Drive)로 옮기세요.\n%s\n' "$out" >&2
    exit 2
  fi
  exit 0
fi

# gitleaks 가 없을 때의 간이 검사 (같은 규칙의 핵심만)
diff=$(git diff --cached -U0 -- . ':!CLAUDE.md' ':!.claude/commands/*.md' ':!.claude/agents/*.md' 2>/dev/null)
names=$(git diff --cached --name-only 2>/dev/null)
bad=""
printf '%s\n' "$names" | grep -Eiq '\.(sldprt|sldasm|slddrw|step|stp|dwg|dxf|pptx|xlsx|xls|pdf)$' && bad="$bad 설계·자료 파일;"
printf '%s\n' "$diff" | grep -E '^\+' | grep -Ev '^\+\+\+' | grep -Eq '(folders/|/d/|[?&]id=)[A-Za-z0-9_-]{25,}|\b1[A-Za-z0-9_-]{32}\b|claude\.ai/(code/)?artifact/' \
  && bad="$bad Drive·아티팩트 ID;"
if [ -f "$terms" ]; then
  printf '%s\n' "$diff" | grep -E '^\+' | grep -Eq -f "$terms" && bad="$bad 비공개 용어;"
fi
if [ -n "$bad" ]; then
  printf '공개 저장소 보호(간이 검사, gitleaks 없음): 막았습니다 →%s\n' "$bad" >&2
  exit 2
fi
exit 0
