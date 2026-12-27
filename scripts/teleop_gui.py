#!/usr/bin/env python3
import threading
import tkinter as tk
from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node

# --- CONFIGURABLE SPEED CONSTANTS ---
DEFAULT_LINEAR_SPEED = 0.15   # m/s
DEFAULT_ANGULAR_SPEED = 0.8   # rad/s
PUBLISH_FREQUENCY_HZ = 10     # Hz (publish rate when held)
KEY_RELEASE_DEBOUNCE_MS = 30  # Bridges X11 auto-repeat KeyRelease/KeyPress pairs


class TeleopGuiNode(Node):
    """ROS 2 node that publishes /cmd_vel only while teleop input is active."""

    def __init__(self):
        super().__init__('teleop_gui')
        self.publisher_ = self.create_publisher(Twist, '/cmd_vel', 10)
        self.linear_speed = DEFAULT_LINEAR_SPEED
        self.angular_speed = DEFAULT_ANGULAR_SPEED
        self.current_twist = Twist()
        self.is_driving = False
        self.lock = threading.Lock()

        timer_period = 1.0 / PUBLISH_FREQUENCY_HZ
        self.timer = self.create_timer(timer_period, self.publish_velocity)
        self.get_logger().info('Teleop GUI Node initialized, publishing to /cmd_vel only when driving')

    def _copy_current_twist_locked(self):
        msg = Twist()
        msg.linear.x = self.current_twist.linear.x
        msg.angular.z = self.current_twist.angular.z
        return msg

    def _publish_if_ok(self, msg):
        if rclpy.ok() and self.context.ok():
            self.publisher_.publish(msg)

    def set_cmd_vel(self, linear_x, angular_z, immediate=True):
        """Start or update active driving velocity."""
        linear_x = float(linear_x)
        angular_z = float(angular_z)
        with self.lock:
            changed = (
                not self.is_driving
                or self.current_twist.linear.x != linear_x
                or self.current_twist.angular.z != angular_z
            )
            self.current_twist.linear.x = linear_x
            self.current_twist.angular.z = angular_z
            self.is_driving = True
            msg = self._copy_current_twist_locked()

        if immediate and changed:
            self.timer.reset()
            self._publish_if_ok(msg)

    def stop_robot(self, force=False):
        """Stop driving, send one zero Twist if driving (or forced), then stay silent."""
        should_publish = False
        with self.lock:
            if self.is_driving or force:
                self.is_driving = False
                self.current_twist = Twist()
                should_publish = True

        if should_publish:
            self._publish_if_ok(Twist())

    def publish_velocity(self):
        """Publish active twist at 10 Hz; stay silent when idle."""
        with self.lock:
            if not self.is_driving:
                return
            msg = self._copy_current_twist_locked()
        self._publish_if_ok(msg)


class TeleopApp:
    """Tkinter gamepad and arrow-key teleop controller with auto-repeat debounce."""

    DIRECTION_KEYS = ('Up', 'Down', 'Left', 'Right')

    def __init__(self, root, ros_node):
        self.root = root
        self.ros_node = ros_node
        self.pressed_keys = []
        self.suppressed_keys = set()
        self.release_timers = {}
        self.active_button = None
        self.space_held = False
        self.space_release_timer = None

        self.root.title("TurtleBot3 Teleop Controller")
        self.root.geometry("380x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#1E1E2E")

        btn_font = ("Helvetica", 12, "bold")
        lbl_font = ("Helvetica", 13, "bold")

        title_lbl = tk.Label(root, text="TurtleBot3 Teleop", font=lbl_font, fg="#CDD6F4", bg="#1E1E2E")
        title_lbl.pack(pady=8)

        grid_frame = tk.Frame(root, bg="#1E1E2E")
        grid_frame.pack(pady=5)

        btn_up = tk.Button(grid_frame, text="▲\nUP", font=btn_font, width=6, height=2,
                           bg="#89B4FA", fg="#11111B", activebackground="#B4BEFE",
                           relief="raised", bd=3, takefocus=0)
        btn_up.grid(row=0, column=1, padx=5, pady=5)
        self._bind_button(btn_up, 'lin', 1.0)

        btn_left = tk.Button(grid_frame, text="◄\nLEFT", font=btn_font, width=6, height=2,
                             bg="#89B4FA", fg="#11111B", activebackground="#B4BEFE",
                             relief="raised", bd=3, takefocus=0)
        btn_left.grid(row=1, column=0, padx=5, pady=5)
        self._bind_button(btn_left, 'ang', 1.0)

        btn_stop = tk.Button(grid_frame, text="STOP", font=btn_font, width=6, height=2,
                             bg="#F38BA8", fg="#11111B", activebackground="#F5E0DC",
                             relief="raised", bd=3, takefocus=0, command=self.on_stop_click)
        btn_stop.grid(row=1, column=1, padx=5, pady=5)

        btn_right = tk.Button(grid_frame, text="►\nRIGHT", font=btn_font, width=6, height=2,
                              bg="#89B4FA", fg="#11111B", activebackground="#B4BEFE",
                              relief="raised", bd=3, takefocus=0)
        btn_right.grid(row=1, column=2, padx=5, pady=5)
        self._bind_button(btn_right, 'ang', -1.0)

        btn_down = tk.Button(grid_frame, text="DOWN\n▼", font=btn_font, width=6, height=2,
                             bg="#89B4FA", fg="#11111B", activebackground="#B4BEFE",
                             relief="raised", bd=3, takefocus=0)
        btn_down.grid(row=2, column=1, padx=5, pady=5)
        self._bind_button(btn_down, 'lin', -1.0)

        slider_frame = tk.Frame(root, bg="#1E1E2E")
        slider_frame.pack(pady=10, fill="x", padx=20)

        self.slider_lin = tk.Scale(
            slider_frame, from_=0.02, to=0.50, resolution=0.01, orient=tk.HORIZONTAL,
            label="Linear Speed (m/s)", font=("Helvetica", 9, "bold"),
            bg="#1E1E2E", fg="#CDD6F4", highlightbackground="#1E1E2E",
            troughcolor="#313244", activebackground="#89B4FA",
            takefocus=0, command=self.on_linear_slider_change
        )
        self.slider_lin.set(DEFAULT_LINEAR_SPEED)
        self.slider_lin.pack(fill="x", pady=4)

        self.slider_ang = tk.Scale(
            slider_frame, from_=0.10, to=2.00, resolution=0.05, orient=tk.HORIZONTAL,
            label="Angular Speed (rad/s)", font=("Helvetica", 9, "bold"),
            bg="#1E1E2E", fg="#CDD6F4", highlightbackground="#1E1E2E",
            troughcolor="#313244", activebackground="#89B4FA",
            takefocus=0, command=self.on_angular_slider_change
        )
        self.slider_ang.set(DEFAULT_ANGULAR_SPEED)
        self.slider_ang.pack(fill="x", pady=4)

        for key in self.DIRECTION_KEYS:
            root.bind(f"<KeyPress-{key}>", lambda e, k=key: self._on_key_press(k))
            root.bind(f"<KeyRelease-{key}>", lambda e, k=key: self._on_key_release(k))

        root.bind("<KeyPress-space>", self._on_space_press)
        root.bind("<KeyRelease-space>", self._on_space_release)
        root.bind("<FocusOut>", self._on_focus_out)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _compute_motion(self):
        if self.active_button is not None:
            move_type, direction = self.active_button
            if move_type == 'lin':
                return direction * self.ros_node.linear_speed, 0.0
            return 0.0, direction * self.ros_node.angular_speed

        if not self.pressed_keys:
            return None

        lin = 0.0
        ang = 0.0
        for key in self.pressed_keys:
            if key == 'Up':
                lin = self.ros_node.linear_speed
            elif key == 'Down':
                lin = -self.ros_node.linear_speed
            elif key == 'Left':
                ang = self.ros_node.angular_speed
            elif key == 'Right':
                ang = -self.ros_node.angular_speed
        return lin, ang

    def _apply_motion(self, immediate=True):
        motion = self._compute_motion()
        if motion is None:
            self.ros_node.stop_robot(force=False)
        else:
            self.ros_node.set_cmd_vel(motion[0], motion[1], immediate=immediate)

    def _cancel_key_release(self, key):
        timer_id = self.release_timers.pop(key, None)
        if timer_id is not None:
            self.root.after_cancel(timer_id)

    def _cancel_all_key_releases(self):
        for timer_id in self.release_timers.values():
            self.root.after_cancel(timer_id)
        self.release_timers.clear()
        if self.space_release_timer is not None:
            self.root.after_cancel(self.space_release_timer)
            self.space_release_timer = None

    def _on_key_press(self, key):
        self._cancel_key_release(key)
        if key in self.suppressed_keys or key in self.pressed_keys:
            return
        self.pressed_keys.append(key)
        self._apply_motion(immediate=True)

    def _on_key_release(self, key):
        self._cancel_key_release(key)
        self.release_timers[key] = self.root.after(
            KEY_RELEASE_DEBOUNCE_MS,
            lambda k=key: self._finalize_key_release(k)
        )

    def _finalize_key_release(self, key):
        self.release_timers.pop(key, None)
        self.suppressed_keys.discard(key)
        if key in self.pressed_keys:
            self.pressed_keys.remove(key)
            self._apply_motion(immediate=True)

    def _on_space_press(self, _event):
        if self.space_release_timer is not None:
            self.root.after_cancel(self.space_release_timer)
            self.space_release_timer = None
        if self.space_held:
            return
        self.space_held = True
        self.on_stop_click()

    def _on_space_release(self, _event):
        if self.space_release_timer is not None:
            self.root.after_cancel(self.space_release_timer)
        self.space_release_timer = self.root.after(
            KEY_RELEASE_DEBOUNCE_MS,
            self._finalize_space_release
        )

    def _finalize_space_release(self):
        self.space_release_timer = None
        self.space_held = False

    def _on_focus_out(self, event):
        if event.widget is self.root:
            self._cancel_all_key_releases()
            self.pressed_keys.clear()
            self.suppressed_keys.clear()
            self.active_button = None
            self.space_held = False
            self.ros_node.stop_robot(force=False)

    def _bind_button(self, button, move_type, direction):
        def on_press(_event):
            self._cancel_all_key_releases()
            self.suppressed_keys.update(self.pressed_keys)
            self.pressed_keys.clear()
            self.active_button = (move_type, direction)
            self._apply_motion(immediate=True)

        def on_release(_event):
            if self.active_button == (move_type, direction):
                self.active_button = None
                self._apply_motion(immediate=True)

        button.bind("<ButtonPress-1>", on_press)
        button.bind("<ButtonRelease-1>", on_release)

    def on_linear_slider_change(self, val):
        self.ros_node.linear_speed = float(val)
        if self.active_button is not None or self.pressed_keys:
            self._apply_motion(immediate=False)

    def on_angular_slider_change(self, val):
        self.ros_node.angular_speed = float(val)
        if self.active_button is not None or self.pressed_keys:
            self._apply_motion(immediate=False)

    def on_stop_click(self):
        self._cancel_all_key_releases()
        self.suppressed_keys.update(self.pressed_keys)
        self.pressed_keys.clear()
        self.active_button = None
        self.ros_node.stop_robot(force=True)

    def on_close(self):
        self._cancel_all_key_releases()
        self.pressed_keys.clear()
        self.suppressed_keys.clear()
        self.active_button = None
        self.ros_node.stop_robot(force=False)
        self.root.destroy()


def main(args=None):
    rclpy.init(args=args)
    node = TeleopGuiNode()

    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()

    root = tk.Tk()
    TeleopApp(root, node)

    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        node.stop_robot(force=False)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
