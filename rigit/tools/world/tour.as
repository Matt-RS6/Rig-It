#include "rigit_parts_data.as"
string cfg(int p){ array<string>@ a=PRESET_PARTS[p].split(" "); string s="f"+PRESET_FRAME[p]+"+"; for(uint i=0;i<a.length();i++){ int e=a[i].findFirst("="); if(e<0) continue; string k=a[i].substr(0,e), v=a[i].substr(e+1); if(k.findFirst("pads")==0) continue; s+=k+"+"; if(v!=k) s+=v+"+"; } return s; }
array<vector3> W={ {PTS} }; float t=0,lt=0,gt=0,g0=0; int st=0; BeamClass@ b=null; float vy=0,py=0,amax=0,amin=0,tilt=0,offm=0,vmax=0; bool have=false; array<float> hist; void main(){}
string f(float v){ return formatFloat(v,"",0,2); }
void frameStep(float dt){ t+=dt;
 if(st==0&&t>3){ st=1; vector3 p=W[0]; p.y=game.getGroundHeight(vector3(p.x,p.y+3,p.z))+0.05f; @b=game.spawnRig("rigit_pickup.truck",p,{YAW},cfg(1)); if(@b==null){ game.log("[RigItTest] no truck"); st=9; return; } EngineClass@ e=b.getEngine(); e.setFuel(60); e.startEngine(); b.setParkingBrake(false); game.setPersonPosition(p+vector3(0,8,0)); 
  VehicleAIClass@ ai=b.getVehicleAI(); for(uint i=1;i<W.length();i++){ ai.addWaypoint("w"+i,W[i]); ai.setValueAtWaypoint("w"+i,AI_SPEED,{KMH}); } ai.setValueAtWaypoint("w1",AI_POWER,0.8f); game.pushMessage(MSG_SIM_SEAT_PLAYER_REQUESTED, {{"instance_id", b.getInstanceId()}}); game.log("[RigItTest] start"); lt=t; g0=game.getTime(); return; }
 if(st!=1) return; float g=game.getTime(), d=g-g0; g0=g; if(d<=0.0f) return; gt+=d;
 VehicleAIClass@ ai=b.getVehicleAI(); EngineClass@ en=b.getEngine(); if(st==1&&gt>2.f&&!ai.isActive()&&!have){ en.autoShiftSet(AUTOSWITCH_DRIVE); ai.setActive(true); }
 vector3 a=b.getNodePosition(b.getNodeByName("fr_A3Rd")), c=b.getNodePosition(b.getNodeByName("fr_A3Ld")), e5=b.getNodePosition(b.getNodeByName("fr_A5Rd")); float y=(a.y+c.y+2*e5.y)*0.25f;
 float nv=(y-py)/d; if(gt>4.f){ float ac=(nv-vy)/d; if(d>0.004f){ hist.insertLast(ac); } } vy=nv; py=y; float v=b.getSpeed()*3.6f; if(v>vmax) vmax=v; if(v>25) have=true;
 float roll=abs(atan2(a.y-c.y,0.88f)*57.3f); if(gt>4.f&&roll>tilt) tilt=roll; vector3 m=(a+c)*0.5f; float o=1e9; for(uint i=0;i+1<W.length();i++){ vector3 u=W[i+1]-W[i], q=m-W[i]; u.y=0; q.y=0; float l=u.length(); float s=clampf(u.dotProduct(q)/(l*l),0,1); float dd=(q-u*s).length(); if(dd<o) o=dd; } if(gt>4.f&&o>offm) offm=o;
 if(t-lt>2.0f){ lt=t; string h=""; float hi=-99,lo=99; for(uint i=0;i<hist.length();i++){ if(hist[i]>hi) hi=hist[i]; if(hist[i]<lo) lo=hist[i]; } hist.resize(0); game.log("[RigItTest] "+f(gt)+" s kmh "+f(v)+" gear "+en.getGear()+" y-road "+f(y-game.getGroundHeight(vector3(m.x,m.y+0.5f,m.z)))+" up/down g "+f(hi/9.81f)+" "+f(lo/9.81f)+" roll "+f(roll)+" off line "+f(o)+" at "+f(m.x)+" "+f(m.z)); }
 if(have&&v<4&&gt>8){ st=2; game.log("[RigItTest] END top "+f(vmax)+" worst roll "+f(tilt)+" worst off line "+f(offm)); }
}
float clampf(float v,float a,float b_){ return v<a?a:v>b_?b_:v; }
