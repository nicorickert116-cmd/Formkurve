set -e; cd /home/claude/m3d; O=$1; TI=$2; LI=$3
python3 flows2.py w/ph$O.npz $LI $TI w/fl$O.npy 2>/dev/null; bash runb.sh w/ph$O.npz $O $TI w/fl$O.npy $LI
python3 ao.py w/ph$O.npz w/ao$O.npy 2>/dev/null; python3 export.py w/ph$O.npz $LI w/tex$O.npz w/ao$O.npy 2>/dev/null; python3 vgl.py w/ph$O.npz
