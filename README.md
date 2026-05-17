# UAV Surüsü Haberleşme Güvenliği

Pamukkale Üniversitesi — Bilgisayar Mühendisliği Lisans Tezi

APT saldırıları ve anomali tespiti: ROS Noetic + PX4 + ns-3 + Gazebo

**Danışman:** Dr. Ogr. Üyesi Alper Ugur
**Ogrenciler:** Sude Naz Kütük, Saida Temurpulatova

## Calistirma Sirasi

1. ns-3 baslatma (Terminal 1):
   cd ~/catkin_ws/src/ns-allinone-3.37/ns-3.37
   ./ns3 run suru_iha3

2. IP yapilandir (Terminal 2):
   bash kur_suru3.sh

3. Gazebo baslatma (Terminal 3):
   roslaunch px4 multi_uav_mavros_sitl.launch

4. Sürü baslatma (Terminal 4):
   bash suru_baslat3.sh

5. Anomali tespiti (Terminal 5):
   python3 anomali_tespiti_engeli.py

6. APT saldirisi (Terminal 6 - root gerekli):
   sudo python3 apt_saldiri.py

## Sonuclar
- Toplam paket: 18,809
- Anomali sayisi: 56,701
- Tespit orani: %100
- Savunma: AES-256 CCM + HMAC + Anomali Watchdog
