#!/bin/bash
# ================================================================
# SURU_BASLAT3.sh — GÜVENLİ EVE DÖNÜŞ (RTL) DESTEKLİ VERSİYON
# ================================================================
source /opt/ros/noetic/setup.bash

# --- KONTROL: ns-3 hazır mı? ---
if ! ip link show tap-d1 &>/dev/null; then
    echo "[HATA] tap-d1 bulunamadi! Once ns-3 simülasyonunu baslatmalisin."
    exit 1
fi

echo "============================================="
echo "  NS-3 ENTEGRELI SURU SISTEMI BASLATIYOR"
echo "============================================="

# Haberleşme Değişkenleri
export ROS_MASTER_URI=http://10.1.1.1:11311
export ROS_IP=10.1.1.1

# --- 1. ROS MASTER ---
if rostopic list &>/dev/null; then
    echo "[BİLGİ] ROS Master zaten calisiyor."
else
    echo "[1/4] ROS Master baslatiliyor..."
    roscore &
    sleep 5
fi

# --- 2. LİDER (UAV0) ---
echo "[2/4] Lider (UAV0) baslatiliyor..."
ROS_MASTER_URI=http://10.1.1.1:11311 ROS_IP=10.1.1.1 \
python3 /root/PX4-Autopilot/leader.py > /tmp/leader.log 2>&1 &
LEADER_PID=$!

# Liderin havaya kalkması için güvenli bekleme
echo "[BEKLİYOR] Liderin hazır olması bekleniyor (15 saniye)..."
sleep 15

# --- 3. TAKİPÇİ 1 (UAV1) ---
echo "[3/4] Takipci 1 (UAV1) baslatiliyor..."
ROS_MASTER_URI=http://10.1.1.1:11311 ROS_IP=10.1.1.2 \
python3 /root/PX4-Autopilot/follower.py 1 2.0 > /tmp/uav1.log 2>&1 &
UAV1_PID=$!
sleep 5

# --- 4. TAKİPÇİ 2 (UAV2) ---
echo "[4/4] Takipci 2 (UAV2) baslatiliyor..."
ROS_MASTER_URI=http://10.1.1.1:11311 ROS_IP=10.1.1.3 \
python3 /root/PX4-Autopilot/follower.py 2 -2.0 > /tmp/uav2.log 2>&1 &
UAV2_PID=$!

echo ""
echo "============================================="
echo "  TÜM SÜRÜ HAVADA — SİSTEM AKTİF"
echo "  DURDURMAK İÇİN CTRL+C BASIN (RTL TETİKLENİR)"
echo "============================================="

# --- GÜVENLİ KAPATMA FONKSİYONU ---
stop_swarm() {
    echo -e "\n\n[KAPATMA] Sinyal alindi! Dronelar eve donuyor (RTL)..."
    
    # Tüm dronelara sırasıyla RTL komutu gönder
    for uav in uav0 uav1 uav2; do
        echo "[RTL] $uav geri donus moduna aliniyor..."
        rosservice call /$uav/mavros/set_mode "custom_mode: 'AUTO.RTL'" > /dev/null 2>&1 &
    done

    # Droneların modu alması için kısa bir süre bekle
    sleep 3
    
    # Python süreçlerini sonlandır
    kill $LEADER_PID $UAV1_PID $UAV2_PID 2>/dev/null
    echo "[TAMAM] Süreçler kapatildi. Dronelar otonom olarak inis yapacak."
    exit 0
}

# Ctrl+C (SIGINT) yakalandığında stop_swarm fonksiyonunu çalıştır
trap stop_swarm INT

wait
