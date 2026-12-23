# Licht des Videos, Haut (zwei Durchgänge)
set -e; cd /home/claude/m3d; s=$1; export STUFE=$s; P=w/p$s.npz
python3 -W ignore flows2.py $P w/L12f.npz w/tex13.npz w/fb$s.npy
python3 -W ignore light2.py $P w/fb$s.npy w/tex13.npz w/Ls$s.npz >/dev/null; python3 -W ignore mcfix.py w/Ls$s.npz w/Ls${s}f.npz; cp /tmp/mc1.png /tmp/mc_$s.png
python3 -W ignore bake3.py $P w/fb$s.npy w/Ls${s}f.npz w/ts$s.npz 7 w/tex13.npz | tail -1
python3 -W ignore compose_s.py $P w/ts$s.npz w/texs$s.npz | grep Grund
python3 -W ignore flows2.py $P w/Ls${s}f.npz w/texs$s.npz w/fc$s.npy
python3 -W ignore bake3.py $P w/fc$s.npy w/Ls${s}f.npz w/ts$s.npz 7 w/texs$s.npz | tail -1
python3 -W ignore compose_s.py $P w/ts$s.npz w/texs$s.npz | grep Grund; cp /tmp/tex.png /tmp/tex_$s.png
python3 -W ignore haut_s.py $P w/texs$s.npz w/ts$s.npz w/hs$s.npz; cp /tmp/tex.png /tmp/tex_$s.png
