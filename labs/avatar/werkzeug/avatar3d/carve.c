// Umrisshülle: für jedes Voxel Anteil/Anzahl der Bilder, in denen es außerhalb der Maske liegt; danach Rückprojektion
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#define H 720
#define W 432
// cams: K x 12 Projektionsmatrizen (float), masks: K*H*W uint8 (Abstandsfeld -> maske>0)
void carve(int K,const float*P,const uint8_t*M,int nx,int ny,int nz,const float*o,float vs,int tol,uint8_t*vol){
  #pragma omp parallel for schedule(dynamic,2)
  for(int y=0;y<ny;y++) for(int z=0;z<nz;z++) for(int x=0;x<nx;x++){
    float X=o[0]+x*vs,Y=o[1]+y*vs,Z=o[2]+z*vs; int bad=0;
    for(int k=0;k<K&&bad<=tol;k++){ const float*p=P+12*k;
      float w=p[8]*X+p[9]*Y+p[10]*Z+p[11]; int u=(int)floorf((p[0]*X+p[1]*Y+p[2]*Z+p[3])/w),v=(int)floorf((p[4]*X+p[5]*Y+p[6]*Z+p[7])/w);
      if(u<0||v<0||u>=W||v>=H) {bad+=0;continue;}
      if(!M[(size_t)k*H*W+v*W+u]) bad++; }
    vol[((size_t)y*nz+z)*nx+x]=bad<=tol; }
}
void splat(int K,const float*P,int nx,int ny,int nz,const float*o,float vs,const uint8_t*vol,uint8_t*out){
  #pragma omp parallel for
  for(int k=0;k<K;k++){ const float*p=P+12*k; uint8_t*I=out+(size_t)k*H*W;
    for(int y=0;y<ny;y++) for(int z=0;z<nz;z++) for(int x=0;x<nx;x++) if(vol[((size_t)y*nz+z)*nx+x]){
      float X=o[0]+x*vs,Y=o[1]+y*vs,Z=o[2]+z*vs; float w=p[8]*X+p[9]*Y+p[10]*Z+p[11];
      float u=(p[0]*X+p[1]*Y+p[2]*Z+p[3])/w,v=(p[4]*X+p[5]*Y+p[6]*Z+p[7])/w; int r=(int)ceilf(vs*.6f);
      int u0=(int)floorf(u-vs*.5f),u1=(int)floorf(u+vs*.5f),v0=(int)floorf(v-vs*.5f),v1=(int)floorf(v+vs*.5f);
      for(int b=v0;b<=v1;b++)for(int a=u0;a<=u1;a++) if(a>=0&&b>=0&&a<W&&b<H) I[b*W+a]=1; } }
}
