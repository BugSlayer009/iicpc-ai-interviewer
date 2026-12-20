#!/usr/bin/env bash
# Run the system through the real harness on every sample candidate, in both modes, then repro and rank.
# Usage:  STARTER_KIT_DIR=/path/to/starter-kit tools/run_all.sh
set -u
KIT="${STARTER_KIT_DIR:?set STARTER_KIT_DIR to the starter-kit folder}"
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${OUT_DIR:-$HERE/runs}"
CLASS="$HERE/entry.py:Copilot"
fail=0
mkdir -p "$OUT"
cd "$KIT" || exit 3
export PYTHONPATH="$KIT${PYTHONPATH:+:$PYTHONPATH}"
h() { python3 -m harness "$@" >"$OUT/last.txt" 2>&1; echo $?; }

printf '%-14s %-10s %-10s %-8s %s\n' candidate copilot ai_only repro start_s
for dir in "$KIT"/candidates/candidate_*; do
  id="$(basename "$dir")"
  a=$(h run --class "$CLASS" --candidate "$dir" --script "$HERE/tools/scripts/copilot4.json" --out "$OUT/$id-copilot-$$")
  grep -q "No problems found" "$OUT/last.txt" || a="$a(prob)"
  grep -qi "warning" "$OUT/last.txt" && a="$a(warn)"
  b=$(h run --class "$CLASS" --candidate "$dir" --mode ai_only --script "$HERE/tools/scripts/ai_only6.json" --out "$OUT/$id-ai-$$")
  grep -q "No problems found" "$OUT/last.txt" || b="$b(prob)"
  grep -qi "warning" "$OUT/last.txt" && b="$b(warn)"
  r=$(h repro --class "$CLASS" --candidate "$dir" --script "$HERE/tools/scripts/copilot4.json" --out "$OUT/$id-repro-$$")
  s=$(python3 -c "import json,sys;print(round(json.load(open('$OUT/$id-copilot-$$/latency.json'))['start_seconds'],3))" 2>/dev/null)
  printf '%-14s %-10s %-10s %-8s %s\n' "$id" "$a" "$b" "$r" "$s"
  [ "$a" = 0 ] && [ "$b" = 0 ] && [ "$r" = 0 ] || fail=1
done

# ranking: interview every candidate with the SAME job description, then rank
runs=""
for dir in "$KIT"/candidates/candidate_*; do
  id="$(basename "$dir")"
  c=$(h run --class "$CLASS" --candidate "$dir" --job-description "$KIT/ranking/job_description.md" \
      --script "$HERE/tools/scripts/copilot4.json" --out "$OUT/$id-rank-$$")
  [ "$c" = 0 ] || fail=1
  runs="$runs $OUT/$id-rank-$$"
done
k=$(h rank --class "$CLASS" --runs $runs --out "$OUT/ranking-$$")
printf 'rank exit code: %s\n' "$k"
[ "$k" = 0 ] || fail=1
[ "$fail" = 0 ] && echo "ALL OK" || echo "SOMETHING FAILED (see $OUT)"
exit "$fail"
