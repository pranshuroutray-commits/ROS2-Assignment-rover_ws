import random
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from std_msgs.msg import String
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
    
class MonitorNode(Node):
    def __init__(self):
        super().__init__('monitor_node')
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
        self.sub_power = self.create_subscription(Float32MultiArray, 'rover/power', self.power_monitor, 10)
        self.sub_health = self.create_subscription(String, 'rover/health', self.on_health, qos)
        self.battery = None
        self.temperature = None
        self.health = None
        self.t_power = None
        self.check_timer = self.create_timer(1.0, self.check_stale)
    def power_monitor(self, msg):
            self.battery = msg.data[0]
            self.temperature = msg.data[1]
            self.t_power = self.get_clock().now()
            self.print_status()

    def on_health (self, hlth):
        self.health = hlth.data
        self.print_status()

    def is_stale(self):
        if self.t_power is None:
            return False
        age = (self.get_clock().now() - self.t_power).nanoseconds / 1e9
        return age > 3.0 / 5.0

    def check_stale(self):
        if self.is_stale():
            self.print_status()
    def print_status(self):
        if self.battery is None or self.health is None or self.temperature is None:
            return
        tag = ' STALE' if self.is_stale() else ''
        self.get_logger().info(f'[ROVER] battery {self.battery:.1f}%{tag} | temp {self.temperature:.1f} C{tag} | health {self.health}')
def main():
    rclpy.init()
    node = MonitorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
