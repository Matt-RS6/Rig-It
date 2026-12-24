// Rivers and rockfall on a height map:  erode N cell steps in.f32 k.f32 move.f32 out.f32 area.f32 start creep
// Each step: water finds its way from every cell to the sea (depressions fill up and spill over), streams cut down by how much water they carry
// (stream power, solved from the mouth up, so any step is stable), slopes too steep for the rock come down. move: 0 this ground stays as it is, 1 it is free.
// gcc -O3 -march=native -ffast-math erode.c -o erode -lm
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float h; int i; } It;
static It* q; static int nq;
static void push(float h, int i) { int k = nq++; while (k > 0) { int p = (k - 1) >> 2; if (q[p].h <= h) break; q[k] = q[p]; k = p; } q[k].h = h; q[k].i = i; }
static It pop(void)
{
    It top = q[0], last = q[--nq]; int k = 0;
    for (;;) { int c = 4 * k + 1; if (c >= nq) break; int m = c, e = c + 4 < nq ? c + 4 : nq; for (int j = c + 1; j < e; j++) if (q[j].h < q[m].h) m = j; if (q[m].h >= last.h) break; q[k] = q[m]; k = m; }
    q[k] = last; return top;
}
static float* load(const char* f, int n) { float* a = malloc(4L * n); FILE* p = fopen(f, "rb"); if (!p || fread(a, 4, n, p) != (size_t)n) { fprintf(stderr, "cannot read %s\n", f); exit(1); } fclose(p); return a; }
int main(int c, char** v)
{
    int N = atoi(v[1]), n = N * N, steps = atoi(v[3]); float dx = atof(v[2]); float *h = load(v[4], n), *K = load(v[5], n), *M = load(v[6], n), *A = malloc(4L * n), *g = malloc(4L * n); int *rec = malloc(4L * n), *ord = malloc(4L * n); char* done = malloc(n); q = malloc(sizeof(It) * (long)n);
    const int di[8] = { -1, 1, -N, N, -N - 1, -N + 1, N - 1, N + 1 }; const float dl[8] = { 1, 1, 1, 1, 1.41421f, 1.41421f, 1.41421f, 1.41421f };
    // how steep the rock can stand: beds, and blocks inside them
    float* hard = malloc(4L * n); for (int i = 0; i < n; i++) { unsigned a = (unsigned)i * 2654435761u; a ^= a >> 15; a *= 2246822519u; a ^= a >> 13; hard[i] = 0.62f + 0.62f * (float)(a & 65535) / 65535.f; }
    unsigned r32 = 2463534242u; const float creep = atof(v[10]), start = sqrtf(atof(v[9])); // it takes that many square metres of rain to make a stream
    for (int s = 0; s < steps; s++)
    {
        memset(done, 0, n); nq = 0; int no = 0;
        for (int i = 0; i < n; i++) { int x = i % N, z = i / N; if (h[i] <= 0.f || x == 0 || z == 0 || x == N - 1 || z == N - 1) { done[i] = 1; rec[i] = i; int edge = x == 0 || z == 0 || x == N - 1 || z == N - 1; if (!edge) for (int k = 0; k < 8; k++) if (h[i + di[k]] > 0.f) { edge = 1; break; } if (edge) push(h[i], i); } }
        while (nq)
        {
            It t = pop(); int i = t.i, x = i % N, z = i / N; ord[no++] = i; if (x == 0 || z == 0 || x == N - 1 || z == N - 1) { /* rim */ }
            for (int k = 0; k < 8; k++)
            {
                int j = i + di[k]; if (j < 0 || j >= n || abs(j % N - x) > 1 || done[j]) continue; done[j] = 1; rec[j] = i; g[j] = dl[k] * dx; if (h[j] <= t.h) h[j] = t.h + 1e-3f; push(h[j], j);
            }
        }
        // mostly the steepest way down, with some luck in it: water that only knew eight directions would draw a grid
        for (int o = 0; o < no; o++)
        {
            int i = ord[o]; if (rec[i] == i) continue; int x = i % N, z = i / N; if (x == 0 || z == 0 || x == N - 1 || z == N - 1) continue; float best = 0.f, bd = 0.f; int br = -1;
            for (int k = 0; k < 8; k++) { int j = i + di[k]; float d = (h[i] - h[j]) / (dl[k] * dx); if (d <= 0.f) continue; r32 ^= r32 << 13; r32 ^= r32 >> 17; r32 ^= r32 << 5; float w = d * (0.35f + 0.65f * (float)(r32 >> 8) / 16777216.f); if (w > best) { best = w; br = j; bd = dl[k] * dx; } }
            if (br >= 0) { rec[i] = br; g[i] = bd; }
        }
        for (int i = 0; i < n; i++) A[i] = dx * dx;
        for (int o = no - 1; o >= 0; o--) { int i = ord[o]; if (rec[i] != i) A[rec[i]] += A[i]; }
        for (int o = 0; o < no; o++)
        {
            int i = ord[o], r = rec[i]; if (r == i || M[i] <= 0.f) continue; float F = K[i] * fmaxf(0.f, sqrtf(A[i]) - start) / g[i], t = (h[i] + F * h[r]) / (1.f + F), lim = h[r] + g[i] * hard[i]; // hard beds stand steeper than soft ones
            if (t > lim) t += (lim - t) * 0.35f; h[i] += (t - h[i]) * M[i];
        }
        // a little creep: sharp edges round off
        for (int i = N + 1; i < n - N - 1; i++) if (h[i] > 0.f && M[i] > 0.f) { float m = 0.25f * (h[i - 1] + h[i + 1] + h[i - N] + h[i + N]); g[i] = (m - h[i]) * creep * M[i]; } else g[i] = 0.f;
        for (int i = N + 1; i < n - N - 1; i++) h[i] += g[i];
        // and what still stands too steep, whichever way it leans, slides
        for (int i = N + 1; i < n - N - 1; i++) { g[i] = 0.f; if (h[i] <= 0.f || M[i] <= 0.f) continue; float gx = (h[i + 1] - h[i - 1]) / (2 * dx), gz = (h[i + N] - h[i - N]) / (2 * dx), sl = sqrtf(gx * gx + gz * gz), over = sl - hard[i]; if (over > 0.f) { float m = 0.125f * (h[i - 1] + h[i + 1] + h[i - N] + h[i + N]) + 0.125f * (h[i - N - 1] + h[i - N + 1] + h[i + N - 1] + h[i + N + 1]); g[i] = (m - h[i]) * fminf(0.8f, over * 2.f) * M[i]; } }
        for (int i = N + 1; i < n - N - 1; i++) h[i] += g[i];
        if (s % 10 == 9) { fprintf(stderr, "step %d\n", s + 1); }
    }
    FILE* p = fopen(v[7], "wb"); fwrite(h, 4, n, p); fclose(p); p = fopen(v[8], "wb"); fwrite(A, 4, n, p); fclose(p); return 0;
}
