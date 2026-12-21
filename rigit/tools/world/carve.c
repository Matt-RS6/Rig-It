// carve: flatten the heightmap under road segments.  carve <N> <W> <height.f32> <segs.f32> <nseg> <mask_out.u8>
// segment = x0 z0 y0 x1 z1 y1 halfwidth blend bridge(0/1)
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static float smooth(float t){ t = t<0?0:t>1?1:t; return t*t*(3-2*t); }
int main(int c, char** v){
    int N = atoi(v[1]); float W = atof(v[2]); long NN = (long)N*N; float px = W/(N-1);
    float* h = malloc(NN*4); FILE* f = fopen(v[3],"rb"); fread(h,4,NN,f); fclose(f);
    int ns = atoi(v[5]); float* s = malloc((long)ns*9*4); f = fopen(v[4],"rb"); fread(s,4,(long)ns*9,f); fclose(f);
    float* orig = malloc(NN*4); for(long i=0;i<NN;i++) orig[i]=h[i];
    float* best = malloc(NN*4); for(long i=0;i<NN;i++) best[i]=1e9f;   // closest road weight wins
    unsigned char* mask = calloc(NN,1);
    for(int k=0;k<ns;k++){
        float* q = s + (long)k*9; float x0=q[0],z0=q[1],y0=q[2],x1=q[3],z1=q[4],y1=q[5],hw=q[6],bl=q[7]; int br=(int)q[8];
        float r = hw+bl; int i0=(int)floorf((fminf(x0,x1)-r)/px), i1=(int)ceilf((fmaxf(x0,x1)+r)/px);
        int j0=(int)floorf((fminf(z0,z1)-r)/px), j1=(int)ceilf((fmaxf(z0,z1)+r)/px);
        if(i0<0)i0=0; if(j0<0)j0=0; if(i1>N-1)i1=N-1; if(j1>N-1)j1=N-1;
        float dx=x1-x0, dz=z1-z0, L2=dx*dx+dz*dz+1e-6f;
        for(int j=j0;j<=j1;j++) for(int i=i0;i<=i1;i++){
            float x=i*px, z=j*px; float t=((x-x0)*dx+(z-z0)*dz)/L2; t=t<0?0:t>1?1:t;
            float ex=x-(x0+t*dx), ez=z-(z0+t*dz); float d=sqrtf(ex*ex+ez*ez); if(d>r) continue;
            long id=(long)j*N+i; float y=y0+t*(y1-y0)-0.12f;
            if(br && orig[id] < 0.5f) continue;                 // leave the water under bridges alone
            if(br && y-orig[id] > 4.f && d < hw) { if(d<best[id]) best[id]=d; continue; }   // bridges (water, overpasses): no embankment
            float w = d<=hw ? 1.f : 1.f-smooth((d-hw)/bl);
            if(d<=hw) mask[id] = 1;
            if(d < best[id]){ best[id]=d; h[id] = orig[id]*(1-w) + y*w; if(d<=hw) h[id]=y; }
        }
    }
    // pass 2: nothing may stick up through any road surface (crossings at different heights)
    for(int k=0;k<ns;k++){
        float* q = s + (long)k*9; float x0=q[0],z0=q[1],y0=q[2],x1=q[3],z1=q[4],y1=q[5],hw=q[6];
        int i0=(int)floorf((fminf(x0,x1)-hw)/px), i1=(int)ceilf((fmaxf(x0,x1)+hw)/px);
        int j0=(int)floorf((fminf(z0,z1)-hw)/px), j1=(int)ceilf((fmaxf(z0,z1)+hw)/px);
        if(i0<0)i0=0; if(j0<0)j0=0; if(i1>N-1)i1=N-1; if(j1>N-1)j1=N-1;
        float dx=x1-x0, dz=z1-z0, L2=dx*dx+dz*dz+1e-6f;
        for(int j=j0;j<=j1;j++) for(int i=i0;i<=i1;i++){
            float x=i*px, z=j*px; float t=((x-x0)*dx+(z-z0)*dz)/L2; t=t<0?0:t>1?1:t;
            float ex=x-(x0+t*dx), ez=z-(z0+t*dz); if(ex*ex+ez*ez > (hw+px)*(hw+px)) continue;
            long id=(long)j*N+i; float y=y0+t*(y1-y0)-0.15f; if(h[id] > y) h[id]=y;
        }
    }
    f=fopen(v[3],"wb"); fwrite(h,4,NN,f); fclose(f); f=fopen(v[6],"wb"); fwrite(mask,1,NN,f); fclose(f);
    return 0;
}
