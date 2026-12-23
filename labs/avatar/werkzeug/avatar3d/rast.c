// Dreiecksraster mit Tiefenpuffer: id, baryzentrische Koordinaten, Tiefe
#include <math.h>
#include <stdint.h>
#include <stddef.h>
void rast(int K,int nv,int nt,const float*V,const int32_t*T,int H,int W,int32_t*ID,float*B,float*Z,int cull){
  #pragma omp parallel for schedule(dynamic,1)
  for(int k=0;k<K;k++){ const float*v=V+(size_t)k*nv*3; int32_t*id=ID+(size_t)k*H*W; float*z=Z+(size_t)k*H*W; float*b=B?B+(size_t)k*H*W*2:0;
    for(int i=0;i<H*W;i++){id[i]=-1;z[i]=1e30f;}
    for(int t=0;t<nt;t++){ const float*p0=v+3*T[3*t],*p1=v+3*T[3*t+1],*p2=v+3*T[3*t+2];
      float a=(p1[0]-p0[0])*(p2[1]-p0[1])-(p2[0]-p0[0])*(p1[1]-p0[1]);
      if(fabsf(a)<1e-9f) continue; if(cull&&a>0) continue; // Bild-y nach unten: Vorderseite a<0
      float mnx=fminf(p0[0],fminf(p1[0],p2[0])),mxx=fmaxf(p0[0],fmaxf(p1[0],p2[0])),mny=fminf(p0[1],fminf(p1[1],p2[1])),mxy=fmaxf(p0[1],fmaxf(p1[1],p2[1]));
      int x0=(int)ceilf(mnx-.5f),x1=(int)floorf(mxx-.5f),y0=(int)ceilf(mny-.5f),y1=(int)floorf(mxy-.5f);
      if(x0<0)x0=0;if(y0<0)y0=0;if(x1>=W)x1=W-1;if(y1>=H)y1=H-1; float ia=1.f/a;
      for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){ float px=x+.5f,py=y+.5f;
        float w1=((px-p0[0])*(p2[1]-p0[1])-(p2[0]-p0[0])*(py-p0[1]))*ia, w2=((p1[0]-p0[0])*(py-p0[1])-(px-p0[0])*(p1[1]-p0[1]))*ia, w0=1-w1-w2;
        if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f) continue;
        float d=w0*p0[2]+w1*p1[2]+w2*p2[2]; int i=y*W+x; if(d<z[i]){z[i]=d;id[i]=t;if(b){b[2*i]=w1;b[2*i+1]=w2;}} } } }
}
