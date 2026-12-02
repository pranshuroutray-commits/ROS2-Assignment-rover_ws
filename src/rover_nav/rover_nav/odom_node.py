import math
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from mars_msgs.msg import RoverOdometry
from rcl_interfaces.msg import SetParametersResult  

class OdomNode(Node):
    def __init__(self):
            super().__init__('odom_node')
            self.speed_limit = self.declare_parameter('speed_limit', 2.25).value
            self.rover_id = self.declare_parameter('rover_id', 523).value
            self.odom_hz = self.declare_parameter('odom_hz', 10.0).value
            self.add_on_set_parameters_callback(self.on_params)
            self.sub = self.create_subscription(Twist, 'cmd_vel', self.on_cmd, 10)
            self.pub = self.create_publisher(RoverOdometry, 'rover/odom', 10)
            self.v = 0.0
            self.w = 0.0
            self.x = 0.0
            self.y = 0.0
            self.heading = 0.0
            self.update_timer = self.create_timer(0.05, self.upd)
            self.pub_timer = self.create_timer(1.0/ self.odom_hz, self.plish)
    def on_params(self, params):
        for p in params:
            if p.name == 'speed_limit':
                self.speed_limit = p.value
        return SetParametersResult(successful=True)
    def on_cmd(self, msg):
         self.v = msg.linear.x
         self.w = msg.angular.z
    def upd(self):
            self.heading += self.w*0.05
            self.heading = math.atan2(math.sin(self.heading), math.cos(self.heading))
            self.x += self.v * math.cos(self.heading) * 0.05
            self.y += self.v * math.sin(self.heading) * 0.05
            if self.v > self.speed_limit:
                self.get_logger().warn(f'speed {self.v:.2f} m/s is above the limit')
    def plish(self):
        out = RoverOdometry()
        out.header.stamp = self.get_clock().now().to_msg()
        out.header.frame_id = 'odom'
        out.rover_id = self.rover_id           
        out.x = self.x
        out.y = self.y
        out.heading = self.heading
        out.velocity.linear.x = self.v
        out.velocity.angular.z = self.w
        self.pub.publish(out)
def main():
    rclpy.init()
    node = OdomNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
