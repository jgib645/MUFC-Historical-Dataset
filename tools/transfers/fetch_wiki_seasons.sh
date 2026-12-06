#!/bin/bash
UA="MUFC-history-research/1.0 (dataset build)"
D=/tmp/wiki_seasons
for y in $(seq 1902 2026); do
  y2=$(printf "%02d" $(( (y+1) % 100 )))
  [ $y -eq 1999 ] && y2="2000"
  t="${y}%E2%80%93${y2}_Manchester_United_F.C._season"
  f="$D/$y.html"; [ -s "$f" ] && continue
  code=$(curl -sS -L -m 40 -A "$UA" -o "$f" -w "%{http_code}" "https://en.wikipedia.org/wiki/$t")
  [ "$code" != "200" ] && rm -f "$f"
  echo "$y $code" >> $D/fetch.log
  sleep 1
done
echo DONE >> $D/fetch.log
