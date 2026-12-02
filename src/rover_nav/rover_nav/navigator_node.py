import math
import time

import rclpy
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy

from geometry_msgs.msg import Twist
from std_msgs.msg import Float32MultiArray, String
from mars_msgs.action import DriveTo
from mars_msgs.msg import RoverOdometry


class NavigatorNode(Node):

    def __init__(self):
        super().__init__('navigator_node')
        group = ReentrantCallbackGroup()
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)

        self.x = None
        self.y = None
        self.heading = None
        self.battery = 0.0
        self.health = None
        self.mode = None

        self.create_subscription(RoverOdometry, 'rover/odom', self.on_odom, 10,
                                 callback_group=group)
        self.create_subscription(Float32MultiArray, 'rover/power', self.on_power, 10,
                                 callback_group=group)
        self.create_subscription(String, 'rover/health', self.on_health, qos,
                                 callback_group=group)
        self.create_subscription(String, 'rover/mode', self.on_mode, qos,
                                 callback_group=group)
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)

        self._action_server = ActionServer(self,DriveTo,'rover/drive_to',
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            callback_group=group)

    def on_odom(self, msg):
        self.x = msg.x
        self.y = msg.y
        self.heading = msg.heading

    def on_power(self, msg):
        self.battery = msg.data[0]

    def on_health(self, msg):
        self.health = msg.data

    def on_mode(self, msg):
        self.mode = msg.data

    def goal_callback(self, goal_request):
        if self.mode != 'MISSION':
            self.get_logger().info('Goal rejected: mode is not MISSION')
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    def cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT

    def stop(self):
        self.cmd_pub.publish(Twist())

    def execute_callback(self, goal_handle):
        self.get_logger().info('Executing goal...')
        goal = goal_handle.request
        feedback_msg = DriveTo.Feedback()
        result = DriveTo.Result()

        while self.x is None:
            time.sleep(0.1)

        start_battery = self.battery
        target = math.atan2(goal.y - self.y, goal.x - self.x)
        turning = True
        count = 0

        while True:
            if goal_handle.is_cancel_requested:
                self.stop()
                goal_handle.canceled()
                return result

            if self.health in ('CRITICAL', 'OVERHEAT'):
                self.stop()
                goal_handle.abort()
                result.reached = False
                return result

            dist = math.hypot(goal.x - self.x, goal.y - self.y)

            if dist < goal.tolerance:
                self.stop()
                goal_handle.succeed()
                result.reached = True
                result.final_error = dist
                result.battery_used = start_battery - self.battery
                return result

            cmd = Twist()
            if turning:
                error = target - self.heading
                error = math.atan2(math.sin(error), math.cos(error))
                if abs(error) < 0.05:
                    turning = False
                elif error > 0:
                    cmd.angular.z = 0.5
                else:
                    cmd.angular.z = -0.5
            else:
                cmd.linear.x = 0.5
            self.cmd_pub.publish(cmd)

            count += 1
            if count % 5 == 0:                      # loop runs at 10 Hz, so this is 2 Hz
                feedback_msg.distance_remaining = dist
                feedback_msg.battery_pct = self.battery
                goal_handle.publish_feedback(feedback_msg)

            time.sleep(0.1)


def main(args=None):
    rclpy.init(args=args)
    navigator_node = NavigatorNode()
    executor = MultiThreadedExecutor()
    rclpy.spin(navigator_node, executor=executor)


if __name__ == '__main__':
    main()