// Visual Hull aus Umrissen einer Drehung (Lochkamera, Drehachse senkrecht).
// Aufruf: carve sil.bin params.txt out_grid.bin out_iou.txt
// params.txt: F beta xc yc ppx ppy sign  | gx0 gx1 gy0 gy1 gz0 gz1 vs | tol | n Winkel (Grad)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#define H 720
#define W 432
static float F, beta, xc, yc, ppx, ppy, sgn, phi, D, hc;
static float cth[256], sth[256], fdx[256], fdy[256];
static inline void proj(float X, float Y, float Z, int k, float *u, float *v) {
  float c = cth[k], s = sth[k];
  float Xr = X * c + Z * s, Zr = -X * s + Z * c;
  float vx = Xr, vy = Y - hc, vz = Zr - D;
  float sp = sinf(phi), cp = cosf(phi);
  float depth = -vy * sp - vz * cp;
  float xcm = vx, ycm = vy * cp - vz * sp;
  *u = ppx + F * xcm / depth + fdx[k];
  *v = ppy - F * ycm / depth + fdy[k];
}
int main(int argc, char **argv) {
  FILE *f = fopen(argv[2], "r");
  float gx0, gx1, gy0, gy1, gz0, gz1, vs; int tol, n;
  fscanf(f, "%f %f %f %f %f %f %f", &F, &beta, &xc, &yc, &ppx, &ppy, &sgn);
  fscanf(f, "%f %f %f %f %f %f %f", &gx0, &gx1, &gy0, &gy1, &gz0, &gz1, &vs);
  fscanf(f, "%d %d", &tol, &n);
  for (int k = 0; k < n; k++) { float a; fscanf(f, "%f %f %f", &a, &fdx[k], &fdy[k]); a *= sgn * (float)M_PI / 180.f; cth[k] = cosf(a); sth[k] = sinf(a); }
  fclose(f);
  // Kamera: Abstand D = F (Maßstab ~1 an der Achse), Höhe aus dem Blickwinkel zur Bodenmitte
  D = F; float al = atanf((yc - ppy) / F); phi = beta - al; hc = D * tanf(beta);
  // waagerechter Versatz der Achse gegenüber dem Bildmittelpunkt: als X-Verschiebung der Kamera vernachlässigbar,
  // stattdessen ppx so wählen, dass die Achse auf xc liegt
  ppx = xc;
  unsigned char *sil = malloc((size_t)n * H * W);
  FILE *fs = fopen(argv[1], "rb"); fread(sil, 1, (size_t)n * H * W, fs); fclose(fs);
  int nx = (int)((gx1 - gx0) / vs), ny = (int)((gy1 - gy0) / vs), nz = (int)((gz1 - gz0) / vs);
  size_t NV = (size_t)nx * ny * nz;
  unsigned char *g = calloc(NV, 1);
  long occ = 0;
  for (int iy = 0; iy < ny; iy++) for (int iz = 0; iz < nz; iz++) for (int ix = 0; ix < nx; ix++) {
    float X = gx0 + (ix + .5f) * vs, Y = gy0 + (iy + .5f) * vs, Z = gz0 + (iz + .5f) * vs;
    int out = 0;
    for (int k = 0; k < n && out <= tol; k++) {
      float u, v; proj(X, Y, Z, k, &u, &v);
      int iu = (int)floorf(u), iv = (int)floorf(v);
      if (iu < 0 || iu >= W || iv < 0 || iv >= H || !sil[(size_t)k * H * W + iv * W + iu]) out++;
    }
    if (out <= tol) { g[((size_t)iy * nz + iz) * nx + ix] = 1; occ++; }
  }
  FILE *fo = fopen(argv[3], "wb"); fwrite(g, 1, NV, fo); fclose(fo);
  // Rückprojektion der Oberflächenvoxel je Bild und Vergleich mit dem Umriss
  FILE *fi = fopen(argv[4], "w");
  unsigned char *r = malloc(H * W);
  int rad = (int)ceilf(vs * 0.6f);
  double tot = 0;
  for (int k = 0; k < n; k++) {
    memset(r, 0, H * W);
    for (int iy = 0; iy < ny; iy++) for (int iz = 0; iz < nz; iz++) for (int ix = 0; ix < nx; ix++) {
      size_t id = ((size_t)iy * nz + iz) * nx + ix;
      if (!g[id]) continue;
      int surf = ix == 0 || iz == 0 || iy == 0 || ix == nx - 1 || iz == nz - 1 || iy == ny - 1 ||
                 !g[id - 1] || !g[id + 1] || !g[id - nx] || !g[id + nx] || !g[id - (size_t)nx * nz] || !g[id + (size_t)nx * nz];
      if (!surf) continue;
      float u, v; proj(gx0 + (ix + .5f) * vs, gy0 + (iy + .5f) * vs, gz0 + (iz + .5f) * vs, k, &u, &v);
      int iu = (int)floorf(u), iv = (int)floorf(v);
      for (int dy = -rad; dy <= rad; dy++) for (int dx = -rad; dx <= rad; dx++) {
        int a = iu + dx, b = iv + dy; if (a >= 0 && a < W && b >= 0 && b < H) r[b * W + a] = 1;
      }
    }
    long in = 0, un = 0, s1 = 0, r1 = 0;
    for (int i = 0; i < H * W; i++) { int a = sil[(size_t)k * H * W + i], b = r[i]; in += a && b; un += a || b; s1 += a; r1 += b; }
    double iou = un ? (double)in / un : 0; tot += iou;
    fprintf(fi, "%d %.4f %ld %ld\n", k, iou, s1 - in, r1 - in);
  }
  fclose(fi);
  fprintf(stderr, "voxel %d %d %d belegt %ld  mittlere IoU %.4f  phi %.2f hc %.0f\n", nx, ny, nz, occ, tot / n, phi * 180 / M_PI, hc);
  return 0;
}
