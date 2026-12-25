// draw calls that cost nothing: what is left is what the processor does (LD_PRELOAD)
#define _GNU_SOURCE
#include <dlfcn.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
static int off(void){ static int n=0,v=0; if(n++%2000==0) v=access("/tmp/nogl.on",F_OK)==0; return v; }
typedef void (*DE)(unsigned,int,unsigned,const void*); typedef void (*DA)(unsigned,int,int); typedef void (*DR)(unsigned,unsigned,unsigned,int,unsigned,const void*); typedef void* (*GP)(const unsigned char*);
static DR rr; static DE ri;
void glDrawElements(unsigned m,int c,unsigned t,const void*i){ static DE r; if(!r) r=dlsym(RTLD_NEXT,"glDrawElements"); if(!off()) r(m,c,t,i); }
void glDrawArrays(unsigned m,int f,int c){ static DA r; if(!r) r=dlsym(RTLD_NEXT,"glDrawArrays"); if(!off()) r(m,f,c); }
static void myDR(unsigned m,unsigned a,unsigned b,int c,unsigned t,const void*i){ if(!off()) rr(m,a,b,c,t,i); }
void* glXGetProcAddressARB(const unsigned char*n){ static GP r; if(!r) r=dlsym(RTLD_NEXT,"glXGetProcAddressARB"); void*p=r(n); if(!strcmp((const char*)n,"glDrawRangeElements")){rr=p;return myDR;} if(!strcmp((const char*)n,"glDrawElements")) return glDrawElements; return p; }
void* glXGetProcAddress(const unsigned char*n){ return glXGetProcAddressARB(n); }
