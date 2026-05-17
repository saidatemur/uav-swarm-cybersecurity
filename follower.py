#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import PoseStamped
from mavros_msgs.msg import State
from mavros_msgs.srv import CommandBool, SetMode
import sys

class FollowerDrone:
    def __init__(self, drone_id, offset_y):
        self.id = drone_id
        self.offset_y = offset_y

        self.state = State()
        self.current_pose = PoseStamped()
        self.leader_pose = PoseStamped()
        self.leader_state = State()

        self.last_leader_pose_time = rospy.Time(0)
        self.last_leader_state_time = rospy.Time(0)

        rospy.Subscriber(f'/uav{drone_id}/mavros/state', State, self.state_cb)
        rospy.Subscriber(f'/uav{drone_id}/mavros/local_position/pose', PoseStamped, self.pose_cb)
        rospy.Subscriber('/swarm/leader_pose', PoseStamped, self.leader_pose_cb)
        rospy.Subscriber('/swarm/leader_state', State, self.leader_state_cb)

        self.setpoint_pub = rospy.Publisher(f'/uav{drone_id}/mavros/setpoint_position/local', PoseStamped, queue_size=10)
        self.arm_srv = rospy.ServiceProxy(f'/uav{drone_id}/mavros/cmd/arming', CommandBool)
        self.mode_srv = rospy.ServiceProxy(f'/uav{drone_id}/mavros/set_mode', SetMode)

        self.leader_pose_received = False
        self.leader_state_received = False

    def state_cb(self, msg): self.state = msg
    def pose_cb(self, msg): self.current_pose = msg

    def leader_pose_cb(self, msg):
        self.leader_pose = msg
        self.leader_pose_received = True
        self.last_leader_pose_time = rospy.Time.now()

    def leader_state_cb(self, msg):
        self.leader_state = msg
        self.leader_state_received = True
        self.last_leader_state_time = rospy.Time.now()

    def send_setpoint(self, x, y, z):
        p = PoseStamped()
        p.header.stamp = rospy.Time.now()
        p.pose.position.x = x
        p.pose.position.y = y
        p.pose.position.z = z
        self.setpoint_pub.publish(p)

    def run(self):
        rate = rospy.Rate(20)

        for _ in range(50):
            self.send_setpoint(0, 0, 0)
            rate.sleep()

        while not rospy.is_shutdown():

            # DÜZELTME: Savunma sistemi LOITER'a aldıysa biz setpoint göndermiyoruz
            # Böylece anomali_tespiti_engeli.py ile çakışma olmaz
            if self.state.armed and  self.state.mode == "AUTO.LOITER":
                # Sessizce bekle, setpoint gönderme
                rate.sleep()
                continue

            # 1. KONTROL: Lider verisi hiç geldi mi?
            if not self.leader_pose_received or not self.leader_state_received:
                print(f"[uav{self.id}] Siber veri bekleniyor...")
                rate.sleep()
                continue

            # 2. KONTROL: Siber kesinti (1.5 sn sessizlik)
            time_since_last_packet = (rospy.Time.now() - self.last_leader_state_time).to_sec()
            if time_since_last_packet > 1.5:
                if self.state.mode != "AUTO.LAND":
                    print(f"[uav{self.id}] SİBER KESİNTİ! Lider kayboldu ({time_since_last_packet:.1f}sn). İnişe geçiliyor...")
                    self.mode_srv(custom_mode="AUTO.LAND")
                rate.sleep()
                continue

            # 3. KONTROL: Lider iniyorsa ben de ini
            if self.leader_state.mode == "AUTO.LAND" or not self.leader_state.armed:
                if self.state.mode != "AUTO.LAND":
                    print(f"[uav{self.id}] Lider inişe geçti. Ben de iniyorum...")
                    self.mode_srv(custom_mode="AUTO.LAND")
                rate.sleep()
                continue

            # --- NORMAL SÜRÜ MANTIĞI ---
            lx = self.leader_pose.pose.position.x
            ly = self.leader_pose.pose.position.y
            lz = self.leader_pose.pose.position.z

            target_x = lx - 2.0
            target_y = ly + self.offset_y
            target_z = lz

            if self.leader_state.mode == "OFFBOARD" and self.state.mode != "OFFBOARD":
                print(f"[uav{self.id}] Lider OFFBOARD, ben de geçiyorum...")
                self.mode_srv(custom_mode="OFFBOARD")

            if self.leader_state.armed and not self.state.armed:
                print(f"[uav{self.id}] Lider motor çalıştırdı, ben de çalıştırıyorum...")
                self.arm_srv(True)

            if self.state.mode == "OFFBOARD":
                self.send_setpoint(target_x, target_y, target_z)

            rate.sleep()

if __name__ == "__main__":
    rospy.init_node("follower_node", anonymous=True)

    if len(sys.argv) < 3:
        print("Kullanim: follower.py <drone_id> <offset_y>")
        sys.argv = ["follower.py", "1", "2.0"]

    drone_id = int(sys.argv[1])
    offset_y = float(sys.argv[2])

    try:
        FollowerDrone(drone_id, offset_y).run()
    except rospy.ROSInterruptException:
        pass
