#!/bin/bash
# Fetch Wikipedia "YYYY–YY Manchester United F.C. season" pages (/wiki/ only; robots.txt allows).
UA="MUFC-history-research/1.0 (dataset build)"
D=/tmp/claude-0/raw/wiki/seasons; mkdir -p $D
for y in $(seq 1878 2026); do
  y2=$(printf "%02d" $(( (y+1) % 100 )))
  [ $y -eq 1899 ] && y2="1900"
  t="${y}%E2%80%93${y2}_Manchester_United_F.C._season"; [ $y -lt 1902 ] && t="${y}%E2%80%93${y2}_Newton_Heath_F.C._season"
  f="$D/$y.html"; [ -s "$f" ] && continue
  code=$(curl -sS -L -m 40 -A "$UA" -o "$f" -w "%{http_code}" "https://en.wikipedia.org/wiki/$t")
  if [ "$code" != "200" ] && [ $y -lt 1902 ]; then
    t2="${y}%E2%80%93${y2}_Newton_Heath_LYR_F.C._season"
    code=$(curl -sS -L -m 40 -A "$UA" -o "$f" -w "%{http_code}" "https://en.wikipedia.org/wiki/$t2")
  fi
  [ "$code" != "200" ] && rm -f "$f"
  echo "$y $code" >> $D/../seasons.log
  sleep 1
done
echo DONE >> $D/../seasons.log
