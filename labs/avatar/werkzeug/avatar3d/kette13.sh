cd /home/claude/m3d; rm -f /tmp/k13.txt
while pgrep -f "weich_lauf.py bench" >/dev/null; do sleep 2; done
python3 -W ignore knie_ein.py bench pullup > /tmp/ke.txt 2>&1
(python3 -W ignore ao_sq.py > /tmp/ao1.txt 2>&1) & (python3 -W ignore ao_u.py > /tmp/ao2.txt 2>&1); wait
python3 -W ignore ueb_pack.py > /tmp/pk.txt 2>&1; python3 -W ignore packen.py > /tmp/pk2.txt 2>&1; python3 -W ignore bau12.py > /tmp/ba.txt 2>&1; echo fertig > /tmp/k13.txt
