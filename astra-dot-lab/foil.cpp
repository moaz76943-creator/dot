// Original analytic ray intersections, units illustrative. x across roll, z feed.
#include <cmath>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
struct V{double x,y,z;
 V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(double a)const{return{x*a,y*a,z*a};}
 double dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V unit()const{return *this*(1/sqrt(dot(*this)));}
 V cross(V b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
const V white{1,1,1},blue{.47,.78,1},gold{1,.49,.13};
double band(double x,double a,double w){double t=(x-a)/w;return exp(-t*t);}
int main(int argc,char**argv){
 if(argc!=7)return 2;
 int shot=atoi(argv[1]),mode=atoi(argv[2]),first=atoi(argv[3]),count=atoi(argv[4]),w=atoi(argv[5]),h=w*16/9,mat=atoi(argv[6]);
 vector<unsigned char> rgb(w*h*3);
 for(int f=first;f<first+count;f++){
 double feed=shot==3?1.0+f*.031:.75+f*.032, R=.66;
 V eye=(shot==0||shot==3)?V{3.9,-.64,5.2}:shot==1?V{5.8,.15,2.6}:V{.25,1.28,6.4};
 if(shot>=4){
   feed=1.18+.027*min(f,59)+.009*max(0,f-59);
   eye=shot==4?V{4.5,-.55,5.6}:V{4.82,3.15,4.15};
 }
 V front=(V{0,0,shot==5?1.29:.93}-eye).unit(),right=front.cross({0,1,0}).unit(),up=right.cross(front);
 #pragma omp parallel for num_threads(4)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){
 double u=(x-w*.5)/w,v=(h*.5-y)/w;
 if(shot>=3){double old=u;u=v*1.15;v=-old*1.15;}
 V ray=(front+right*(u*(shot==5?.60:shot==4?.47:shot==1?.78:shot==3?.50:shot==2?.64:.78))+up*(v*(shot==5?.60:shot==4?.47:shot==1?.78:shot==3?.50:shot==2?.64:.78))).unit();
 double best=100;
 V col=blue*(.014+.12*band(v,.2,.51)+.01*u);
 int id=0;
 for(int sign:{-1,1}){
 double Y=eye.y-sign*(R+.014);
 auto cylinder=[&](double r,double len,int axle){
 double a=1-ray.x*ray.x,b=Y*ray.y+eye.z*ray.z,c=Y*Y+eye.z*eye.z-r*r,D=b*b-a*c;
 if(D<0)return;
 double t=(-b-sqrt(D))/a;V p=eye+ray*t;
 if(t>0&&t<best&&abs(p.x)<len){
 best=t;id=1;
 double theta=atan2(p.y-sign*(R+.014),p.z),q=theta-sign*feed/R;
 double spec=.08+1.6*band(theta,.64,.17)+.52*band(theta,-.55,.3)+.33*band(theta,.06,.06);
 if(mode==0)spec=.24+.13*cos(theta);
 col=(axle?gold:V{.77,.85,.95})*(spec*(.94+.055*sin(p.x*481+2*sin(q*6))));
 if(abs(p.x)>len-.12&&!axle)col=gold*(.45+spec);
 if(!axle&&abs(p.x)>len-.12&&cos(q*8)>.8)col=blue*.035;
 }
 if(abs(ray.x)<1e-9)return;
 t=(len-eye.x)/ray.x;p=eye+ray*t;
 double yy=p.y-sign*(R+.014),rr=hypot(yy,p.z)/r;
 if(t>0&&t<best&&rr<1){
 best=t;id=1;double q=atan2(yy,p.z)-sign*feed/R;
 col=blue*(.09+.48*pow(cos(2*q),8)+.5*band(rr,.94,.014)+.08*cos(rr*105));
 if(rr<.77)col=blue*.038;
 if(rr<.53)col=gold*(.55+.44*cos(q*2));
 if(rr<.27||(abs(rr-.65)<.061&&cos(q*6)>.91))col=blue*.035;
 }
 };
 cylinder(R,1.22,0);cylinder(.19,1.48,1);
 // paired strip, then straight tangent separation. Arc length is conserved.
 for(int branch=0;branch<2;branch++){
 double k=branch&&mode!=4?.36*sign:0,z0=.54;
 double t=(sign*.014+k*(eye.z-z0)-eye.y)/(ray.y-k*ray.z);
 if(t<=0||t>=best)continue;
 V p=eye+ray*t;
 double s=branch?z0+(p.z-z0)*sqrt(1+k*k):p.z;
 if((branch?p.z<z0:p.z>=z0)||s>feed||s< -.56||abs(p.x)>.96)continue;
 id=sign>0?2:3;best=t;
 V n=V{0,1,-k}.unit(),refl=ray-n*(2*n.dot(ray));
 double rough=mat==1?.47:.14;
 double g=refl.x+.42*refl.y+.33*p.x+.21*p.z;
 double L=.16+.09*(1+refl.y)+.12*cos(g*6);
 if(mode!=0)L+=1.65*band(g,-.38,rough)+.95*band(g,.35,.27)+.55*band(g,-.84,.09);
 if(mode!=2)L*=.32+.68*clamp(abs(p.z)*1.55,0.,1.);
 L*=.97+.018*sin(344*p.x+sin((s-feed)*8))+.015*sin((s-feed)*120);
 col=(sign==1?V{.68,.82,1}:V{1,.84,.61})*L+gold*(.23*band(g,.07,.08));
 if(shot>=4){
 // Exterior faces contact a roller. Both interior faces are matte.
 bool external=sign*ray.dot(n)<0;
 id=external?4:5;
 double spread=(external&&mat!=1)?.056:.34;
 double lamp=-.92+1.84*(.5-.5*cos(M_PI*(f<60?f:119-f)/59.));
 double base=.23+.09*abs(ray.dot(n));
 double coord=p.x*.72+refl.x*.28+.18*(p.z-1.6);
 double power=base+.21/spread*band(coord,lamp,spread)+.085/spread*band(coord,lamp-.32,spread*1.3);
 power*=.97+.014*sin(170*p.x+sin((s-feed)*5));
 power*=.38+.62*clamp(abs(p.z)*1.15,0.,1.);
 col=V{.88,.93,1.0}*power;
 }
 if(mat==2)col=blue*.09+col*.2+white*(.5*band(g,.35,.1));
 if(mat==3)col=white*(.68+.2*refl.y+band(g,.35,.06));
 if(abs(p.x)>.947||feed-s<.022)col=white*1.7;
 }
 }
 int i=(y*w+x)*3;
 for(double b:{col.x,col.y,col.z}){
 double l=max(0.,b);double m=mode==3?min(1.,l):l/(.72+l);
 rgb[i++]=mode==5?id:round(255*sqrt(m));
 }
 }
 if(fwrite(rgb.data(),1,rgb.size(),stdout)!=rgb.size())return 3;
 }
}
