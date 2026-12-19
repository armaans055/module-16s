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
constexpr int R=8,W=201*R,H=141*R,A=W*H,N=3*A;
struct Pad {int net; double x,y,a,b; bool hole; string ref;};
struct State {int f,g,p; bool operator<(const State &s)const{return f==s.f?g<s.g:f>s.f;}};
vector<Pad> pads;
int obs[N],holes[A],distances[N],prevs[N],target[N],steps[N];
vector<int> touched,tree;
struct Range{int low=9999,high=-9999;};
Range bounds[1024],safe[3*A];
void include(Range &r,int n){
 if(n<=0)return;
 r.low=min(r.low,bounds[n].low);
 r.high=max(r.high,bounds[n].high);
}
bool ok(int i,int n){
 if(i>=3*A)return true;
 return safe[i].high-bounds[n].low<=300&&bounds[n].high-safe[i].low<=300;
}

map<int,string> names;
map<int,vector<Pad>> groups;
ofstream out; int run;
int xx(int p){return p%W;}
int yy(int p){return p%A/W;}
int point(Pad p){return round(p.x*R)+W*round(p.y*R);}
bool isolated(int x,int y,int n){
 if(names[n].rfind("LINK_",0)==0)return x>18*R||y<109*R;
 return x<22*R&&y>105*R;
}
void mark(int &a,int n){a=(a==0||a==n)?n:-1;}
void obstacle(double x,double y,double a,double b,int layer,int n,double radius,bool pad=false,bool via=false){
 double margin=(names[n].find("PWR")!=string::npos||names[n]=="VBAT_STACK"||names[n].find("ISOSPI")!=string::npos)?.215:.162; double space=radius+margin+.075;
 double drill=radius+margin+.3; double ext=radius+.955;
 for(int j=max(0,int((y-b-ext)*R));j<=min(H-1,int((y+b+ext)*R));j++)
 for(int i=max(0,int((x-a-ext)*R));i<=min(W-1,int((x+a+ext)*R));i++){
 double dx=max(0.,abs(double(i)/R-x)-a),dy=max(0.,abs(double(j)/R-y)-b),ds=dx*dx+dy*dy;
 int p=j*W+i;
 if(layer!=2&&ds<ext*ext){
 include(safe[p+2*A],n);
 if(ds<(ext-.225)*(ext-.225)){
 if(layer<=0)include(safe[p],n);
 if(layer<0||layer==1)include(safe[p+A],n);
 }
 }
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
 if((ground&&freefor(holes[p%A],n)&&ok(p%A+2*A,n)&&!(names[n]=="VBAT_STACK"&&xx(p)>165*R&&yy(p)>105*R))||(!ground&&p%A==start&&(l==0||pad.hole))){end=p;break;}
 for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
 int t=p+d,i=xx(t),j=yy(t);
 if(i<6||i>200*R-6||j<6||j>140*R-6||(l!=2&&!ok(t,n))||isolated(i,j,n)||!freefor(obs[t],n))continue;
 if(width>.15&&(!freefor(obs[t+1],n)||!freefor(obs[t-1],n)||!freefor(obs[t+W],n)||!freefor(obs[t-W],n)))continue;
 int bend=prevs[p]<0||p-prevs[p]==d?0:25;
 push(t,g+(abs(d)==W||abs(d)==1?10:14)+bend+(l==2?4:0),p);
 }
 if(!ground&&freefor(holes[p%A],n)&&ok(p%A+2*A,n))for(int k=0;k<3;k++)if(k!=l)push(p%A+k*A,g+190,p);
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
int main(int argc,char**argv){run=argc>1?atoi(argv[1]):0;out.open(argc>2?argv[2]:"monitor_paths.txt");
 ifstream vr("potential.txt");int id;double lo,hi;
 while(vr>>id>>lo>>hi)bounds[id]={int(round(lo*10)),int(round(hi*10))};
 ifstream f("monitor_pads.txt");
 Pad p;string name;
 while(f>>p.net>>name>>p.x>>p.y>>p.a>>p.b>>p.hole>>p.ref){
 names[p.net]=name;
 double rad;
 int layer,action;
 f>>layer>>rad>>action;
 if(p.ref.find("FID")==0){p.a+=.5;p.b+=.5;}
 obstacle(p.x,p.y,p.a,p.b,layer,p.net,rad,rad==0,layer==-1);
 if(action==0)continue; if(p.ref=="U17"&&p.a>2){for(int dx:{-12,12})for(int dy:{-12,12}){out<<p.net<<" -1 "<<640+dx<<" "<<1032+dy<<" 0 0 0\n";obstacle((640+dx)/8.,(1032+dy)/8.,0,0,-1,p.net,.3,false,true);}continue;}
 if(p.ref=="U17"&&p.net>0&&p.a*p.b<2&&(p.y>134||name=="VREF2"||p.x>85||p.x<75&&p.y>128)){
 double vx=p.x,vy=p.y;
 if(p.y>134)vy=136.25-3.375*(int(round((p.x-76.25)*2))%2);
 else if(name=="VREF2")vy=125.125; else vx=(p.x<75?72.75:87.25)+(p.x<75?3.25:(p.y>132||p.y<125.5?-3.0:-3.375))*((int(round((p.y-125.25)*2))+(p.x>85))%2);
 out<<p.net<<" 0 "<<round(p.x*8)<<" "<<round(p.y*8)<<" "<<vx*8<<" "<<vy*8<<" 0.15\n";
 out<<p.net<<" -1 "<<vx*8<<" "<<vy*8<<" 0 0 0\n";
 obstacle((p.x+vx)/2,(p.y+vy)/2,abs(vx-p.x)/2,abs(vy-p.y)/2,0,p.net,.075);
 obstacle(vx,vy,0,0,-1,p.net,.3,false,true);
 p.x=vx;p.y=vy;p.hole=true;
 }
 if(p.net>0)groups[p.net].push_back(p);
 }
 vector<int> order;
 for(auto &[n,v]:groups)order.push_back(n);
 auto score=[](int n){
 auto &s=names[n];
 if(s=="GND_STACK")return -100; if(s=="VBAT_STACK")return -95;
 if(s.find("LINK_")==0)return -99;
 if(s.find("ISOSPI")==0)return -98;
 if(s.find("KELVIN")!=string::npos)return run%3==1?25:18;
 if(s.find("_BAL_EN")!=string::npos)return 20;
 if(run&&s.find("GPIO")==0)return int((run*137+stoi(s.substr(4))*31+run*stoi(s.substr(4))*113)%30)-10; if(s.find("GPIO")!=string::npos)return 15;
 if(s.find("SENSE")!=string::npos)return 10;
 return int(groups[n].size());
 };
 stable_sort(order.begin(),order.end(),[&](int a,int b){return score(a)<score(b);});
 int failed=0;
 for(int n:order){
 for(int p:tree)target[p]=0;
 tree.clear();
 auto v=groups[n];
 if(score(n)==-100){
 for(Pad p:v)if(!p.hole&&!route(p,n,true,.15))failed++;
 continue;
 }
 auto seed=v.front();
 for(int l=(seed.hole&&seed.ref=="U17"?1:0);l<(seed.hole?3:1);l++)addtree(point(seed)+l*A);
 v.erase(v.begin());
 while(!v.empty()){
 int best=1e9,index=0;
 for(int i=0;i<int(v.size());i++)for(int t:tree){
 int cost=metric(t,point(v[i]));
 if(cost<best){best=cost;index=i;}
 }
 auto dest=v[index];
 double width=.15;
 if(!route(dest,n,false,width))failed++;
 if(dest.hole)for(int l=0;l<3;l++)addtree(point(dest)+l*A);
 v.erase(v.begin()+index);
 }
 }
 return failed;
}












