// Oberfläche aus den Tiefenkarten aller Winkel verschmelzen (abgeschnittenes Abstandsfeld) + Freiraum aus den Umrissen.
// Aufruf: tsdf depth.bin sil.bin params.txt out_field.bin   (params wie carve/raycast)
// Ausgabe: Feld im Format für raycast (0 = außen, 1 = innen, Oberfläche bei 0,5)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define H 720
#define W 432
int main(int argc, char **argv) {
  FILE *f = fopen(argv[3], "r");
  float F, beta, xc, yc, ppx, ppy, sgn, gx0, gx1, gy0, gy1, gz0, gz1, vs; int tol, n;
  float th[256], fdx[256], fdy[256];
  if (fscanf(f, "%f %f %f %f %f %f %f", &F, &beta, &xc, &yc, &ppx, &ppy, &sgn) != 7) return 1;
  if (fscanf(f, "%f %f %f %f %f %f %f", &gx0, &gx1, &gy0, &gy1, &gz0, &gz1, &vs) != 7) return 1;
  if (fscanf(f, "%d %d", &tol, &n) != 2) return 1;
  for (int k = 0; k < n; k++) if (fscanf(f, "%f %f %f", &th[k], &fdx[k], &fdy[k]) != 3) return 1;
  fclose(f);
  float D = F, al = atanf((yc - ppy) / F), phi = beta - al, hc = D * tanf(beta);
  ppx = xc; float sp = sinf(phi), cp = cosf(phi);
  float *dm = malloc((size_t)n * H * W * 4); unsigned char *sil = malloc((size_t)n * H * W);
  FILE *fd = fopen(argv[1], "rb"); if (fread(dm, 4, (size_t)n * H * W, fd) != (size_t)n * H * W) return 2; fclose(fd);
  FILE *fs = fopen(argv[2], "rb"); if (fread(sil, 1, (size_t)n * H * W, fs) != (size_t)n * H * W) return 3; fclose(fs);
  int nx = (int)((gx1 - gx0) / vs), ny = (int)((gy1 - gy0) / vs), nz = (int)((gz1 - gz0) / vs);
  size_t NV = (size_t)nx * ny * nz;
  float *out = malloc(NV * 4);
  const float TR = 7.0f;
  float cth[256], sth[256], CX[256], CZ[256];
  for (int k = 0; k < n; k++) { float a = sgn * th[k] * (float)M_PI / 180.f; cth[k] = cosf(a); sth[k] = sinf(a); CX[k] = -D * sth[k]; CZ[k] = D * cth[k]; }
  long surfv = 0;
  for (int iy = 0; iy < ny; iy++) for (int iz = 0; iz < nz; iz++) for (int ix = 0; ix < nx; ix++) {
    float X = gx0 + (ix + .5f) * vs, Y = gy0 + (iy + .5f) * vs, Z = gz0 + (iz + .5f) * vs;
    float sum = 0, wsum = 0; int outside = 0, seen = 0;
    for (int k = 0; k < n; k++) {
      float c = cth[k], s = sth[k];
      float Xr = X * c + Z * s, Zr = -X * s + Z * c;
      float vx = Xr, vy = Y - hc, vz = Zr - D;
      float depth = -vy * sp - vz * cp;
      float u = ppx + F * vx / depth + fdx[k], v = ppy - F * (vy * cp - vz * sp) / depth + fdy[k];
      int iu = (int)floorf(u), iv = (int)floorf(v);
      if (iu < 0 || iu >= W || iv < 0 || iv >= H) { outside++; continue; }
      size_t pi = (size_t)k * H * W + iv * W + iu;
      if (!sil[pi]) { outside++; continue; }
      float dd = dm[pi];
      if (dd <= 0) continue;
      float dx = X - CX[k], dy = Y - hc, dz = Z - CZ[k];
      float t = sqrtf(dx * dx + dy * dy + dz * dz);
      float sdv = dd - t;                    // > 0: vor der Oberfläche (außen)
      if (sdv < -TR) continue;               // weit hinter der Oberfläche: keine Aussage
      float fv = sdv / TR; if (fv > 1) fv = 1;
      sum += fv; wsum += 1; seen++;
    }
    float val;
    if (outside > tol) val = 0.f;                                  // Umriss: sicher außen
    else if (wsum >= 2) { float t = sum / wsum; val = 0.5f - 0.5f * t; }   // t=1 außen -> 0, t=-1 innen -> 1
    else val = 0.75f;                                              // nur vom Umriss eingeschlossen: innen
    out[((size_t)iy * nz + iz) * nx + ix] = val;
    if (val > 0.3f && val < 0.7f) surfv++;
  }
  FILE *fo = fopen(argv[4], "wb"); fwrite(out, 4, NV, fo); fclose(fo);
  fprintf(stderr, "Oberflächenvoxel %ld\n", surfv);
  return 0;
}
