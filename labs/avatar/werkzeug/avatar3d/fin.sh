set -e; cd /home/claude/m3d; I=$1; O=$2; FL=$3; TI=$4; LI=$5
python3 photo.py --n 480 --flow $FL --light w/ph4.npz --mclr .0005 --lam 3 --bend .33 --con .25 --pw 2 --out w/ph$O.npz 2>&1 | grep Farb | tail -1
cp w/ph$O.npz w/phr$O.npz; python3 post.py w/phr$O.npz w/ph$O.npz 2>/dev/null | tail -1
python3 flows2.py w/ph$O.npz $LI $TI w/fl$O.npy 2>/dev/null
python3 light2.py w/ph$O.npz w/fl$O.npy $TI w/L$O.npz >/dev/null 2>&1; python3 mcfix.py w/L$O.npz w/L${O}f.npz
bash runb.sh w/ph$O.npz $O $TI w/fl$O.npy w/L${O}f.npz
python3 ao.py w/ph$O.npz w/ao$O.npy 2>/dev/null
python3 export.py w/ph$O.npz w/L${O}f.npz w/tex$O.npz w/ao$O.npy 2>/dev/null
python3 vgl.py w/ph$O.npz
