// Voxel-space terrain render: render <N> <W> <h.f32> <col.u8 rgb> <out.ppm> camx camz camy yaw pitch_px fov_deg w h
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
int main(int c, char** v){
    int N=atoi(v[1]); float W=atof(v[2]); long NN=(long)N*N; float px=W/(N-1);
    float* H=malloc(NN*4); FILE* f=fopen(v[3],"rb"); fread(H,4,NN,f); fclose(f);
    unsigned char* C=malloc(NN*3); f=fopen(v[4],"rb"); fread(C,1,NN*3,f); fclose(f);
    float cx=atof(v[6]), cz=atof(v[7]), cy=atof(v[8]), yaw=atof(v[9]), horizon=atof(v[10]), fov=atof(v[11])*M_PI/180; int w=atoi(v[12]), h=atoi(v[13]);
    unsigned char* img=malloc((long)w*h*3);
    for(long i=0;i<(long)w*h;i++){ int y=i/w; float t=(float)y/h; img[i*3]=110+60*t; img[i*3+1]=160+50*t; img[i*3+2]=225+20*t; }
    float focal=(w/2)/tanf(fov/2);
    for(int x=0;x<w;x++){
        float a=yaw+atanf((x-w/2)/focal); float dx=cosf(a), dz=sinf(a); float cosr=cosf(a-yaw);
        int ybuf=h; float z=1;
        while(z<40000 && ybuf>0){
            float sx=cx+dx*z, sz=cz+dz*z; int i=(int)(sx/px+.5f), j=(int)(sz/px+.5f);
            if(i<0||j<0||i>=N||j>=N){ z+= 2+z*0.004f; continue; }
            long id=(long)j*N+i; float hh=H[id]; if(hh<0) hh=0;
            int sy=(int)((cy-hh)/(z*cosr)*focal + horizon);
            if(sy<ybuf){
                float fog=1-expf(-z/26000.f);
                for(int y=(sy<0?0:sy); y<ybuf; y++){ long o=((long)y*w+x)*3;
                    img[o]  =(unsigned char)(C[id*3]*(1-fog)+175*fog); img[o+1]=(unsigned char)(C[id*3+1]*(1-fog)+200*fog); img[o+2]=(unsigned char)(C[id*3+2]*(1-fog)+235*fog);}
                ybuf=sy;
            }
            z += 1.0f + z*0.0035f;
        }
    }
    f=fopen(v[5],"wb"); fprintf(f,"P6 %d %d 255\n",w,h); fwrite(img,1,(long)w*h*3,f); fclose(f); return 0;
}
