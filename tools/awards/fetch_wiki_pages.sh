#!/bin/bash
UA="MUFC-history-research/1.0 (dataset build)"
D=/tmp/wk; mkdir -p $D
while read t; do [ -z "$t" ] && continue
 f="$D/$(echo "$t"|tr '/' '_').html"; [ -s "$f" ] && continue
 enc=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=\"()_,'\"))" "$t")
 code=$(curl -sS -L -m 40 -A "$UA" -o "$f" -w "%{http_code}" "https://en.wikipedia.org/wiki/$enc")
 [ "$code" != "200" ] && rm -f "$f"; echo "$code $t"; sleep 1
done < "$1"
