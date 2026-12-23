cd /home/claude/m3d; export OMP_NUM_THREADS=1
(for s in 3 1; do python3 -W ignore hose_s.py $s; done) > /tmp/h31.log 2>&1 &
(for s in 4 5; do python3 -W ignore hose_s.py $s; done) > /tmp/h45.log 2>&1 &
wait; python3 -W ignore ao_s.py 21345 > /tmp/ao.log 2>&1; echo fertig >> /tmp/ao.log
