import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions

from mars_msgs.action import DriveTo
from mars_msgs.srv import SetMode


class MissionClient(Node):

    def __init__(self):
        super().__init__('mission_client')
        self.cli = self.create_client(SetMode, 'rover/set_mode')
        self._action_client = ActionClient(self, DriveTo, 'rover/drive_to')
        self.goal_handle = None

    def set_mission_mode(self):
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('service not available, waiting again...')
        request = SetMode.Request()
        request.mode = 'MISSION'
        future = self.cli.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        return future.result()

    def send_goal(self):
        goal_msg = DriveTo.Goal()
        goal_msg.x = -3.0
        goal_msg.y = 1.0
        goal_msg.tolerance = 0.3

        self._action_client.wait_for_server()
        self._send_goal_future = self._action_client.send_goal_async(
            goal_msg, feedback_callback=self.feedback_callback)
        self._send_goal_future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().info('Goal rejected')
            rclpy.shutdown()
            return
        self.get_logger().info('Goal accepted')
        self.goal_handle = goal_handle
        self._get_result_future = goal_handle.get_result_async()
        self._get_result_future.add_done_callback(self.get_result_callback)

    def get_result_callback(self, future):
        result = future.result().result
        self.get_logger().info(
            f'Result: reached={result.reached} error={result.final_error:.2f} '
            f'battery_used={result.battery_used:.2f}')
        rclpy.shutdown()

    def feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        self.get_logger().info(
            f'Remaining: {feedback.distance_remaining:.2f} m, '
            f'battery: {feedback.battery_pct:.1f}%')


def main(args=None):
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    client = MissionClient()

    response = client.set_mission_mode()
    if not response.accepted:
        client.get_logger().info('Mode change refused: ' + response.reason)
        return

    client.send_goal()
    try:
        rclpy.spin(client)
    except KeyboardInterrupt:
        if client.goal_handle is not None:
            client.get_logger().info('Ctrl+C: cancelling goal')
            future = client.goal_handle.cancel_goal_async()
            rclpy.spin_until_future_complete(client, future)


if __name__ == '__main__':
    main()