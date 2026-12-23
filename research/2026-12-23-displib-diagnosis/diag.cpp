#include <cstdio>
#include <fstream>
#include <sstream>
#include <cstdlib>
#include "lns.hpp"
#include "schedule.hpp"
std::vector<Plan> rd(const char*f){std::ifstream in(f);std::string l;std::vector<Plan>r;while(std::getline(in,l)){std::istringstream s(l);int n;s>>n;Plan p(n);for(auto&x:p)s>>x.op>>x.start;r.push_back(p);}return r;}
int main(int c,char**v){ // case plan mode(exact|lns) seconds group
  Problem p=load_problem(v[1]);auto pl=rd(v[2]);std::string m=v[3];Random rnd(1);
  if(m=="exact"){Occupancy o(p,60,1,true);for(size_t i=0;i<pl.size();++i)o.insert(i,pl[i]);std::printf("clashes %zu ",o.clashes().size());
    Occupancy h(p,60,1,false);for(size_t i=0;i<pl.size();++i)h.insert(i,pl[i]);RouteSearch s(p,h);int worse=0,better=0;long long gain=0;
    for(size_t i=0;i<pl.size();++i){h.erase(i,pl[i]);Plan q=s.find(i,true,1);int d=q.empty()?99999:q.back().start-pl[i].back().start;worse+=d>0;better+=d<0;if(d<0)gain-=d;h.insert(i,pl[i]);}
    std::printf("replan one train: worse %d better %d gain %lld\n",worse,better,gain);return 0;}
  Occupancy e(p,60,1,false);RouteSearch a(p,e);for(size_t i=0;i<pl.size();++i)p.trains[i].solo_exit=a.find(i,true,0).back().start;
  long long b=score(p,pl);Deadline k;LnsStats st;double sec=atof(v[4]);Lns l(p,pl,rnd);l.run(atoi(v[5]),k,sec,sec,st);tighten(p,pl);
  std::printf("group %s: %lld -> %lld it %lld acc %lld\n",v[5],b,score(p,pl),st.iterations,st.accepted);}
