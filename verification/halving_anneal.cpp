// Maximum halving lines: annealer with angularly sorted neighbour lists (about O(n log n) per proposal).
// usage: halving3 n sym seed secs T outdir savemin [startfile]     sym = 1 or 3 (order-3 integer matrix M=[[0,-1],[1,-1]])
// env: W1 W2 W3 weights of near-halving levels, CYC seconds per annealing cycle, HOT initial temperature factor.
// |coord| < 2^22, so cross products are exact in double and pseudo-angles of distinct directions differ by > 1e-14.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <vector>
#include <string>
#include <chrono>
#include <algorithm>
using namespace std; typedef long long ll; static const int N=128; static const double B=(1<<22)-1;
static int n,g,m; static bool cen; static double X[N],Y[N],wt[4*N]; static int L[N][N]; static double U[N][N]; static int J[N][N]; static uint8_t F[N][N];
struct R{uint64_t s;uint64_t operator()(){s^=s<<13;s^=s>>7;s^=s<<17;return s*0x2545F4914F6CDD1DULL;}double u(){return((*this)()>>11)*0x1p-53;}}rg;
static inline double pa(double dx,double dy,uint8_t&f){f=dy<0||(dy==0&&dx<0);if(f){dx=-dx;dy=-dy;}return -dx/(fabs(dx)+dy);}
// row: sorted neighbours of point p at (px,py) for coordinates A,C, starting from order ord; false when collinear
static double tu[N];
static bool mkrow(int p,double px,double py,const double*A,const double*C,const int*ord,double*u,int*jj,uint8_t*f,int*l){
 for(int k=0;k<n-1;k++){int j=ord[k];double dx=A[j]-px,dy=C[j]-py;if(dx==0&&dy==0)return false;tu[j]=pa(dx,dy,f[j]);}
 for(int k=0;k<n-1;k++){int j=ord[k];double x=tu[j];int q=k;while(q>0&&u[q-1]>x){u[q]=u[q-1];jj[q]=jj[q-1];q--;}u[q]=x;jj[q]=j;}
 for(int k=1;k<n-1;k++)if(u[k]-u[k-1]<4e-15)return false; if(u[n-2]-u[0]>2-4e-15)return false;
 int after0=0,before1=0;for(int k=0;k<n-1;k++)after0+=!f[jj[k]];
 for(int k=0;k<n-1;k++){int j=jj[k];if(!f[j])after0--;int c=after0+before1;l[j]=f[j]?n-2-c:c;if(f[j])before1++;}
 return true;}
static inline int dv(int l){return abs(2*l-(n-2));}
static double build(int&h){int ord[N];double e=0;int hh=0;for(int i=0;i<n;i+=g){if(cen&&i==n-1)break;int k=0;for(int j=0;j<n;j++)if(j!=i)ord[k++]=j;if(!mkrow(i,X[i],Y[i],X,Y,ord,U[i],J[i],F[i],L[i])){h=-1;return 0;}
  for(int j=0;j<n;j++)if(j!=i){int w2=g==1?1:(cen&&j==n-1)?6:3;e+=w2*.5*wt[dv(L[i][j])];hh+=w2*(dv(L[i][j])<=(n&1));}}h=hh/2;return e;}
int main(int c,char**v){n=atoi(v[1]);g=atoi(v[2]);uint64_t seed=atoll(v[3]);double secs=atof(v[4]),T0=atof(v[5]);string out=v[6];int smin=atoi(v[7]);
 rg.s=seed*0x9E3779B97F4A7C15ULL+12345;for(int i=0;i<20;i++)rg();auto ge=[](const char*k,double d){return getenv(k)?atof(getenv(k)):d;};
 double w1=ge("W1",.15),w2=ge("W2",.03),w3=ge("W3",0),cyc=ge("CYC",secs/3),hot=ge("HOT",2.5),loc=ge("LOC",0);for(int d=0;d<4*N;d++){int t=d/2;wt[d]=t==0?1:t==1?w1:t==2?w2:t==3?w3:0;}
 m=g==3?n/3:n;cen=g==3&&n%3==1;if(g==3&&n%3==2)return 1;
 auto ok=[&](double x,double y){return fabs(x)<=B&&fabs(y)<=B&&(g==1||fabs(x-y)<=B);};
 auto put=[&](double*A,double*C,int o,double x,double y){for(int r=0;r<g;r++){A[g*o+r]=x;C[g*o+r]=y;double a=-y,b=x-y;x=a;y=b;}};
 vector<pair<double,double>>st;if(c>8){FILE*f=fopen(v[8],"r");double a,b;while(f&&fscanf(f,"%lf %lf",&a,&b)==2)st.push_back({a,b});if(f)fclose(f);
  double mx=1;for(auto&q:st)mx=max({mx,fabs(q.first),fabs(q.second),g==3?fabs(q.first-q.second):0});if(mx>B){double s=B/mx;if(g==1)for(auto&q:st){q.first=rint(q.first*s);q.second=rint(q.second*s);}
   else for(size_t o=0;o+2<st.size();o+=3){double x=rint(st[o].first*s),y=rint(st[o].second*s);for(int r=0;r<3;r++){st[o+r]={x,y};double a=-y,b=x-y;x=a;y=b;}}}}
 auto t0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};
 int best=-1,rounds=0,saved=0;ll it=0,acc=0;double bx[N],by[N];vector<int>fin;static double NX[N],NY[N],ru[N];static int rj[N],rl[N];static uint8_t rf[N];
 while(el()<secs){rounds++;double rs=el(),re=min(secs,rs+cyc),E=0;int h=-1;bool warm=false;if(cen)X[n-1]=Y[n-1]=0;
  if(st.size()&&(rounds==1||rg.u()<.7)&&(g==1||(int)st.size()==n)){int tr=0;do{auto s=st;if((int)s.size()>n)for(size_t i=s.size()-1;i>0;i--)swap(s[i],s[rg()%(i+1)]);for(int i=0;i<n;i++)if(i<(int)s.size())X[i]=s[i].first,Y[i]=s[i].second;else{double q=pow(2,-2*rg.u());X[i]=rint((rg.u()*2-1)*B*q);Y[i]=rint((rg.u()*2-1)*B*q);}E=build(h);}while(h<0&&tr++<50);warm=h>=0;}
  else if(best>0&&rg.u()<.5){memcpy(X,bx,sizeof(double)*n);memcpy(Y,by,sizeof(double)*n);E=build(h);warm=true;}
  while(h<0){for(int o=0;o<m;o++){double x,y;do{double s=pow(2,-3*rg.u());x=rint((rg.u()*2-1)*B*s);y=rint((rg.u()*2-1)*B*s);}while(!ok(x,y));put(X,Y,o,x,y);}E=build(h);}
  memcpy(NX,X,sizeof X);memcpy(NY,Y,sizeof Y);
  double Ts=warm?T0:T0*hot,T=Ts;int cnt=0,rb=h;const int od=n&1;const double wp=g==3?3:1,tdiv=g==3?3:1;
  while(1){if((cnt++&511)==0){double t=el();if(t>=re)break;T=Ts*pow(T0*.35/Ts,(t-rs)/(re-rs));}it++;
   int o=rg()%m,p=o*g;double ox=X[p],oy=Y[p],nx,ny,q=rg.u();
   if(q<.55){double s;if(q<loc){int z=rg()%n;if(z==p)continue;s=(fabs(X[z]-ox)+fabs(Y[z]-oy))*pow(2,-7*rg.u());}else s=B*pow(2,-rg.u()*18);double a=rg.u()*6.283185307179586;nx=ox+rint(s*cos(a));ny=oy+rint(s*sin(a));}
   else if(q<.9){int a=rg()%n,b=rg()%n;if(a==b||a/g==o||b/g==o)continue;double dx=X[b]-X[a],dy=Y[b]-Y[a],l2=dx*dx+dy*dy,t=((ox-X[a])*dx+(oy-Y[a])*dy)/l2;
     if(q<.8){double fx=X[a]+t*dx,fy=Y[a]+t*dy,k=-rg.u()*pow(2,-8*rg.u());nx=rint(fx+k*(ox-fx));ny=rint(fy+k*(oy-fy));}
     else{t+=(rg.u()-.5)*.5*pow(2,-4*rg.u());double s=B*pow(2,-4-rg.u()*16);nx=rint(X[a]+t*dx+(rg.u()-.5)*s);ny=rint(Y[a]+t*dy+(rg.u()-.5)*s);}}
   else if(q<.97){int a=rg()%n;if(a/g==o)continue;double s;if(loc>0){int z=rg()%n;if(z==a)continue;s=(fabs(X[z]-X[a])+fabs(Y[z]-Y[a]))*pow(2,-7*rg.u());}else s=B*pow(2,-2-rg.u()*18);nx=X[a]+rint((rg.u()-.5)*s);ny=Y[a]+rint((rg.u()-.5)*s);}
   else{nx=rint((rg.u()*2-1)*B);ny=rint((rg.u()*2-1)*B);}
   if(!ok(nx,ny)||(nx==ox&&ny==oy))continue;
   put(NX,NY,o,nx,ny);
   if(!mkrow(p,nx,ny,NX,NY,J[p],ru,rj,rf,rl)){put(NX,NY,o,ox,oy);continue;}
   double dE=0;int dh2=0;
   for(int j=0;j<n;j++)if(j!=p){int d1=dv(rl[j]),d0=dv(L[p][j]);if(d1!=d0){double f=(g==3&&j/3==o&&!(cen&&j==n-1))?1.5:wp;dE+=f*(wt[d1]-wt[d0]);dh2+=(int)(2*f)*((d1<=od)-(d0<=od));}}
   static int ci[N*N],cj[N*N],cl[N*N];int nc=0;static int f[N],tch[4*N];
   for(int i=0;i<n;i+=g){if(i==p||(cen&&i==n-1))continue;const double*u=U[i];const int*jj=J[i];const uint8_t*fj=F[i];int nt=0;
    for(int r=0;r<g;r++){uint8_t s0,s1;double u0=pa(X[p+r]-X[i],Y[p+r]-Y[i],s0),u1=pa(NX[p+r]-X[i],NY[p+r]-Y[i],s1);
     // side of the moving point relative to the canonical line j: (u > uj) xor s
     double lo=min(u0,u1),hi=max(u0,u1);int a=lower_bound(u,u+n-1,lo)-u,b=a;while(b<n-1&&u[b]<hi)b++;
     auto fl=[&](int k){int j=jj[k];if(j>=p&&j<p+g)return;int s=((u1>u[k])^s1^fj[j])?1:-1;if(f[j]==0)tch[nt++]=j;f[j]+=s;if(f[j]==0){/* keep in list, harmless */}};
     if(s0==s1)for(int k=a;k<b;k++)fl(k);else{for(int k=0;k<a;k++)fl(k);for(int k=b;k<n-1;k++)fl(k);}}
    for(int k=0;k<nt;k++){int j=tch[k];int e=f[j];if(!e)continue;f[j]=0;int l=L[i][j];ci[nc]=i;cj[nc]=j;cl[nc++]=l+e;int d0=dv(l),d1=dv(l+e);int w2=g==1?1:(cen&&j==n-1)?6:3;dE+=.5*w2*(wt[d1]-wt[d0]);dh2+=w2*((d1<=od)-(d0<=od));}}
   if(dE<0&&rg.u()>=exp(dE/(T*tdiv))){put(NX,NY,o,ox,oy);continue;}
   acc++;for(int k=0;k<nc;k++)L[ci[k]][cj[k]]=cl[k];
   for(int i=0;i<n;i+=g){if(i==p||(cen&&i==n-1))continue;double*u=U[i];int*jj=J[i];
    for(int r=0;r<g;r++){int id=p+r,k=0;while(jj[k]!=id)k++;uint8_t s;double x=pa(NX[id]-X[i],NY[id]-Y[i],s);F[i][id]=s;
     while(k>0&&u[k-1]>x){u[k]=u[k-1];jj[k]=jj[k-1];k--;}while(k<n-2&&u[k+1]<x){u[k]=u[k+1];jj[k]=jj[k+1];k++;}u[k]=x;jj[k]=id;}}
   memcpy(U[p],ru,sizeof(double)*(n-1));memcpy(J[p],rj,sizeof(int)*(n-1));memcpy(F[p],rf,n);
   for(int j=0;j<n;j++)if(j!=p){L[p][j]=rl[j];if(g==1)L[j][p]=n-2-rl[j];else if(j/3!=o&&!(cen&&j==n-1)){int b=j%3;L[j-b][p+(3-b)%3]=n-2-rl[j];}}
   put(X,Y,o,nx,ny);h+=dh2/2;E+=dE;if(h>rb)rb=h;
   if(h>best){best=h;memcpy(bx,X,sizeof(double)*n);memcpy(by,Y,sizeof(double)*n);if(h>=smin){string fn=out+"/h"+to_string(n)+"_s"+to_string(g)+"_"+to_string(seed)+".txt";FILE*q=fopen(fn.c_str(),"w");for(int i=0;i<n;i++)fprintf(q,"%lld %lld\n",(ll)X[i],(ll)Y[i]);fclose(q);}}
  }
  fin.push_back(rb);int hh;double e2=build(hh);if(hh!=h||fabs(e2-E)>1e-3){fprintf(stderr,"DRIFT n=%d g=%d %d %d %f %f\n",n,g,hh,h,e2,E);return 1;}}
 printf("n=%d sym=%d sd%llu T=%.2f best=%d it=%.1fM acc=%.2f rounds:",n,g,(ll)seed,T0,best,it/1e6,double(acc)/it);for(size_t i=0;i<fin.size()&&i<14;i++)printf(" %d",fin[i]);puts("");}
