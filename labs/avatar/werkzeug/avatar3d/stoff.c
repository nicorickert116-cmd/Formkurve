// Stoff: viele kleine Schritte (XPBD), Kontakt mit dem bewegten Körper, Reibung, einfacher Selbstkontakt
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct{float x,y,z;} V;
static inline V sub(V a,V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};} static inline V add(V a,V b){return (V){a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V mul(V a,float s){return (V){a.x*s,a.y*s,a.z*s};} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V crs(V a,V b){return (V){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} static inline float len(V a){return sqrtf(dot(a,a));}
static V ctri(V p,V a,V b,V c,float*u,float*v){ V ab=sub(b,a),ac=sub(c,a),ap=sub(p,a); float d1=dot(ab,ap),d2=dot(ac,ap); if(d1<=0&&d2<=0){*u=*v=0;return a;}
  V bp=sub(p,b); float d3=dot(ab,bp),d4=dot(ac,bp); if(d3>=0&&d4<=d3){*u=1;*v=0;return b;} float vc=d1*d4-d3*d2; if(vc<=0&&d1>=0&&d3<=0){float t=d1/(d1-d3);*u=t;*v=0;return add(a,mul(ab,t));}
  V cp=sub(p,c); float d5=dot(ab,cp),d6=dot(ac,cp); if(d6>=0&&d5<=d6){*u=0;*v=1;return c;} float vb=d5*d2-d1*d6; if(vb<=0&&d2>=0&&d6<=0){float t=d2/(d2-d6);*u=0;*v=t;return add(a,mul(ac,t));}
  float va=d3*d6-d5*d4; if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0){float t=(d4-d3)/((d4-d3)+(d5-d6));*u=1-t;*v=t;return add(b,mul(sub(c,b),t));} float dn=1/(va+vb+vc);*u=vb*dn;*v=vc*dn;return add(a,add(mul(ab,*u),mul(ac,*v)));}
#define GX 128
#define GY 96
#define GZ 128
// prm: 0 Teilschritte,1 dt Bild,2 Schwerkraft,3 Zug,4 Druck,5 Biegung (Nachgiebigkeiten),6 Dicke,7 Reibung,8 Dämpfung,9 Selbstabstand,10 Suchradius
void stoff(int nf,int nb,int nt,const float*Yb,const int*Tb,int n,const float*Yg,const float*pin,int ne,const int*E,const float*L0,int nq,const int*Q,const float*Q0,const float*prm,const float*dick,const float*kappe,float*out){
  int ns=(int)prm[0]; float h=prm[1]/ns,cs=6.f; V*x=malloc(n*sizeof(V)),*p=malloc(n*sizeof(V)),*b0=malloc(nb*sizeof(V)),*b1=malloc(nb*sizeof(V)),*N=malloc(nb*sizeof(V)); int*head=malloc(sizeof(int)*GX*GY*GZ); int cap=nt*24,*nx=malloc(sizeof(int)*cap),*ti=malloc(sizeof(int)*cap);
  memcpy(x,Yg,n*sizeof(V)); V*vel=calloc(n,sizeof(V)); memcpy(b1,Yb,nb*sizeof(V)); memcpy(out,x,n*sizeof(V)); int*sh=malloc(sizeof(int)*GX*GY*GZ),*sn=malloc(sizeof(int)*n);
  for(int f=1;f<nf;f++) for(int s=1;s<=ns;s++){ float t=(float)s/ns; const V*A=(const V*)Yb+(size_t)(f-1)*nb,*B=(const V*)Yb+(size_t)f*nb,*ga=(const V*)Yg+(size_t)(f-1)*n,*gb=(const V*)Yg+(size_t)f*n;
    memcpy(b0,b1,nb*sizeof(V)); for(int i=0;i<nb;i++) b1[i]=add(mul(A[i],1-t),mul(B[i],t));
    memset(N,0,nb*sizeof(V)); V mn={1e9,1e9,1e9}; for(int i=0;i<nb;i++){mn.x=fminf(mn.x,b1[i].x);mn.y=fminf(mn.y,b1[i].y);mn.z=fminf(mn.z,b1[i].z);} mn=sub(mn,(V){14,14,14});
    memset(head,-1,sizeof(int)*GX*GY*GZ); int m=0;
    for(int k=0;k<nt;k++){ V a=b1[Tb[3*k]],b=b1[Tb[3*k+1]],c=b1[Tb[3*k+2]]; V q=crs(sub(b,a),sub(c,a)); for(int j=0;j<3;j++) N[Tb[3*k+j]]=add(N[Tb[3*k+j]],q);
      int lo[3],hi[3]; float*pa=(float*)&a,*pb=(float*)&b,*pc=(float*)&c,*pm=(float*)&mn; int G[3]={GX,GY,GZ}; for(int j=0;j<3;j++){lo[j]=(int)((fminf(pa[j],fminf(pb[j],pc[j]))-pm[j])/cs);hi[j]=(int)((fmaxf(pa[j],fmaxf(pb[j],pc[j]))-pm[j])/cs);if(lo[j]<0)lo[j]=0;if(hi[j]>=G[j])hi[j]=G[j]-1;}
      for(int X=lo[0];X<=hi[0];X++)for(int Y=lo[1];Y<=hi[1];Y++)for(int Z=lo[2];Z<=hi[2];Z++) if(m<cap){int c0=(X*GY+Y)*GZ+Z;ti[m]=k;nx[m]=head[c0];head[c0]=m++;} }
    for(int i=0;i<nb;i++) N[i]=mul(N[i],1/(len(N[i])+1e-9f));
    float dmp=expf(-prm[8]*h);
    for(int i=0;i<n;i++){ p[i]=x[i]; if(pin[i]>=1){x[i]=add(mul(ga[i],1-t),mul(gb[i],t));continue;} vel[i].y-=prm[2]*h; vel[i]=mul(vel[i],dmp); x[i]=add(x[i],mul(vel[i],h)); float pi=pin[i]<0?-pin[i]*(kappe[(size_t)(f-1)*4]*(1-t)+kappe[(size_t)f*4]*t):pin[i]; if(pi>0){V g=add(mul(ga[i],1-t),mul(gb[i],t)); float k=1-powf(1-pi,1.f/3); x[i]=add(mul(x[i],1-k),mul(g,k));} }
    for(int rep=0;rep<2;rep++){ float at=prm[3]/(h*h),ac=prm[4]/(h*h),ab=prm[5]/(h*h);
      for(int z=0;z<ne;z++){ int e=(s&1)?z:ne-1-z; int i=E[2*e],j=E[2*e+1]; float wi=pin[i]<1,wj=pin[j]<1,w=wi+wj; if(w==0)continue; V d=sub(x[i],x[j]); float l=len(d)+1e-9f,C=l-L0[e]; float a=C>0?at:ac; float g=-C/(w+a)/l; x[i]=add(x[i],mul(d,g*wi)); x[j]=sub(x[j],mul(d,g*wj)); }
      for(int z=0;z<nq;z++){ int i=Q[2*z],j=Q[2*z+1]; float wi=pin[i]<1,wj=pin[j]<1,w=wi+wj; if(w==0)continue; V d=sub(x[i],x[j]); float l=len(d)+1e-9f,C=l-Q0[z]; if(C>0) C*=.3f; float g=-C/(w+ab)/l; x[i]=add(x[i],mul(d,g*wi)); x[j]=sub(x[j],mul(d,g*wj)); } }
    // Stoff bleibt unter dem Bund (Ebene je Bild)
    { const float*k0=kappe+(size_t)(f-1)*4,*k1=kappe+(size_t)f*4; V kn={k0[0]*(1-t)+k1[0]*t,k0[1]*(1-t)+k1[1]*t,k0[2]*(1-t)+k1[2]*t}; float kd=k0[3]*(1-t)+k1[3]*t; for(int i=0;i<n;i++) if(pin[i]<1){ float o=x[i].y*kn.y-kd; if(o>0) x[i]=sub(x[i],mul(kn,o*.5f)); } }
    // Selbstkontakt
    if(prm[9]>0){ memset(sh,-1,sizeof(int)*GX*GY*GZ); for(int i=0;i<n;i++){int X=(int)((x[i].x-mn.x)/cs),Y=(int)((x[i].y-mn.y)/cs),Z=(int)((x[i].z-mn.z)/cs); if(X<0||Y<0||Z<0||X>=GX||Y>=GY||Z>=GZ){sn[i]=-2;continue;} int c=(X*GY+Y)*GZ+Z; 
        for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int d=-1;d<=1;d++){int P=X+a,O=Y+b,R=Z+d; if(P<0||O<0||R<0||P>=GX||O>=GY||R>=GZ)continue; for(int j=sh[(P*GY+O)*GZ+R];j>=0;j=sn[j]){ V r0=sub(((V*)Yg)[i],((V*)Yg)[j]); if(dot(r0,r0)<(2.2f*prm[9])*(2.2f*prm[9])) continue; V q=sub(x[i],x[j]); float l=len(q); if(l<prm[9]&&l>1e-6f){ float wi=pin[i]<1,wj=pin[j]<1; if(wi+wj==0)continue; float g=(prm[9]-l)/l/(wi+wj)*.5f; x[i]=add(x[i],mul(q,g*wi)); x[j]=sub(x[j],mul(q,g*wj)); } } }
        sn[i]=sh[c]; sh[c]=i; } }
    #pragma omp parallel for schedule(dynamic,64)
    for(int i=0;i<n;i++){ if(pin[i]>=1) continue; float best=prm[10]*prm[10]; int bt=-1; float bu=0,bv=0; V bc={0,0,0}; int r=(int)ceilf(prm[10]/cs); int X=(int)((x[i].x-mn.x)/cs),Y=(int)((x[i].y-mn.y)/cs),Z=(int)((x[i].z-mn.z)/cs);
      for(int q=0;q<=r;q++){ if(bt>=0&&best<(q-1)*cs*(q-1)*cs) break; for(int a=-q;a<=q;a++)for(int b=-q;b<=q;b++)for(int d=-q;d<=q;d++){ if(abs(a)!=q&&abs(b)!=q&&abs(d)!=q)continue; int P=X+a,O=Y+b,R=Z+d; if(P<0||O<0||R<0||P>=GX||O>=GY||R>=GZ)continue; for(int e=head[(P*GY+O)*GZ+R];e>=0;e=nx[e]){int k=ti[e]; float u,v; V c=ctri(x[i],b1[Tb[3*k]],b1[Tb[3*k+1]],b1[Tb[3*k+2]],&u,&v); V w=sub(x[i],c); float d2=dot(w,w); if(d2<best){best=d2;bt=k;bu=u;bv=v;bc=c;} } } }
      if(bt<0) continue; int a=Tb[3*bt],b=Tb[3*bt+1],c=Tb[3*bt+2]; V nn=add(mul(N[a],1-bu-bv),add(mul(N[b],bu),mul(N[c],bv))); nn=mul(nn,1/(len(nn)+1e-9f)); V w=sub(x[i],bc); float sd=dot(w,nn); float l=sqrtf(best); if(sd<0) l=-l; 
      if(l<dick[i]){ float push=dick[i]-l; x[i]=add(x[i],mul(nn,push>2.5f?2.5f:push)); V bo=add(mul(b0[a],1-bu-bv),add(mul(b0[b],bu),mul(b0[c],bv))); V rel=sub(sub(x[i],p[i]),sub(bc,bo)); V tg=sub(rel,mul(nn,dot(rel,nn))); float tl=len(tg),mx=prm[7]*(push>2.5f?2.5f:push); float k=tl>1e-9f?fminf(1.f,mx/tl):0; x[i]=sub(x[i],mul(tg,k)); } }
    for(int i=0;i<n;i++){ vel[i]=mul(sub(x[i],p[i]),1/h); float l=len(vel[i]); if(l>2500) vel[i]=mul(vel[i],2500/l); }
    if(s==ns) memcpy(out+(size_t)f*n*3,x,n*sizeof(V)); }
  free(x);free(p);free(b0);free(b1);free(N);free(head);free(nx);free(ti);free(vel);free(sh);free(sn);
}
