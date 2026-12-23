// carve: shape the heightmap around roads like real roadwork.
//   carve <N> <W> <height.f32> <segs.f32> <nseg> <mask_out.u8>
// segment = x0 z0 y0 x1 z1 y1 halfwidth blend bridge(0/1) bank0 bank1
//
// Around each road:
//   - a level shoulder bench one terrain cell wider than the road, so the ground meets the
//     road edge exactly (the terrain grid is 8 m; anything narrower leaves the kerb in the air)
//   - fill slopes at 1:1.5 where the road is above the land (embankment)
//   - cut faces at 1:1 where the road is below the land (rock cut)
// Cuts win over fills, so no road is ever buried by another road's embankment.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define FILL_RUN 1.5f    // metres sideways per metre down on an embankment
#define CUT_RUN  1.0f    // metres sideways per metre up on a cut face
#define REACH    160.f   // furthest a slope is shaped from the bench edge
typedef struct { float x0,z0,y0,x1,z1,y1,hw,bl; int br; float k0,k1; } Seg;   // k: rise per metre to the right
static int N; static float px;
static void bbox(Seg* s, float r, int* i0, int* i1, int* j0, int* j1){
    *i0=(int)floorf((fminf(s->x0,s->x1)-r)/px); *i1=(int)ceilf((fmaxf(s->x0,s->x1)+r)/px);
    *j0=(int)floorf((fminf(s->z0,s->z1)-r)/px); *j1=(int)ceilf((fmaxf(s->z0,s->z1)+r)/px);
    if(*i0<0)*i0=0; if(*j0<0)*j0=0; if(*i1>N-1)*i1=N-1; if(*j1>N-1)*j1=N-1;
}
static float proj(Seg* s, float x, float z, float* y){
    float dx=s->x1-s->x0, dz=s->z1-s->z0, L2=dx*dx+dz*dz+1e-6f;
    float t=((x-s->x0)*dx+(z-s->z0)*dz)/L2; t=t<0?0:t>1?1:t;
    float ex=x-(s->x0+t*dx), ez=z-(s->z0+t*dz); *y=s->y0+t*(s->y1-s->y0);
    float k=s->k0+t*(s->k1-s->k0); if(k!=0){ float l=sqrtf(L2), q=((z-s->z0-t*dz)*dx-(x-s->x0-t*dx)*dz)/l, m=s->hw+4; *y+=k*(q<-m?-m:q>m?m:q); }
    return sqrtf(ex*ex+ez*ez);
}
int main(int c, char** v){
    N = atoi(v[1]); float W = atof(v[2]); long NN = (long)N*N; px = W/(N-1);
    float* h = malloc(NN*4); FILE* f = fopen(v[3],"rb"); fread(h,4,NN,f); fclose(f);
    int ns = atoi(v[5]); float* raw = malloc((long)ns*11*4); f = fopen(v[4],"rb"); fread(raw,4,(long)ns*11,f); fclose(f);
    Seg* S = malloc(sizeof(Seg)*ns);
    int nk=0;
    for(int k=0;k<ns;k++){ float* q=raw+(long)k*11; if((int)q[8]==2) continue;   // inside a tunnel: the mountain stays
        S[nk++]=(Seg){q[0],q[1],q[2],q[3],q[4],q[5],q[6],q[7],(int)q[8],q[9],q[10]}; }
    ns=nk;
    float* orig = malloc(NN*4); for(long i=0;i<NN;i++) orig[i]=h[i];
    float bench = px*1.25f;                         // extra level ground beyond the road edge
    unsigned char* mask = calloc(NN,1);

    // 1) embankments (lower bounds): the ground rises to meet roads that run above it
    for(int k=0;k<ns;k++){ Seg* s=S+k; int i0,i1,j0,j1; float hwF=s->hw+bench; bbox(s,hwF+REACH,&i0,&i1,&j0,&j1);
        for(int j=j0;j<=j1;j++) for(int i=i0;i<=i1;i++){
            long id=(long)j*N+i; float y, d=proj(s,i*px,j*px,&y); if(d>hwF+REACH) continue;
            if(s->br && (orig[id] < 0.5f || y-orig[id] > 4.f)) continue;   // bridges: water and open air stay
            float lo = y - 0.03f - fmaxf(d-hwF,0)/FILL_RUN;
            if(h[id] < lo) h[id] = lo;
        }
    }
    // 2) cuts (upper bounds): the ground drops to roads that run below it
    for(int k=0;k<ns;k++){ Seg* s=S+k; int i0,i1,j0,j1; float hwF=s->hw+bench; bbox(s,hwF+REACH,&i0,&i1,&j0,&j1);
        for(int j=j0;j<=j1;j++) for(int i=i0;i<=i1;i++){
            long id=(long)j*N+i; float y, d=proj(s,i*px,j*px,&y); if(d>hwF+REACH) continue;
            float hi = y - 0.03f + fmaxf(d-hwF,0)*CUT_RUN;
            if(h[id] > hi) h[id] = hi;
        }
    }
    // 3) level benches: within the bench every cell sits exactly under its nearest road
    float* best = malloc(NN*4); for(long i=0;i<NN;i++) best[i]=1e9f;
    for(int k=0;k<ns;k++){ Seg* s=S+k; int i0,i1,j0,j1; float hwF=s->hw+bench; bbox(s,hwF,&i0,&i1,&j0,&j1);
        for(int j=j0;j<=j1;j++) for(int i=i0;i<=i1;i++){
            long id=(long)j*N+i; float y, d=proj(s,i*px,j*px,&y); if(d>hwF) continue;
            if(s->br && (orig[id] < 0.5f || y-orig[id] > 4.f)) continue;
            if(d <= s->hw+2.f) mask[id]=1;
            if(d < best[id]){ best[id]=d; h[id] = y-0.03f; }
        }
    }
    // 4) nothing may stick up through any road surface (crossings at different heights)
    //    (only under the road itself, so close-set alleys don't dig into each other's shoulders;
    //     bridges keep a metre of clearance under the deck)
    for(int k=0;k<ns;k++){ Seg* s=S+k; int i0,i1,j0,j1; float r = s->hw+px; bbox(s,r,&i0,&i1,&j0,&j1);
        for(int j=j0;j<=j1;j++) for(int i=i0;i<=i1;i++){
            long id=(long)j*N+i; float y, d=proj(s,i*px,j*px,&y); if(d>r) continue;
            // past the piece's own ends the road goes on uphill or down: allow for its slope there
            float up=0; { float dx=s->x1-s->x0, dz=s->z1-s->z0, L=sqrtf(dx*dx+dz*dz)+1e-3f, t=((i*px-s->x0)*dx+(j*px-s->z0)*dz)/L, o=t<0?-t:t>L?t-L:0; up=fabsf(s->y1-s->y0)/L*o; }
            float top = (s->br ? y-1.0f : y-0.03f)+up;
            if(h[id] > top) h[id]=top;
        }
    }
    f=fopen(v[3],"wb"); fwrite(h,4,NN,f); fclose(f); f=fopen(v[6],"wb"); fwrite(mask,1,NN,f); fclose(f);
    return 0;
}
