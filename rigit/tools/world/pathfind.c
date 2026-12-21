// pathfind: route a road across the terrain like an engineer would.
//   pathfind <M> <C> <height.f32 MxM> <extra.f32 MxM> <params.txt> <waypoints.txt> <out.txt>
// A* over (cell, heading) with 32 headings. A step may turn at most `turn` headings, so curves have
// a minimum radius. Climbing faster than the grade limit is not allowed; climbing near it costs more,
// so roads wind along hillsides and switch back up slopes. Optional straight tunnel edges go through
// ridges, and viaduct edges cross deep valleys, each at a high cost per metre so only a few appear.
// extra.f32 adds a cost per metre (gentle noise for imperfect lines, town and cliff avoidance).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define ND 32
// 32 headings ~11 degrees apart, so a road can hold a line close to the contour on steep mountainsides
static const int DX[ND]={4,4,2,3,1,2,1,1,0,-1,-1,-2,-1,-3,-2,-4,-4,-4,-2,-3,-1,-2,-1,-1,0,1,1,2,1,3,2,4};
static const int DZ[ND]={0,1,1,2,1,3,2,4,4,4,2,3,1,2,1,1,0,-1,-1,-2,-1,-3,-2,-4,-4,-4,-2,-3,-1,-2,-1,-1};
static int M; static float C, *Hh, *X;
typedef struct { float f; int s; } HE;
static HE* hp; static long hn, hcap;
static void push(float f, int s){ if(hn>=hcap){ hcap=hcap*2+1024; hp=realloc(hp,hcap*sizeof(HE)); }
    long i=hn++; while(i>0){ long p=(i-1)/2; if(hp[p].f<=f) break; hp[i]=hp[p]; i=p; } hp[i].f=f; hp[i].s=s; }
static HE pop(void){ HE r=hp[0], x=hp[--hn]; long i=0; for(;;){ long a=2*i+1, b=a+1, m=i; float fm=x.f;
        if(a<hn && hp[a].f<fm){ m=a; fm=hp[a].f; } if(b<hn && hp[b].f<fm){ m=b; } if(m==i) break; hp[i]=hp[m]; i=m; }
    hp[i]=x; return r; }
static inline float H(int i,int j){ return Hh[(long)j*M+i]; }
static inline int inb(int i,int j){ return i>=1&&j>=1&&i<M-1&&j<M-1; }
// params
static float SMAX=0.06f, SLOPE_W=2.5f, TURN_W=0.25f, SIDE_W=1.5f, BRIDGE_F=3.0f, TUN_F=7.0f, TUN_FIX=900.f, VIA_F=2.2f, COVER=14.f;
static float VMAX=700.f;
static int TURN=2, TUNNELS=0, VIADUCTS=1, KMAX=40;
int main(int argc, char** argv){
    M=atoi(argv[1]); C=atof(argv[2]); long MM=(long)M*M;
    Hh=malloc(MM*4); X=malloc(MM*4); FILE* f=fopen(argv[3],"rb"); if(fread(Hh,4,MM,f)!=MM) return 1; fclose(f);
    f=fopen(argv[4],"rb"); if(fread(X,4,MM,f)!=MM) return 1; fclose(f);
    f=fopen(argv[5],"r"); char key[64]; float val;
    while(fscanf(f,"%63s %f",key,&val)==2){
        if(!strcmp(key,"smax"))SMAX=val; else if(!strcmp(key,"slope_w"))SLOPE_W=val; else if(!strcmp(key,"turn_w"))TURN_W=val;
        else if(!strcmp(key,"side_w"))SIDE_W=val; else if(!strcmp(key,"bridge_f"))BRIDGE_F=val; else if(!strcmp(key,"tunnel_f"))TUN_F=val;
        else if(!strcmp(key,"tunnel_fix"))TUN_FIX=val; else if(!strcmp(key,"viaduct_f"))VIA_F=val; else if(!strcmp(key,"cover"))COVER=val;
        else if(!strcmp(key,"turn"))TURN=(int)val; else if(!strcmp(key,"tunnels"))TUNNELS=(int)val; else if(!strcmp(key,"viaducts"))VIADUCTS=(int)val;
        else if(!strcmp(key,"kmax"))KMAX=(int)val; else if(!strcmp(key,"viaduct_max"))VMAX=val; }
    fclose(f);
    // waypoints
    float wx[256], wz[256]; int nw=0; f=fopen(argv[6],"r"); while(nw<256 && fscanf(f,"%f %f",&wx[nw],&wz[nw])==2) nw++; fclose(f);
    // side slope (steepness of the ground itself): building across a steep face means big cuts
    float* G=malloc(MM*4);
    for(int j=0;j<M;j++) for(int i=0;i<M;i++){ if(!inb(i,j)){ G[(long)j*M+i]=0; continue; }
        float gx=(H(i+1,j)-H(i-1,j))/(2*C), gz=(H(i,j+1)-H(i,j-1))/(2*C); G[(long)j*M+i]=sqrtf(gx*gx+gz*gz); }
    long NS=MM*ND; float* g=malloc(NS*4); int* par=malloc(NS*4); unsigned char* typ=malloc(NS); unsigned char* cl=malloc(NS);
    FILE* out=fopen(argv[7],"w"); int lastdir=-1;
    for(int w=0; w+1<nw; w++){
        int si=(int)lrintf(wx[w]/C), sj=(int)lrintf(wz[w]/C), ti=(int)lrintf(wx[w+1]/C), tj=(int)lrintf(wz[w+1]/C);
        for(long k=0;k<NS;k++){ g[k]=1e30f; par[k]=-1; } memset(cl,0,NS); hn=0;
        for(int d=0;d<ND;d++){
            if(lastdir>=0){ int dd=abs(d-lastdir); if(dd>ND/2) dd=ND-dd; if(dd>TURN) continue; }
            long s=((long)sj*M+si)*ND+d; g[s]=0; typ[s]=0; push(hypotf((float)(ti-si),(float)(tj-sj))*C, (int)s); }
        long goal=-1; long expanded=0; int retried=0;
      again:
        while(hn>0){
            HE e=pop(); long s=e.s; if(cl[s]) continue; cl[s]=1; expanded++;
            int d=(int)(s%ND); long c=s/ND; int i=(int)(c%M), j=(int)(c/M);
            if(abs(i-ti)<=2 && abs(j-tj)<=2){ goal=s; break; }
            float h0=H(i,j);
            for(int dt=-TURN; dt<=TURN; dt++){
                int d2=(d+dt+ND)%ND; int i2=i+DX[d2], j2=j+DZ[d2]; if(!inb(i2,j2)) continue;
                float L=C*hypotf((float)DX[d2],(float)DZ[d2]); float h1=H(i2,j2); long c2=(long)j2*M+i2;
                float cost;
                int wet0=h0<0.5f, wet1=h1<0.5f;
                if(wet0||wet1){ cost=L*BRIDGE_F; }
                else {
                    int nsub=(int)ceilf(hypotf((float)DX[d2],(float)DZ[d2])); float s_=0, hp=h0; int bad=0;
                    for(int q=1;q<=nsub;q++){ float fx=i+DX[d2]*(float)q/nsub, fz=j+DZ[d2]*(float)q/nsub;
                        int ix=(int)fx, iz=(int)fz; float ax=fx-ix, az=fz-iz;
                        float hq=H(ix,iz)*(1-ax)*(1-az)+H(ix+1,iz)*ax*(1-az)+H(ix,iz+1)*(1-ax)*az+H(ix+1,iz+1)*ax*az;
                        if(hq<0.5f){ bad=2; break; }
                        float sq=fabsf(hq-hp)/(L/nsub); if(sq>s_) s_=sq; hp=hq; }
                    if(bad==2){ cost=L*BRIDGE_F; goto costed; }
                    if(s_>SMAX*1.15f) continue;            // too steep to drive
                    float r=s_/SMAX; float side=G[c2];
                    cost=L*(1.f + SLOPE_W*r*r*r + SIDE_W*fmaxf(side-0.25f,0)*fmaxf(side-0.25f,0)*4.f);
                }
              costed:
                cost += L*X[c2] + TURN_W*C*(float)(dt*dt)*0.3f;
                long s2=c2*ND+d2; float ng=g[s]+cost;
                if(ng<g[s2]){ g[s2]=ng; par[s2]=(int)s; typ[s2]=0; push(ng+hypotf((float)(ti-i2),(float)(tj-j2))*C,(int)s2); }
            }
            // straight tunnels through ridges and viaducts over deep valleys
            if(TUNNELS||VIADUCTS){
                float L1=C*hypotf((float)DX[d],(float)DZ[d]);
                for(int k=2;k<=KMAX;k++){
                    int ie=i+DX[d]*k, je=j+DZ[d]*k; if(!inb(ie,je)) break;
                    float he=H(ie,je); if(he<0.5f) break;
                    float L=L1*k; if(fabsf(he-h0)/L>SMAX) continue;
                    // ground above (+) or below (-) the straight line, cell by cell
                    float inner_min=1e9f, edge_min=1e9f, all_max=-1e9f, all_min=1e9f;
                    for(int q=1;q<k;q++){ float line=h0+(he-h0)*(float)q/k; float cv=H(i+DX[d]*q, j+DZ[d]*q)-line;
                        if(q>=3 && q<=k-3){ if(cv<inner_min) inner_min=cv; } else if(cv<edge_min) edge_min=cv;
                        if(cv>all_max) all_max=cv; if(cv<all_min) all_min=cv; }
                    long s2=((long)je*M+ie)*ND+d; float ng; int t=0;
                    if(TUNNELS && k>=6 && inner_min>COVER && edge_min>-2.f){ ng=g[s]+L*TUN_F+TUN_FIX; t=1; }
                    else if(VIADUCTS && k>=3 && L<=VMAX && all_max< -1.f && all_min< -25.f){ ng=g[s]+L*VIA_F; t=2; }
                    else continue;
                    if(ng<g[s2]){ g[s2]=ng; par[s2]=(int)s; typ[s2]=(unsigned char)(t*64+k); push(ng+hypotf((float)(ti-ie),(float)(tj-je))*C,(int)s2); }
                }
            }
        }
        if(goal<0 && lastdir>=0 && !retried){       // the heading we arrived with may point into a wall
            retried=1; lastdir=-1; for(long k=0;k<NS;k++){ g[k]=1e30f; par[k]=-1; } memset(cl,0,NS); hn=0;
            for(int d=0;d<ND;d++){ long s=((long)sj*M+si)*ND+d; g[s]=0; typ[s]=0; push(hypotf((float)(ti-si),(float)(tj-sj))*C,(int)s); }
            goto again; }
        if(goal<0){ fprintf(stderr,"no route for leg %d (%.0f,%.0f)->(%.0f,%.0f), expanded %ld\n",w,wx[w],wz[w],wx[w+1],wz[w+1],expanded); fprintf(out,"FAIL %d\n",w); lastdir=-1; continue; }
        // walk back
        long cap=1<<20, n=0; long* st=malloc(cap*sizeof(long));
        for(long s=goal; s>=0; s=par[s]) st[n++]=s;
        lastdir=(int)(goal%ND);
        for(long q=n-1;q>=0;q--){ long s=st[q]; long c=s/ND; int i=(int)(c%M), j=(int)(c/M); int t=typ[s]>>6;
            if(w>0 && q==n-1) continue;                 // shared waypoint
            fprintf(out,"%d %d %d\n",i,j,t); }
        free(st);
        fprintf(stderr,"leg %d: %ld states expanded, cost %.0f\n",w,expanded,g[goal]);
    }
    fclose(out); return 0;
}
