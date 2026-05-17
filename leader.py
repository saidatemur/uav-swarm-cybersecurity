#!/usr/bin/env python3
import rospy
from geometry_msgs.msg import PoseStamped
from mavros_msgs.msg import State
from mavros_msgs.srv import CommandBool, SetMode
import time
class LeaderDrone:
    def __init__(self):
        self.state = State()
        self.pose  = PoseStamped()
        rospy.Subscriber('/uav0/mavros/state', State, self.state_cb)
        rospy.Subscriber('/uav0/mavros/local_position/pose', PoseStamped, self.pose_cb)
        self.setpoint_pub     = rospy.Publisher('/uav0/mavros/setpoint_position/local', PoseStamped, queue_size=10)
        self.leader_pose_pub  = rospy.Publisher('/swarm/leader_pose', PoseStamped, queue_size=10)
        self.leader_state_pub = rospy.Publisher('/swarm/leader_state', State, queue_size=10)
        self.arm_srv  = rospy.ServiceProxy('/uav0/mavros/cmd/arming', CommandBool)
        self.mode_srv = rospy.ServiceProxy('/uav0/mavros/set_mode', SetMode)
    def state_cb(self, msg): self.state = msg
    def pose_cb(self, msg):  self.pose  = msg
    def publish_cyber_data(self, x, y, z):
        p = PoseStamped()
        p.header.stamp = rospy.Time.now()
        p.pose.position.x = x
        p.pose.position.y = y
        p.pose.position.z = z
        self.setpoint_pub.publish(p)
        self.leader_pose_pub.publish(p)
        self.leader_state_pub.publish(self.state)
    def run(self):
        rate = rospy.Rate(10)
        print("[Lider] Hazirlaniyor — once 2m hedef...")
        for _ in range(50):
            self.publish_cyber_data(0, 0, 2)
            rate.sleep()
        baslangic = time.time()
        yukseklik_degisti = False
        while not rospy.is_shutdown():
            if self.state.mode != "OFFBOARD":
                self.mode_srv(custom_mode="OFFBOARD")
            if not self.state.armed:
                self.arm_srv(True)
            gecen = time.time() - baslangic
            if gecen < 20:
                self.publish_cyber_data(0, 0, 2)
                if int(gecen) % 5 == 0 and gecen % 1 < 0.12:
                    print(f"[Lider] 2m hover ({int(gecen)}sn) — APT kaydediyor...")
            else:
                self.publish_cyber_data(0, 0, 5)
                if not yukseklik_degisti:
                    print("[Lider] 5m'ye cikiliyor — APT TETIKLENDI!")
                    yukseklik_degisti = True
            rate.sleep()
if __name__ == "__main__":
    rospy.init_node("leader_node")
    try:
        LeaderDrone().run()
    except rospy.ROSInterruptException:
        pass
