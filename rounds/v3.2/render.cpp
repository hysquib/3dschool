#include <bits/stdc++.h>
#include <sys/mman.h>
#include <fcntl.h>
using namespace std;
struct S {float d,u,v,a,b,c,alpha,col[3];int r,t;};
struct Pixel{float rgb[3]={},w=1;};
int main(int argc,char**argv){
 string path=argv[1],line;
 ifstream in(path);int n=0;
 while(getline(in,line)&&line!="end_header")if(line.find("element vertex")==0)n=stoi(line.substr(15));
 size_t off=in.tellg();assert(n>0&&filesystem::file_size(path)==off+248ULL*n);
 auto P=(float*)((char*)mmap(0,filesystem::file_size(path),PROT_READ,MAP_PRIVATE,open(path.c_str(),O_RDONLY),0)+off);
 int W,H;float fx,fy,cx,cy,C[3],R[9],L[9],cut,limit;
 cin>>W>>H>>fx>>fy>>cx>>cy;for(auto &x:C)cin>>x;for(auto &x:R)cin>>x;for(auto &x:L)cin>>x;cin>>cut>>limit;
 vector<S> V;V.reserve(n/2);
 for(int i=0;i<n;i++){
 auto p=P+62LL*i;
 float X=p[0]-C[0],Y=p[1]-C[1],Z=p[2]-C[2];
 auto dot=[&](float*m){return X*m[0]+Y*m[1]+Z*m[2];};
 float d=dot(R+6);if(d<cut||p[54]<-5.55f)continue;
 float u=dot(R)/d,v=dot(R+3)/d,U=fx*u+cx,B=fy*v+cy;
 if(U < -W*.3||U>W*1.3||B< -H*.4||B>H*1.4)continue;
 float w=p[58],x=p[59],y=p[60],z=p[61],l=2/(w*w+x*x+y*y+z*z);
 float Q[]={1-l*(y*y+z*z),l*(x*y-w*z),l*(x*z+w*y),l*(x*y+w*z),1-l*(x*x+z*z),l*(y*z-w*x),l*(x*z-w*y),l*(y*z+w*x),1-l*(x*x+y*y)};
 float a=.3,b=0,c=.3;
 for(int j=0;j<3;j++){
 float s=expf(p[55+j])/d;
 auto q=[&](int k){return s*(R[k]*Q[j]+R[k+1]*Q[3+j]+R[k+2]*Q[6+j]);};
 float h=q(6),m=fx*(q(0)-u*h),t=fy*(q(3)-v*h);
 a+=m*m;b+=m*t;c+=t*t;
 }
 float det=a*c-b*b,alpha=1/(1+expf(-p[54]));
 if(!(det>0)||sqrt(max(a,c))>limit)continue;
 float k=2*logf(255*alpha);int r=ceil(sqrtf(k*a)),t=ceil(sqrtf(k*c));
 if(U+r<0||U-r>=W||B+t<0||B-t>=H)continue;
 S g={d,U-.5f,B-.5f,c/det,-b/det,a/det,alpha,{},r,t};
 float inv=1/sqrtf(X*X+Y*Y+Z*Z);x=dot(L)*inv;y=dot(L+3)*inv;z=dot(L+6)*inv;
 float sh[]={-.488603f*y,.488603f*z,-.488603f*x,1.092548f*x*y,-1.092548f*y*z,.315392f*(3*z*z-1),-1.092548f*x*z,.546274f*(x*x-y*y),-.590044f*y*(3*x*x-y*y),2.890611f*x*y*z,-.457046f*y*(5*z*z-1),.373176f*z*(5*z*z-3),-.457046f*x*(5*z*z-1),1.445306f*z*(x*x-y*y),-.590044f*x*(x*x-3*y*y)};
 for(int j=0;j<3;j++){float val=.5f+.282095f*p[6+j];for(int h=0;h<15;h++)val+=sh[h]*p[9+j*15+h];g.col[j]=max(0.f,val);}
 V.push_back(g);
 }
 sort(V.begin(),V.end(),[](auto &a,auto &b){return a.d<b.d;});
 vector<Pixel> canvas(W*H);
 #pragma omp parallel for schedule(dynamic)
 for(int strip=0;strip<H;strip+=48){
 for(auto &g:V){
 int ymin=max(strip,int(g.v)-g.t),ymax=min({H-1,strip+47,int(g.v)+g.t});if(ymax<ymin)continue;
 for(int j=ymin;j<=ymax;j++){
 float dy=j-g.v;
 for(int i=max(0,int(g.u)-g.r);i<=min(W-1,int(g.u)+g.r);i++){
 auto &p=canvas[j*W+i];if(p.w<.0001)continue;
 float dx=i-g.u,q=g.a*dx*dx+2*g.b*dx*dy+g.c*dy*dy;
 if(q>11.1)continue;
 float alpha=min(.99f,g.alpha*expf(-q*.5f));if(alpha<1.f/255)continue;
 for(int k=0;k<3;k++)p.rgb[k]+=p.w*alpha*g.col[k];
 p.w*=1-alpha;
 }} }}
 ofstream out(argv[2],ios::binary);out<<"P6\n"<<W<<" "<<H<<"\n255\n";
 for(auto &p:canvas)for(int j=0;j<3;j++)out.put(char(clamp(int(p.rgb[j]*255+p.w*(186+19*j)+.5),0,255)));
 cerr<<V.size()<<" visible\n";
}
