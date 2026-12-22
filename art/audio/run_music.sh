#!/bin/sh
# render the given pieces one after another (memory friendly)
for m in "$@"; do python music.py $m > "$TEMP/m_$m.log" 2>&1; done; python manifest.py
