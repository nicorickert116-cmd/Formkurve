set -e; cd /home/claude/m3d; G=$1; FI=$2; TI=$3; N=$4   # Geometrie, Fluss-Start, Textur-Start, Kennung
python3 flows2.py $G $5 $TI w/fl$N.npy 2>/dev/null
python3 light2.py $G w/fl$N.npy $TI w/L$N.npz >/dev/null 2>&1
python3 bake3.py $G w/fl$N.npy w/L$N.npz w/t$N.npz 7 $TI >/dev/null 2>&1
python3 compose.py $G w/t$N.npz w/tex$N.npz 2>&1 | grep Grund
python3 slope.py $G w/L$N.npz w/tex$N.npz w/fl$N.npy 2>/dev/null
