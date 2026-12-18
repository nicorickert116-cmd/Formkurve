// Strahlen durch jeden Körperpixel jedes Winkelbilds bis zur Oberfläche des 3D-Modells (geglättetes Belegungsfeld).
// Aufruf: raycast field.bin params.txt sil.bin outdir
// params.txt wie carve (F beta xc yc ppx ppy sign | gx0 gx1 gy0 gy1 gz0 gz1 vs | tol n | n x (Winkel dx dy))
// Ausgabe je Bild outdir/r_K.bin: je Körperpixel int32 Index, float32 X Y Z, float32 Nx Ny Nz (NaN = kein Treffer)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define H 720
#define W 432
static float *fld; static int nx, ny, nz; static float gx0, gy0, gz0, vs;
static inline float at(int ix, int iy, int iz) {
  if (ix < 0 || iy < 0 || iz < 0 || ix >= nx || iy >= ny || iz >= nz) return 0.f;
  return fld[((size_t)iy * nz + iz) * nx + ix];
}
static inline float samp(float X, float Y, float Z) {
  float fx = (X - gx0) / vs - .5f, fy = (Y - gy0) / vs - .5f, fz = (Z - gz0) / vs - .5f;
  int ix = (int)floorf(fx), iy = (int)floorf(fy), iz = (int)floorf(fz);
  float ax = fx - ix, ay = fy - iy, az = fz - iz;
  float c00 = at(ix, iy, iz) * (1 - ax) + at(ix + 1, iy, iz) * ax;
  float c10 = at(ix, iy + 1, iz) * (1 - ax) + at(ix + 1, iy + 1, iz) * ax;
  float c01 = at(ix, iy, iz + 1) * (1 - ax) + at(ix + 1, iy, iz + 1) * ax;
  float c11 = at(ix, iy + 1, iz + 1) * (1 - ax) + at(ix + 1, iy + 1, iz + 1) * ax;
  return (c00 * (1 - ay) + c10 * ay) * (1 - az) + (c01 * (1 - ay) + c11 * ay) * az;
}
int main(int argc, char **argv) {
  FILE *f = fopen(argv[2], "r");
  float F, beta, xc, yc, ppx, ppy, sgn, gx1, gy1, gz1; int tol, n;
  float th[256], fdx[256], fdy[256];
  if (fscanf(f, "%f %f %f %f %f %f %f", &F, &beta, &xc, &yc, &ppx, &ppy, &sgn) != 7) return 1;
  if (fscanf(f, "%f %f %f %f %f %f %f", &gx0, &gx1, &gy0, &gy1, &gz0, &gz1, &vs) != 7) return 1;
  if (fscanf(f, "%d %d", &tol, &n) != 2) return 1;
  for (int k = 0; k < n; k++) if (fscanf(f, "%f %f %f", &th[k], &fdx[k], &fdy[k]) != 3) return 1;
  fclose(f);
  float D = F, al = atanf((yc - ppy) / F), phi = beta - al, hc = D * tanf(beta);
  ppx = xc;
  float sp = sinf(phi), cp = cosf(phi);
  nx = (int)((gx1 - gx0) / vs); ny = (int)((gy1 - gy0) / vs); nz = (int)((gz1 - gz0) / vs);
  size_t NV = (size_t)nx * ny * nz;
  fld = malloc(NV * 4);
  FILE *ff = fopen(argv[1], "rb"); if (fread(fld, 4, NV, ff) != NV) return 2; fclose(ff);
  unsigned char *sil = malloc((size_t)n * H * W);
  FILE *fs = fopen(argv[3], "rb"); if (fread(sil, 1, (size_t)n * H * W, fs) != (size_t)n * H * W) return 3; fclose(fs);
  char path[512];
  for (int k = 0; k < n; k++) {
    float a = sgn * th[k] * (float)M_PI / 180.f, c = cosf(a), s = sinf(a);
    float CX = 0 * c - D * s, CY = hc, CZ = 0 * s + D * c;   // Kamera im Körpersystem
    sprintf(path, "%s/r_%d.bin", argv[4], k);
    FILE *fo = fopen(path, "wb");
    long hits = 0, cnt = 0;
    for (int v = 0; v < H; v++) for (int u = 0; u < W; u++) {
      if (!sil[(size_t)k * H * W + v * W + u]) continue;
      cnt++;
      float xcm = (u + .5f - ppx - fdx[k]) / F, ycm = -(v + .5f - ppy - fdy[k]) / F;
      float vx = xcm, vy = cp * ycm - sp, vz = -sp * ycm - cp;
      float dX = vx * c - vz * s, dY = vy, dZ = vx * s + vz * c;
      float l = sqrtf(dX * dX + dY * dY + dZ * dZ); dX /= l; dY /= l; dZ /= l;
      // Eintritt: Abstand Kamera-Achse minus Gitterradius
      float t0 = D - 260.f, t1 = D + 260.f, st = vs * 0.4f;
      float prev = 0, tp = t0; int found = 0; float tt = t0;
      for (float t = t0; t < t1; t += st) {
        float val = samp(CX + t * dX, CY + t * dY, CZ + t * dZ);
        if (val > 0.5f) { tt = t; found = 1; break; }
        prev = val; tp = t;
      }
      float out[7]; int idx = v * W + u;
      if (found) {
        float lo = tp, hi = tt;
        for (int it = 0; it < 8; it++) { float m = .5f * (lo + hi); if (samp(CX + m * dX, CY + m * dY, CZ + m * dZ) > 0.5f) hi = m; else lo = m; }
        float X = CX + hi * dX, Y = CY + hi * dY, Z = CZ + hi * dZ, e = vs;
        float gxv = samp(X + e, Y, Z) - samp(X - e, Y, Z), gyv = samp(X, Y + e, Z) - samp(X, Y - e, Z), gzv = samp(X, Y, Z + e) - samp(X, Y, Z - e);
        float gl = sqrtf(gxv * gxv + gyv * gyv + gzv * gzv) + 1e-9f;
        out[1] = X; out[2] = Y; out[3] = Z; out[4] = -gxv / gl; out[5] = -gyv / gl; out[6] = -gzv / gl; hits++;
      } else { for (int i = 1; i < 7; i++) out[i] = NAN; }
      memcpy(out, &idx, 4);
      fwrite(out, 4, 7, fo);
    }
    fclose(fo);
    if (k % 12 == 0) fprintf(stderr, "Bild %d: %ld/%ld Treffer\n", k, hits, cnt);
  }
  return 0;
}
