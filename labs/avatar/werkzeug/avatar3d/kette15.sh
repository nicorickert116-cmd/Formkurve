cd /home/claude/m3d
for u in squat bench pullup; do python3 -W ignore relief_ein.py $u 2>&1 | tail -1; done
bash kette14.sh | tail -1
