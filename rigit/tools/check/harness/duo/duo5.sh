# inside: unshare -n. duo5.sh : host :8 and guest :9, EACH from env. No network but loopback
python3 /tmp/door/up.py; cd /home/claude/ror; ./mk2.sh hour=11 way=-1_0_-1 money=9000 $MK >/dev/null; export HOOK="$1" HOOK2="${HK2:-;}" DEFS="$(tr '\n' ' ' < /tmp/defs.txt) int DBG = 0, wI = -1; vector3 tA, tW; float acc_ = 0.f, sLo = 0.f, sHi = 0.f; int nJ = 0; bool doorJ = false; vector3 loJ, hiJ, wasJ;" ; ./pak.sh >/dev/null; rm -f /tmp/coop.code
echo 'waitlog "RigIt. map" 200; foc; w 3000' > /tmp/h.ks; echo 'waitlog "RigIt. map" 400; foc; w 3000' > /tmp/g.ks
WSN=8 SMALL=${SM:-3} SIGHT=300 RIGIT_COOP=host setsid nohup ./play.sh rigit_world.terrn2 /tmp/h.ks </dev/null >/tmp/h.log 2>&1 &
for i in $(seq 1 100); do [ -s /tmp/coop.code ] && break; sleep 2; done; echo "code $(cat /tmp/coop.code)"
WSN=9 SMALL=${SM:-3} SIGHT=300 RIGIT_COOP=/tmp/coop.code setsid nohup ./play2.sh menu /tmp/g.ks </dev/null >/tmp/g.log 2>&1 &
for i in $(seq 1 120); do grep -aqs "RigIt\] map" /home/claude/rigit-home2/.rigit/logs/RoR.log && break; sleep 2; done; sleep 6
echo up; touch /tmp/duo.up
