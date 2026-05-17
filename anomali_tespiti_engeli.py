#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import PoseStamped
from mavros_msgs.srv import SetMode
import time, collections, os

TOPIC_POSE = "/swarm/leader_pose"
takipciler = ["uav1", "uav2"]

class AktifSavunmaMotoru:
    def __init__(self):
        self.mesaj_zamanlari = collections.deque(maxlen=50)
        self.son_konum = None
        self.savunma_aktif = False
        self.t0 = time.time()

        # Replay tespiti için ardışık timestamp takibi
        self.son_msg_ts = None
        self.son_gercek_zaman = None

        self.tespitler = {"FLOOD": 0, "REPLAY": 0, "MANIPULASYON": 0}

        # Eşik Değerleri
        self.HZ_ESIK = 18.0          # 5x normal (10Hz) — false positive azaltır
        self.SAPMA_ESIK = 3.5
        self.REPLAY_ORAN_ESIK = 0.1 # Timestamp neredeyse hiç ilerlemediyse replay

    def log(self, seviye, mesaj):
        gecen = time.time() - self.t0
        sembol = {"INFO": "ℹ️", "WARN": "⚠️", "ALARM": "🚨", "SECURE": "🛡️"}
        print(f"[{gecen:6.1f}s] {sembol.get(seviye,'?')} [{seviye}] {mesaj}")

    def guvenli_moda_gec(self, neden):
        self.tespitler[neden] += 1

        if not self.savunma_aktif:
            self.savunma_aktif = True
            self.log("ALARM", f"İLK SALDIRI TESPİT EDİLDİ: {neden}")
            for uav in takipciler:
                try:
                    service_name = f'/{uav}/mavros/set_mode'
                    rospy.wait_for_service(service_name, timeout=0.5)
                    set_mode_srv = rospy.ServiceProxy(service_name, SetMode)
                    set_mode_srv(custom_mode='AUTO.RTL')
                    self.log("SECURE", f"✅ {uav.upper()} GÜVENLİ MODA (LOITER) ALINDI.")
                except Exception as e:
                    self.log("WARN", f"❌ {uav} mod değiştirme başarısız: {e}")

    def analiz_et(self, msg):
        simdi = time.time()
        curr_x = msg.pose.position.x
        curr_z = msg.pose.position.z
        msg_ts = msg.header.stamp.secs + msg.header.stamp.nsecs * 1e-9

        # --- 1. FREKANS ANALİZİ (FLOOD TESPİTİ) ---
        self.mesaj_zamanlari.append(simdi)
        if len(self.mesaj_zamanlari) >= 10:
            dt = self.mesaj_zamanlari[-1] - self.mesaj_zamanlari[-10]
            hz = 9.0 / dt if dt > 0 else 0
            if hz > self.HZ_ESIK:
                if self.tespitler["FLOOD"] % 50 == 0:
                    self.log("ALARM", f"FLOOD TESPİTİ! Frekans: {hz:.1f}Hz (Eşik: {self.HZ_ESIK}Hz)")
                self.guvenli_moda_gec("FLOOD")

        # --- 2. REPLAY TESPİTİ (Ardışık timestamp oranı) ---
        # Mutlak fark yerine: gerçek geçen süreye göre timestamp ne kadar ilerledi?
        # Replay saldırısında eski paket tekrar gönderilir → timestamp ilerlemez
        if self.son_msg_ts is not None and self.son_gercek_zaman is not None and msg_ts > 0:
            ts_delta = msg_ts - self.son_msg_ts          # Timestamp ne kadar ilerledi
            real_delta = simdi - self.son_gercek_zaman   # Gerçek zaman ne kadar geçti

            if real_delta > 0.05:  # En az 50ms geçmişse değerlendir (gürültüyü engelle)
                oran = ts_delta / real_delta if real_delta > 0 else 1.0

                # Oran çok küçükse: gerçek zaman geçiyor ama timestamp aynı kalmış = replay
                if oran < self.REPLAY_ORAN_ESIK and ts_delta >= 0:
                    if self.tespitler["REPLAY"] % 50 == 0:
                        self.log("ALARM", f"REPLAY TESPİTİ! TS oran: {oran:.4f} (Eşik: {self.REPLAY_ORAN_ESIK})")
                    self.guvenli_moda_gec("REPLAY")

                # Timestamp geriye gidiyorsa kesin replay/manipülasyon
                elif ts_delta < -0.1:
                    if self.tespitler["REPLAY"] % 50 == 0:
                        self.log("ALARM", f"REPLAY TESPİTİ! Timestamp geriye gitti: {ts_delta:.3f}s")
                    self.guvenli_moda_gec("REPLAY")

        self.son_msg_ts = msg_ts
        self.son_gercek_zaman = simdi

        # --- 3. KİNEMATİK ANALİZ (MITM / DATA TAMPER) ---
        if self.son_konum is not None:
            dist = ((curr_x - self.son_konum[0])**2 + (curr_z - self.son_konum[1])**2)**0.5
            if dist > self.SAPMA_ESIK:
                self.log("ALARM", f"MANİPÜLASYON TESPİTİ! Ani sıçrama: {dist:.2f}m (Eşik: {self.SAPMA_ESIK}m)")
                self.guvenli_moda_gec("MANIPULASYON")

        self.son_konum = (curr_x, curr_z)

def main():
    os.environ['ROS_MASTER_URI'] = 'http://10.1.1.1:11311'
    os.environ['ROS_IP'] = '10.1.1.1'
    rospy.init_node("aktif_savunma_motoru_v3", anonymous=True)
    motor = AktifSavunmaMotoru()
    motor.log("INFO", "Aktif Savunma v3 Başlatıldı. Sürü Formasyonu Korunuyor...")
    motor.log("INFO", f"Eşikler → Frekans: {motor.HZ_ESIK}Hz | Sapma: {motor.SAPMA_ESIK}m | Replay oran: {motor.REPLAY_ORAN_ESIK}")
    rospy.Subscriber(TOPIC_POSE, PoseStamped, motor.analiz_et)
    rospy.spin()

if __name__ == "__main__":
    main()
