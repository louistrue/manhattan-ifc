#include <cmath>
#include <algorithm>
#include <vector>
using namespace std;
struct P {double x,y,z;double axis(int a)const{return a==0?x:a==1?y:x-y;}};
static vector<P> result;
static void cut(const P* ring,int n,int axis){
 if(n<3)return;
 if(axis==3){for(int k=2;k<n;k++){result.push_back(ring[0]);result.push_back(ring[k-1]);result.push_back(ring[k]);}return;}
 double lo=1e9,hi=-1e9;
 for(int i=0;i<n;i++){double f=ring[i].axis(axis);lo=min(lo,f);hi=max(hi,f);}
 double line=60*round((lo+hi)/120.);
 if(line<=lo+.00001||line>=hi-.00001){cut(ring,n,axis+1);return;}
 P left[24],right[24];int l=0,r=0;
 for(int i=0;i<n;i++){
  P a=ring[i],b=ring[(i+1)%n];double p=a.axis(axis)-line,q=b.axis(axis)-line;
  if(p<=0)left[l++]=a;
  if(p>=0)right[r++]=a;
  if(p*q<0){double u=p/(p-q);P c{a.x+u*(b.x-a.x),a.y+u*(b.y-a.y),a.z+u*(b.z-a.z)};left[l++]=c;right[r++]=c;}
 }
 cut(left,l,axis);cut(right,r,axis);
}
extern "C" size_t split(P* data,int count,P** dest){
 result.clear();
 for(int i=0;i<count;i++)cut(data+i*3,3,0);
 *dest=result.data();return result.size();
}
