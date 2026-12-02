import random
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from std_msgs.msg import String
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
    
class HealthNode(Node):
    def __init__(self):
        super().__init__('health_node')
        qos = QoSProfile(depth = 1, durability= DurabilityPolicy.TRANSIENT_LOCAL, reliability= ReliabilityPolicy.RELIABLE)
        self.sub = self.create_subscription(Float32MultiArray, 'rover/power', self.on_power, 10)
        self.pub = self.create_publisher(String, 'rover/health', qos)
        self.state = None
    def on_power(self, msg):
        battery, temperature = msg.data[0], msg.data[1]
        if temperature > 70:
            health = 'OVERHEAT'
        elif battery < 15:
            health = 'CRITICAL'
        elif self.state == 'WARNING' and battery <= 43:
            health = 'WARNING'
        elif battery > 40:
            health = 'HEALTHY'
        else:
            health = 'WARNING'
        if health != self.state:
            self.state = health
            hlth = String()
            hlth.data = health
            self.pub.publish(hlth)
def main():
    rclpy.init()
    node = HealthNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()