# Relief einer Körperstufe
set -e; cd /home/claude/m3d; s=$1; export STUFE=$s
python3 -W ignore flows2.py w/f$s.npz w/L12f.npz w/tex13.npz w/fa$s.npy
python3 -W ignore photo.py --n 480 --fit w/f$s.npz --flow w/fa$s.npy --light w/ph4.npz --mclr .0005 --lam 3 --bend .33 --con .25 --pw 2 --out w/pr$s.npz 2>&1 | grep Farb | sed -n '1p;$p'
python3 -W ignore post_s.py w/pr$s.npz w/p$s.npz | tail -1
