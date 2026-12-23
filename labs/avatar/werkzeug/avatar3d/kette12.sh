cd /home/claude/m3d; rm -f /tmp/k12.txt
(NUR=squat python3 -W ignore gelenk.py > /tmp/g1.txt 2>&1) & (NUR=bench python3 -W ignore gelenk.py > /tmp/g2.txt 2>&1); wait
NUR=pullup python3 -W ignore gelenk.py > /tmp/g3.txt 2>&1
rm -f w/weich_*.npz; python3 -W ignore weich_lauf.py squat bench pullup > /tmp/wl.txt 2>&1
(python3 -W ignore ao_sq.py > /tmp/ao1.txt 2>&1) & (python3 -W ignore ao_u.py > /tmp/ao2.txt 2>&1); wait
python3 -W ignore ueb_pack.py > /tmp/pk.txt 2>&1; python3 -W ignore packen.py > /tmp/pk2.txt 2>&1; echo fertig > /tmp/k12.txt
