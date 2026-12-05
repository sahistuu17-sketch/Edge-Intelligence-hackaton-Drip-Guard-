// Caracteristicile pentru AI, IDENTICE cu features() din ml/laptop_ai.py (protocol v3).
// Dacă schimbați ceva aici, schimbați și în Python (și invers), altfel modelul primește alte numere.
#pragma once
#include <math.h>

#define ML_WIN 200            // 20 s la 10 rânduri pe secundă
#define ML_COLS 10            // dozaMl, restMl, mlh, tinta, pozitie, alarma, aer, datMl, planMl, secFaraPicatura
#define DROPS_PER_ML_F 20.0

struct MlRow { float v[ML_COLS]; };

// Canalele: 0 = debit / țintă (1.0 = exact), 1 = poziția clemei (%), 2 = secunde de la ultima picătură.
// Debitul e împărțit la țintă, ca același model să meargă la 60 sau la 200 ml/h.
static inline double mlChan(const MlRow& r, int ch) {
  if (ch == 0) { double t = r.v[3] < 1 ? 1 : r.v[3]; return r.v[2] / t; }
  if (ch == 1) return r.v[4];
  return r.v[9];
}

// win = buffer circular de ML_WIN rânduri, start = indexul celui mai vechi rând. Scrie 16 numere în f.
static inline void mlFeatures(const MlRow* win, int start, float* f) {
  int k = 0;
  for (int ch = 0; ch < 3; ch++) {
    double s = 0, s2 = 0, mn = 1e30, mx = -1e30, first = 0, last = 0;
    for (int i = 0; i < ML_WIN; i++) {
      double x = mlChan(win[(start + i) % ML_WIN], ch);
      s += x; if (x < mn) mn = x; if (x > mx) mx = x;
      if (i < 20) first += x;
      if (i >= ML_WIN - 20) last += x;
    }
    double mean = s / ML_WIN;
    for (int i = 0; i < ML_WIN; i++) { double d = mlChan(win[(start + i) % ML_WIN], ch) - mean; s2 += d * d; }
    f[k++] = (float)mean;
    f[k++] = (float)sqrt(s2 / ML_WIN);          // abaterea standard ca în numpy (ddof = 0)
    f[k++] = (float)mn;
    f[k++] = (float)mx;
    f[k++] = (float)(last / 20 - first / 20);   // tendința: ultimele 2 s minus primele 2 s
  }
  const MlRow& newest = win[(start + ML_WIN - 1) % ML_WIN];
  f[k++] = newest.v[8] - newest.v[7];           // ml rămași în urmă față de plan
}
