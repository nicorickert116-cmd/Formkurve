/* Weichgewebe: ortsweiser Schritt der Projective Dynamics. Je Tetraeder: Drehung (Formtreue) und Rauminhalt. */
#include <math.h>
#include <string.h>
static void drehung(const double*F,double*q){ /* Drehanteil von F (zeilenweise 3x3), warm gestartet mit q (w,x,y,z) */
  for(int it=0;it<12;it++){ double w=q[0],x=q[1],y=q[2],z=q[3];
    double R[9]={1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)};
    double o[3]={0,0,0},s=0; for(int c=0;c<3;c++){ double r0=R[c],r1=R[3+c],r2=R[6+c],a0=F[c],a1=F[3+c],a2=F[6+c]; o[0]+=r1*a2-r2*a1; o[1]+=r2*a0-r0*a2; o[2]+=r0*a1-r1*a0; s+=r0*a0+r1*a1+r2*a2; }
    double k=1./(fabs(s)+1e-9); o[0]*=k;o[1]*=k;o[2]*=k; double a=sqrt(o[0]*o[0]+o[1]*o[1]+o[2]*o[2]); if(a<1e-7) break;
    double h=.5*a,sn=sin(h)/a,cw=cos(h),cx=o[0]*sn,cy=o[1]*sn,cz=o[2]*sn;
    double n[4]={cw*w-cx*x-cy*y-cz*z,cw*x+cx*w+cy*z-cz*y,cw*y-cx*z+cy*w+cz*x,cw*z+cx*y-cy*x+cz*w}; double l=1./sqrt(n[0]*n[0]+n[1]*n[1]+n[2]*n[2]+n[3]*n[3]); for(int i=0;i<4;i++) q[i]=n[i]*l; } }
/* x: Knoten n*3, T: Tetraeder m*4, G: je Tet 4x3 Ableitungen der Ansatzfunktionen, w: Gewicht je Tet, kv: Verhältnis Volumen/Form, S: Vorstreckung je Tet 3x3 (oder NULL), q: m*4, b: n*3 rechte Seite (wird addiert) */
void schritt(int m,const int*T,const double*G,const double*w,double kv,const double*S,const double*x,double*q,double*b,double*det_){
  for(int e=0;e<m;e++){ const int*t=T+4*e; const double*g=G+12*e; double F[9]={0}; for(int a=0;a<4;a++){ const double*p=x+3*t[a]; for(int i=0;i<3;i++) for(int j=0;j<3;j++) F[3*i+j]+=p[i]*g[3*a+j]; }
    double*qq=q+4*e; double w_=qq[0],X,Y,Z; double R[9];
    if(S){ const double*s=S+9*e; double M[9]; for(int i=0;i<3;i++) for(int j=0;j<3;j++) M[3*i+j]=F[3*i]*s[j]+F[3*i+1]*s[3+j]+F[3*i+2]*s[6+j]; drehung(M,qq); } else drehung(F,qq);
    w_=qq[0];X=qq[1];Y=qq[2];Z=qq[3]; R[0]=1-2*(Y*Y+Z*Z);R[1]=2*(X*Y-w_*Z);R[2]=2*(X*Z+w_*Y);R[3]=2*(X*Y+w_*Z);R[4]=1-2*(X*X+Z*Z);R[5]=2*(Y*Z-w_*X);R[6]=2*(X*Z-w_*Y);R[7]=2*(Y*Z+w_*X);R[8]=1-2*(X*X+Y*Y);
    if(S){ const double*s=S+9*e; double M[9]; for(int i=0;i<3;i++) for(int j=0;j<3;j++) M[3*i+j]=R[3*i]*s[j]+R[3*i+1]*s[3+j]+R[3*i+2]*s[6+j]; memcpy(R,M,sizeof M); }
    double P[9]; memcpy(P,F,sizeof P); double d0=0;
    for(int it=0;it<4;it++){ double c[9]={P[4]*P[8]-P[5]*P[7],P[5]*P[6]-P[3]*P[8],P[3]*P[7]-P[4]*P[6],P[2]*P[7]-P[1]*P[8],P[0]*P[8]-P[2]*P[6],P[1]*P[6]-P[0]*P[7],P[1]*P[5]-P[2]*P[4],P[2]*P[3]-P[0]*P[5],P[0]*P[4]-P[1]*P[3]};
      double d=P[0]*c[0]+P[1]*c[1]+P[2]*c[2],n=1e-6; if(it==0) d0=d; for(int i=0;i<9;i++) n+=c[i]*c[i]; if(d<.05&&it==0){ memcpy(P,R,sizeof P); break; } double l=(1.-d)/n; if(l>.5)l=.5; if(l<-.5)l=-.5; for(int i=0;i<9;i++) P[i]+=l*c[i]; }
    if(det_) det_[e]=d0; double ww=w[e]; for(int a=0;a<4;a++){ double*o=b+3*t[a]; for(int i=0;i<3;i++){ double s=0; for(int j=0;j<3;j++) s+=(R[3*i+j]+kv*P[3*i+j])*g[3*a+j]; o[i]+=ww*s; } } } }
