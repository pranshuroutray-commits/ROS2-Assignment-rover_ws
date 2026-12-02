import random
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32MultiArray
from geometry_msgs.msg import Twist

class PowerNode(Node):
    def __init__(self):
        super().__init__('power_node')
        self.drain_coeff = self.declare_parameter('drain_coeff', 1.0).value
        self.declare_parameter('publish_hz', 5.0)
        value = self.get_parameter('publish_hz').value
        self.sub = self.create_subscription(Twist, 'cmd_vel', self.drain, 10)
        self.pub = self.create_publisher(Float32MultiArray, 'rover/power', 10)
        self.timer = self.create_timer(1/value, self.tick)
        self.battery = 100.0
        self.temperature = 20.0
        self.speed = 0.0
        self.last_time = self.get_clock().now()
    def drain(self, msg):
        self.speed = abs(msg.linear.x)
    def tick(self):
        now = self.get_clock().now()
        dt = (now - self.last_time).nanoseconds/1e9
        self.last_time = now
        rate = 0.05 + self.drain_coeff * self.speed
        if self.temperature < 0.0 or self.temperature > 60.0:
            rate = rate * 1.5
        self.battery = max(0.0, self.battery - rate * dt)
        temperature_red = random.uniform(-0.5, 0.5)
        self.temperature = self.temperature + temperature_red
        if self.temperature > 80.0:
            self.temperature = 80.0
        elif self.temperature <-20.0:
            self.temperature = -20.0
        msg = Float32MultiArray()
        msg.data = [self.battery, self.temperature, rate]
        self.pub.publish(msg)
        self.get_logger().info(f'battery={self.battery:.1f}% temp={self.temperature:.1f}C')
def main():
    rclpy.init()
    node = PowerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()