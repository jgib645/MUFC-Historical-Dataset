#!/bin/bash
UA="MUFC-history-research/1.0 (dataset build)"
D=/tmp/claude-0/raw/wiki/players; mkdir -p $D
while read t; do
  f="$D/$t.html"; [ -s "$f" ] && continue
  code=$(curl -sS -L -m 40 -A "$UA" -o "$f" -w "%{http_code}" "https://en.wikipedia.org/wiki/$t")
  [ "$code" != "200" ] && rm -f "$f"
  echo "$(date +%T) $t $code" >> $D/../players.log
  sleep 1
done < /tmp/claude-0/work/wiki_titles.txt
echo DONE >> $D/../players.log
