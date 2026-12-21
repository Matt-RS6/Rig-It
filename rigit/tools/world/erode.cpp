// Stream-power erosion: implicit, O(n log n) per step. in: uplift,K,h0 float32 NxN; out: height, drainage area, filled height
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <queue>
#include <algorithm>
using namespace std; int main(int c,char**v){int N=atoi(v[1]),it=atoi(v[2]);double dx=atof(v[3])/N,dt=1,m=.45;size_t M=(size_t)N*N;vector<float>U(M),K(M),h(M),A(M),w(M);auto rd=[&](const char*f,vector<float>&a){FILE*p=fopen(f,"rb");fread(a.data(),4,M,p);fclose(p);};rd("U.bin",U);rd("K.bin",K);rd("h0.bin",h);vector<int>r(M),o;o.reserve(M);vector<char>d(M);
 int DX[8]={1,-1,0,0,1,1,-1,-1},DY[8]={0,0,1,-1,1,-1,1,-1};typedef pair<float,int>P;
 for(int s=0;s<it;s++){o.clear();fill(d.begin(),d.end(),0);priority_queue<P,vector<P>,greater<P>>q;for(size_t i=0;i<M;i++){int x=i%N,y=i/N;if(U[i]<0){q.push({h[i],(int)i});d[i]=1;r[i]=i;w[i]=h[i];}}
  while(!q.empty()){auto[a,i]=q.top();q.pop();o.push_back(i);int x=i%N,y=i/N;for(int k=0;k<8;k++){int X=x+DX[k],Y=y+DY[k];if(X<0||Y<0||X>=N||Y>=N)continue;int j=Y*N+X;if(d[j])continue;d[j]=1;r[j]=i;w[j]=max(h[j],a+1e-3f);q.push({w[j],j});}}
  // steepest receiver on the filled surface
  for(int i:o){if(r[i]==i)continue;int x=i%N,y=i/N;float b=0;for(int k=0;k<8;k++){int X=x+DX[k],Y=y+DY[k];if(X<0||Y<0||X>=N||Y>=N)continue;int j=Y*N+X;float g=(w[i]-w[j])/(k<4?1:1.4142f);if(g>b){b=g;r[i]=j;}}}
  fill(A.begin(),A.end(),dx*dx);for(size_t k=M;k-->0;){int i=o[k];if(r[i]!=i)A[r[i]]+=A[i];}
  if(s==it-1)break;
  for(int i:o){if(r[i]==i)continue;int j=r[i];double L=(abs(i%N-j%N)+abs(i/N-j/N)==2)?1.4142*dx:dx;double f=K[i]*pow(A[i],m)*dt/L;double H=h[i]+U[i]*dt;if(H>h[j])H=(H+f*h[j])/(1+f);h[i]=H;}
  // hillslope smoothing
  for(int y=1;y<N-1;y++)for(int x=1;x<N-1;x++){size_t i=(size_t)y*N+x;if(U[i]>=0)h[i]+=.02f*(h[i-1]+h[i+1]+h[i-N]+h[i+N]-4*h[i]);}}
 auto wr=[&](const char*f,vector<float>&a){FILE*p=fopen(f,"wb");fwrite(a.data(),4,M,p);fclose(p);};wr("h.bin",h);wr("A.bin",A);wr("w.bin",w);FILE*p=fopen("r.bin","wb");fwrite(r.data(),4,M,p);fclose(p);}
