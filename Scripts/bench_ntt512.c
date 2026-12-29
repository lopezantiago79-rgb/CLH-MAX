// Micro-benchmark C: A*s en Z_q[X]/Phi_257, producto directo (operando pequeno, SIMD auto) vs NTT-512 (PA=469762049)
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define NC 256
#define NN 512
#define PA 469762049u
static uint32_t TWF[9][256], TWI[9][256], NINV;
static uint64_t pw(uint64_t b, uint64_t e){uint64_t r=1;b%=PA;while(e){if(e&1)r=r*b%PA;b=b*b%PA;e>>=1;}return r;}
static void init(void){
  uint64_t w=pw(3,(PA-1)/NN), wi=pw(w,PA-2);
  for(int s=0;s<9;s++){int half=NN>>(s+1);            // DIF: half = 256,128,...,1
    for(int j=0;j<half;j++){TWF[s][j]=pw(w,(uint64_t)j*(NN/(2*half)));}}
  for(int s=0;s<9;s++){int half=1<<s;                  // DIT: half = 1,2,...,256
    for(int j=0;j<half;j++){TWI[s][j]=pw(wi,(uint64_t)j*(NN/(2*half)));}}
  NINV=pw(NN,PA-2);
}
static void ntt_fwd(uint32_t *a){ // DIF natural -> bitrev
  for(int s=0;s<9;s++){int half=NN>>(s+1);
    for(int b=0;b<NN;b+=2*half) for(int j=0;j<half;j++){
      uint32_t u=a[b+j], v=a[b+j+half];
      uint32_t x=u+v; if(x>=PA)x-=PA;
      uint32_t y=u+PA-v; a[b+j]=x; a[b+j+half]=(uint32_t)((uint64_t)y*TWF[s][j]%PA);}}
}
static void ntt_inv(uint32_t *a){ // DIT bitrev -> natural (sin escalar)
  for(int s=0;s<9;s++){int half=1<<s;
    for(int b=0;b<NN;b+=2*half) for(int j=0;j<half;j++){
      uint32_t u=a[b+j]; uint32_t v=(uint32_t)((uint64_t)a[b+j+half]*TWI[s][j]%PA);
      uint32_t x=u+v; if(x>=PA)x-=PA; uint32_t y=u+PA-v; if(y>=PA)y-=PA;
      a[b+j]=x; a[b+j+half]=y;}}
}
static void to_ntt(uint32_t *out, const int16_t *c){ // centrado -> mod PA, relleno, NTT
  for(int i=0;i<NC;i++) out[i]= c[i]<0 ? (uint32_t)(c[i]+(int)PA) : (uint32_t)c[i];
  memset(out+NC,0,NC*4); ntt_fwd(out);
}
static void fold(int16_t *out, const int64_t *c, int q){ // c[0..510] exactos
  int64_t p[257];
  for(int i=0;i<257;i++) p[i]=c[i]+(i<254? c[i+257]:0);
  for(int i=0;i<NC;i++){int64_t v=(p[i]-p[256])%q; if(v<0)v+=q; out[i]=(int16_t)v;}
}
// ---- A*s por producto directo (acumula k productos en int32, un solo pliegue) ----
static void mv_school(int16_t out[][NC], int16_t (*A)[NC], int16_t s[][NC], int k, int q){
  for(int i=0;i<k;i++){
    int32_t c[511]; memset(c,0,sizeof c);
    for(int j=0;j<k;j++){const int16_t *a=A[i*k+j]; const int16_t *sj=s[j];
      for(int t=0;t<NC;t++){int32_t st=sj[t]; int32_t *cc=c+t; for(int u=0;u<NC;u++) cc[u]+=(int32_t)a[u]*st;}}
    int64_t c64[511]; for(int u=0;u<511;u++)c64[u]=c[u]; fold(out[i],c64,q);}
}
// ---- A*s por NTT-512; Ahat opcional (NULL => transformar A en cada llamada) ----
static void mv_ntt(int16_t out[][NC], int16_t (*A)[NC], uint32_t (*Ahat)[NN], int16_t s[][NC], int k, int q){
  uint32_t sh[4][NN], tmp[16][NN]; uint32_t (*Ah)[NN]=Ahat;
  for(int j=0;j<k;j++) to_ntt(sh[j],s[j]);
  if(!Ah){for(int e=0;e<k*k;e++) to_ntt(tmp[e],A[e]); Ah=tmp;}
  for(int i=0;i<k;i++){
    uint32_t acc[NN];
    for(int u=0;u<NN;u++){uint64_t sum=0; for(int j=0;j<k;j++) sum+=(uint64_t)Ah[i*k+j][u]*sh[j][u]; acc[u]=(uint32_t)(sum%PA);}
    ntt_inv(acc);
    int64_t c[511]; for(int u=0;u<511;u++){uint64_t x=(uint64_t)acc[u]*NINV%PA; c[u]= x>PA/2 ? (int64_t)x-(int64_t)PA : (int64_t)x;}
    fold(out[i],c,q);}
}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e9+t.tv_nsec;}
int main(void){
  init(); srand(1);
  int ks[3]={2,3,4}, qs[3]={2663,3329,3643};
  for(int c=0;c<3;c++){int k=ks[c], q=qs[c];
    static int16_t A[16][NC], s[4][NC], o1[4][NC], o2[4][NC]; static uint32_t Ahat[16][NN];
    for(int e=0;e<k*k;e++)for(int u=0;u<NC;u++)A[e][u]=(int16_t)((rand()%q)-q/2);   // centrado
    for(int j=0;j<k;j++)for(int u=0;u<NC;u++)s[j][u]=(int16_t)((rand()%5)-2);
    for(int e=0;e<k*k;e++) to_ntt(Ahat[e],A[e]);
    mv_school(o1,A,s,k,q); mv_ntt(o2,A,NULL,s,k,q);
    if(memcmp(o1,o2,sizeof(int16_t)*NC*k)){printf("MISMATCH k=%d\n",k);return 1;}
    mv_ntt(o2,A,Ahat,s,k,q); if(memcmp(o1,o2,sizeof(int16_t)*NC*k)){printf("MISMATCH warm k=%d\n",k);return 1;}
    int R=20000; double t0,t1,t2,t3; volatile int sink=0;
    t0=now(); for(int r=0;r<R;r++){mv_school(o1,A,s,k,q); sink+=o1[0][r&255];} t1=now();
    for(int r=0;r<R;r++){mv_ntt(o2,A,NULL,s,k,q); sink+=o2[0][r&255];} t2=now();
    for(int r=0;r<R;r++){mv_ntt(o2,A,Ahat,s,k,q); sink+=o2[0][r&255];} t3=now();
    printf("k=%d q=%d | directo %7.2f us | NTT-512 (A fria) %7.2f us | NTT-512 (A guardada) %7.2f us\n",
           k,q,(t1-t0)/R/1e3,(t2-t1)/R/1e3,(t3-t2)/R/1e3);
  }
  return 0;
}
