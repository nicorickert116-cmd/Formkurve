import geom, regions, glbw, numpy as np, pickle, time, sys
T0 = time.time()
def log(*a): print(f'[{time.time() - T0:6.1f}s]', *a, flush=True)
B = pickle.load(open('B1.pkl', 'rb'))
S, F, FU, vt = geom.catmull_clark(len(B['P']), B['F'], B['FU'], B['vt'])
log('cc', S.shape)
P = S @ B['P']
N = geom.vertex_normals(P, F)
# joints dict for regions
J = {}
for b in B['bones']:
    J[b] = B['jpos'][b]; J[b + '_tail'] = B['tails'][b]
J['_nip'] = np.array([0.97, 4.5, 1.29])
R = regions.compute(P, N, J)
log('regions')
pickle.dump(dict(S=S, F=F, FU=FU, vt=vt, P=P, N=N, R=R, J=J), open('B2.pkl', 'wb'))
# smooth region weights on the mesh
A = geom.adjacency(len(P), F)
W = np.stack([R[g] for g in regions.GROUPS], 1)
W = geom.smooth(W, A, iters=6, lam=0.6)
R = {g: W[:, i] for i, g in enumerate(regions.GROUPS)}
pickle.dump(dict(S=S, F=F, FU=FU, vt=vt, P=P, N=N, R=R, J=J), open('B2.pkl', 'wb'))
log('smoothed')
