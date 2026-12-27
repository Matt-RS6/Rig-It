for p in $(pgrep -f "/tmp/h.ks|/tmp/g.ks") $(pgrep -x RigIt) $(pgrep -f "Xvfb :[89] "); do kill -9 $p 2>/dev/null; done; sleep 2
