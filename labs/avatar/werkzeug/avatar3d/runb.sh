set -e; cd /home/claude/m3d; G=$1; N=$2; TI=$3; FL=$4; L=$5
python3 bake3.py $G $FL $L w/t$N.npz 7 $TI >/dev/null 2>&1
python3 compose.py $G w/t$N.npz w/tex$N.npz 2>&1 | grep Grund
python3 slope.py $G $L w/tex$N.npz $FL 2>/dev/null
