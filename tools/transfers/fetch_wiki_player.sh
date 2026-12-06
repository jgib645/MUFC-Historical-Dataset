#!/bin/bash
# Fetch one Wikipedia player article: fetch_wiki_player.sh P##### Title. Run with: tr "\t\n" "\0\0" < titles.tsv | xargs -0 -P 4 -n 2 ./fetch_wiki_player.sh
pid=$1; t=$2; f=/tmp/wiki_players/$pid.html; [ -s "$f" ] && exit 0
enc=$(python3 -I -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$t")
code=$(curl -sS -L -m 40 -A "MUFC-history-research/1.0 (dataset build)" -o "$f" -w "%{http_code}" "https://en.wikipedia.org/wiki/$enc")
[ "$code" != "200" ] && rm -f "$f"
echo "$pid $t $code" >> /tmp/wiki_players/fetch.log
sleep 0.5
