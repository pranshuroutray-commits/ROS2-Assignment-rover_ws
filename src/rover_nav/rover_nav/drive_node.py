import random
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from mars_msgs.srv import SetMode

class DriveNode(Node):
    def __init__(self):
        super().__init__('drive_node')
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
        self.mode_pub = self.create_publisher(String, 'rover/mode', qos)
        m = String()
        m.data = 'AUTO'
        self.mode_pub.publish(m)
        self.mode = 'AUTO'
        self.health = None
        self.srv = self.create_service(SetMode, 'rover/set_mode', self.on_set_mode)
        self.factor = 1.0
        self.sub = self.create_subscription(String, 'rover/health', self.on_health, qos)
        self.declare_parameter('max_speed', 3.0)
        self.maxspeed = self.get_parameter('max_speed').value
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.lin = 0.0
        self.ang = 0.0
        self.pub_timer = self.create_timer(0.1, self.newpub)
        self.pick_timer = self.create_timer(3.0, self.pick)

    def pick(self):
        self.lin = random.uniform(0, self.maxspeed)
        self.ang = random.uniform(-0.5,0.5)
    
    def on_health(self, msg):
        self.health = msg.data
        if msg.data == 'HEALTHY':
            self.factor = 1.0
        elif msg.data == 'WARNING':
            self.factor = 0.5
        else:
            self.factor = 0.0
    def on_set_mode(self, request, response):
        if request.mode not in ('AUTO', 'HOLD', 'MISSION'):
            response.accepted = False
            response.reason = 'unknown mode'
        elif request.mode == 'MISSION' and self.health in ('CRITICAL', 'OVERHEAT'):
            response.accepted = False
            response.reason = 'health is ' + self.health
        else:
            self.mode = request.mode
            response.accepted = True
            response.reason = ''
        m = String()
        m.data = self.mode
        self.mode_pub.publish(m)
        return response
    def newpub(self):
        if self.mode == 'MISSION':
            return
        if self.mode == 'HOLD':
            msg = Twist()               # all fields default to 0.0
            self.pub.publish(msg)
            return
        msg = Twist()
        msg.linear.x = self.lin*self.factor
        msg.angular.z = self.ang
        self.pub.publish(msg)
def main():
    rclpy.init()
    node = DriveNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()