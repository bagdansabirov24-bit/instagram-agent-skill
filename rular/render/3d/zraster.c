/* Z-buffer triangle rasteriser for core3d.py (compiled on first use with gcc, loaded through ctypes).
   pts: n*3*2 screen coords, iz: n*3 inverse depth (already layer-biased), col: n*3 bytes, ids: n ints. */
#include <math.h>
void raster(int n, const double *pts, const double *iz, const unsigned char *col, const int *ids,
            int W, int H, unsigned char *img, int *idb, float *zb) {
  for (int k = 0; k < n; k++) {
    const double *p = pts + 6 * k, *q = iz + 3 * k;
    double x0 = p[0], y0 = p[1], x1 = p[2], y1 = p[3], x2 = p[4], y2 = p[5];
    double A = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
    if (fabs(A) < 1e-9) continue;
    double mnx = fmin(x0, fmin(x1, x2)), mxx = fmax(x0, fmax(x1, x2));
    double mny = fmin(y0, fmin(y1, y2)), mxy = fmax(y0, fmax(y1, y2));
    if (mxx < 0 || mxy < 0 || mnx > W || mny > H) continue;
    int ax = mnx < 0 ? 0 : (int)mnx, bx = mxx > W - 1 ? W - 1 : (int)mxx + 1;
    int ay = mny < 0 ? 0 : (int)mny, by = mxy > H - 1 ? H - 1 : (int)mxy + 1;
    if (bx > W - 1) bx = W - 1;
    if (by > H - 1) by = H - 1;
    for (int y = ay; y <= by; y++) {
      double py = y + 0.5;
      for (int x = ax; x <= bx; x++) {
        double px = x + 0.5;
        double w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / A;
        double w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / A;
        double w0 = 1 - w1 - w2;
        if (w0 < -1e-9 || w1 < -1e-9 || w2 < -1e-9) continue;
        float z = (float)(w0 * q[0] + w1 * q[1] + w2 * q[2]);
        int i = y * W + x;
        if (z < zb[i]) continue;
        zb[i] = z; idb[i] = ids[k];
        img[3 * i] = col[3 * k]; img[3 * i + 1] = col[3 * k + 1]; img[3 * i + 2] = col[3 * k + 2];
      }
    }
  }
}
