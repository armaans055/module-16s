#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <string>
#include <vector>
using namespace std;
constexpr int R=8,W=121*R,H=91*R,A=W*H,N=3*A;
struct Pad {int net; double x,y,a,b; bool hole; string ref;};
struct State {int f,g,p; bool operator<(const State &s)const{return f==s.f?g<s.g:f>s.f;}};
vector<Pad> pads;
int obs[N],holes[A],distances[N],prevs[N],target[N],steps[N];
vector<int> touched,tree;
map<int,string> names;
map<int,vector<Pad>> groups;
ofstream out("master_paths.txt");
int xx(int p){return p%W;}
int yy(int p){return p%A/W;}
int point(Pad p){return round(p.x*R)+W*round(p.y*R);}
bool iso(int n){return names[n].rfind("ISO",0)==0||names[n].rfind("SHUNT",0)==0||names[n]=="IN_P"||names[n]=="IN_N";}
bool isolated(int x,int y,int n){
 if(names[n]=="J3_IP"||names[n]=="J3_IM")return x>19*R||y>13*R;
 if(x<21*R&&y<18*R)return true;
 if(iso(n))return x>22*R||y<46*R;
 return x<28*R&&y>40*R;
}
void mark(int &a,int n){a=(a==0||a==n)?n:-1;}
void obstacle(double x,double y,double a,double b,int layer,int n,double radius,bool pad=false,bool via=false){
 double space=radius+.162+.075;
 double drill=radius+.162+.3;
 for(int j=max(0,int((y-b-drill)*R));j<=min(H-1,int((y+b+drill)*R));j++)
 for(int i=max(0,int((x-a-drill)*R));i<=min(W-1,int((x+a+drill)*R));i++){
 double dx=max(0.,abs(double(i)/R-x)-a),dy=max(0.,abs(double(j)/R-y)-b),ds=dx*dx+dy*dy;
 int p=j*W+i;
 if(ds<space*space)for(int l=0;l<3;l++)if(layer==l||layer<0)mark(obs[p+l*A],n);
 if(ds<drill*drill)mark(holes[p],pad||via?-1:n);
 }
}
bool freefor(int v,int n){return v==0||v==n;}
int metric(int a,int b){int dx=abs(xx(a)-xx(b)),dy=abs(yy(a)-yy(b));return 10*max(dx,dy)+4*min(dx,dy);}
void addtree(int p){if(!target[p]){tree.push_back(p);target[p]=1;}}
bool route(Pad pad,int n,bool ground,double width){
 priority_queue<State> q;
 int start=point(pad);
 auto push=[&](int p,int g,int from){
 if(distances[p]&&distances[p]<=g)return;
 if(!distances[p])touched.push_back(p);
 distances[p]=g;prevs[p]=from;
 int h=ground?0:metric(p,start)+(p>=A&&!pad.hole?180:0);
 q.push({g+h,g,p});
 };
 if(ground)push(start,1,-1);
 else for(int p:tree)push(p,1,-1);
 int end=-1;
 while(!q.empty()){
 auto [f,g,p]=q.top();q.pop();if(distances[p]!=g)continue;
 int x=xx(p),y=yy(p),l=p/A;
 if((ground&&freefor(holes[p%A],n))||(!ground&&p%A==start&&(l==0||pad.hole))){end=p;break;}
 for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
 int t=p+d,i=xx(t),j=yy(t);
 if(i<6||i>120*R-6||j<6||j>90*R-6||isolated(i,j,n)||!freefor(obs[t],n))continue;
 if(width>.15&&(!freefor(obs[t+1],n)||!freefor(obs[t-1],n)||!freefor(obs[t+W],n)||!freefor(obs[t-W],n)))continue;
 int bend=prevs[p]<0||p-prevs[p]==d?0:25;
 push(t,g+(abs(d)==W||abs(d)==1?10:14)+bend+(l==2?2:0),p);
 }
 if(!ground&&freefor(holes[p%A],n))for(int k=0;k<3;k++)if(k!=l)push(p%A+k*A,g+190,p);
 }
 for(int p:touched)distances[p]=0;
 touched.clear();
 if(end<0){cerr<<"failed "<<names[n]<<" "<<pad.ref<<" "<<pad.x<<" "<<pad.y<<endl;return false;}
 auto via=[&](int p){
 out<<n<<" -1 "<<xx(p)<<" "<<yy(p)<<" 0 0 0\n";
 obstacle(xx(p)/8.,yy(p)/8.,0,0,-1,n,.3,false,true);
 for(int k=0;k<3;k++)addtree(p%A+A*k);
 };
 if(ground)via(end);
 int s=end;
 for(int p=end;p!=-1;p=prevs[p]){
 addtree(p);
 int t=prevs[p];

 obstacle(xx(p)/8.,yy(p)/8.,0,0,p/A,n,width/2);
 if(t<0||p/A!=t/A||(p!=s&&p-prevs[p]!=s-prevs[s])){
 if(s!=p)out<<n<<" "<<p/A<<" "<<xx(s)<<" "<<yy(s)<<" "<<xx(p)<<" "<<yy(p)<<" "<<width<<"\n";
 s=p;
 }
 if(t>=0&&p/A!=t/A){via(p);s=t;}
 }
 return true;
}
int main(){
 ifstream f("master_pads.txt");
 Pad p;string name;
 while(f>>p.net>>name>>p.x>>p.y>>p.a>>p.b>>p.hole>>p.ref){
 names[p.net]=name;
 obstacle(p.x,p.y,p.a,p.b,p.hole?-1:0,p.net,0,true);
 if(p.ref=="U1")obstacle(p.x,p.y,p.a+(p.a>.5?.75:0),p.b+(p.b>.5?.75:0),0,p.net,0,true);
 if(p.ref=="U1"&&p.x<52&&p.y>=41.25&&p.y<=44.75){
 int idx=round((p.y-41.25)*2);
 double vx=idx%2?53.5:49.125;
 out<<p.net<<" 0 "<<round(p.x*8)<<" "<<p.y*8<<" "<<vx*8<<" "<<p.y*8<<" 0.15\n";
 out<<p.net<<" -1 "<<vx*8<<" "<<p.y*8<<" 0 0 0\n";
 obstacle((p.x+vx)/2,p.y,abs(vx-p.x)/2,0,0,p.net,.075);
 obstacle(vx,p.y,0,0,-1,p.net,.3,false,true);
 p.x=vx;p.hole=true;
 }
 if(p.ref=="U1"&&p.y>47&&p.x>=53.25&&p.x<=55.25){
 int idx=round((p.x-53.25)*2);
 double vy=idx%2?45.5:49.875;
 out<<p.net<<" 0 "<<p.x*8<<" "<<round(p.y*8)<<" "<<p.x*8<<" "<<vy*8<<" 0.15\n";
 out<<p.net<<" -1 "<<p.x*8<<" "<<vy*8<<" 0 0 0\n";
 obstacle(p.x,(p.y+vy)/2,0,abs(vy-p.y)/2,0,p.net,.075);
 obstacle(p.x,vy,0,0,-1,p.net,.3,false,true);
 p.y=vy;p.hole=true;
 }
 if(p.net>0)groups[p.net].push_back(p);
 }
 vector<int> order;
 for(auto &[n,v]:groups)order.push_back(n);
 auto score=[](int n){
 auto &s=names[n];
 if(s=="GND")return -100;
 if(s=="3V3")return -90;
 if(s=="FUSED12"||s=="COIL12"||s=="VIN12"||s.find("_LO")!=string::npos)return -80;
 if(s=="MISO")return -40;
 if(s=="5V")return -70;
 if(s=="CAN_H"||s=="CAN_L")return -60;
 if(s=="IP"||s=="IM")return -50;
 return int(groups[n].size());
 };
 stable_sort(order.begin(),order.end(),[&](int a,int b){return score(a)<score(b);});
 int failed=0;
 for(int n:order){
 for(int p:tree)target[p]=0;
 tree.clear();
 auto v=groups[n];
 if(names[n]=="GND"){
 for(Pad p:v)if(!p.hole&&!route(p,n,true,.15))failed++;
 continue;
 }
 auto seed=v.front();
 for(int l=0;l<(seed.hole?3:1);l++)addtree(point(seed)+l*A);
 v.erase(v.begin());
 while(!v.empty()){
 int best=1e9,index=0;
 for(int i=0;i<int(v.size());i++)for(int t:tree){
 int cost=metric(t,point(v[i]));
 if(cost<best){best=cost;index=i;}
 }
 auto dest=v[index];
 double width=score(n)==-80?.32:.15;
 if(!route(dest,n,false,width))failed++;
 if(dest.hole)for(int l=0;l<3;l++)addtree(point(dest)+l*A);
 v.erase(v.begin()+index);
 }
 }
 return failed;
}






