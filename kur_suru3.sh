#!/bin/bash
# 3 Dronlu Sürü Ağı İçin IP Yapılandırması

# Drone'lar
ip addr add 10.1.1.1/24 dev tap-d1 2>/dev/null && ip link set tap-d1 up
ip addr add 10.1.1.2/24 dev tap-d2 2>/dev/null && ip link set tap-d2 up
ip addr add 10.1.1.3/24 dev tap-d3 2>/dev/null && ip link set tap-d3 up

# Yer İstasyonu
ip addr add 10.1.1.100/24 dev tap-gcs 2>/dev/null && ip link set tap-gcs up

# Geçiş İzinleri
chmod 777 /dev/net/tun
echo 1 > /proc/sys/net/ipv4/ip_forward

echo "--- 3 DRONLU SIBER AG YAPILANDIRILDI ---"
