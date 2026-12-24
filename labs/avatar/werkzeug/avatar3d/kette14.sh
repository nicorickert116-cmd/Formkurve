cd /home/claude/m3d
python3 -W ignore ao_sq.py > /tmp/ao1.txt 2>&1 &
python3 -W ignore ao_u.py > /tmp/ao2.txt 2>&1 &
wait
python3 -W ignore ueb_pack.py > /tmp/pk.txt 2>&1
python3 -W ignore packen.py > /tmp/pk2.txt 2>&1
python3 version.py v13
tail -n 2 /tmp/ao1.txt /tmp/ao2.txt /tmp/pk.txt /tmp/pk2.txt
