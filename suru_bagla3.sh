#!/bin/bash
echo "Drone'lar ns-3 siber otobanına bağlanıyor..."
# uav0 -> tap-d1 (10.1.1.1)
rosrun mavros mavcmd -n /uav0/mavros long 245 1 14555 0 0 168430081 0 0
# uav1 -> tap-d2 (10.1.1.2)
rosrun mavros mavcmd -n /uav1/mavros long 245 1 14556 0 0 168430082 0 0
# uav2 -> tap-d3 (10.1.1.3)
rosrun mavros mavcmd -n /uav2/mavros long 245 1 14557 0 0 168430083 0 0
echo "İşlem tamam! tcpdump ile tap-d1'i kontrol edebilirsin."
