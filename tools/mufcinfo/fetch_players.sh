#!/bin/bash
cd /tmp/claude-0/raw && mkdir -p players
grep -ohE 'a-z_player_archive_pages/[^"]+\.html' az/*.html | sed 's#.*/##' | sort -u > players.txt
while read f; do
  [ -s players/$f ] && continue
  for try in 1 2 3; do
    code=$(curl -sS -m 40 -A "Mozilla/5.0 (compatible; MUFC-research)" -o players/$f -w "%{http_code}" "https://www.mufcinfo.com/manupag/a-z_player_archive/a-z_player_archive_pages/$f")
    [ "$code" = "200" ] && break
    rm -f players/$f; sleep 10
  done
  echo "$(date +%T) $f $code" >> fetch.log
  sleep $((3 + RANDOM % 2))
done < players.txt
echo DONE >> fetch.log
