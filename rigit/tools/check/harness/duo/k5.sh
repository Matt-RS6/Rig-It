K=/tmp/key.sh; case $1 in ride) $K g Return 0.4;; start) $K h v; sleep 1; $K h f 5; sleep 1; for i in 1 2 3; do $K h Shift_L 0.3; sleep .5; done;; esac
