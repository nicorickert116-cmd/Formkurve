import numpy as np
def rc(k, d='rc4'):
    a = np.fromfile(f'{d}/r_{k}.bin', np.float32).reshape(-1, 7)
    idx = a[:, 0].view(np.int32)
    X = np.full((720 * 432, 3), np.nan, np.float32); N = np.full((720 * 432, 3), np.nan, np.float32)
    X[idx] = a[:, 1:4]; N[idx] = a[:, 4:7]
    return X.reshape(720, 432, 3), N.reshape(720, 432, 3)
