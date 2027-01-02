#!/usr/bin/env python3
"""Tkinter mode launcher GUI for switching between SLAM, Nav2, and map saving."""

import glob
import os
import signal
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox


STOP_TIMEOUT_SEC = 15.0
POLL_INTERVAL_SEC = 0.1
DEFAULT_WINDOW_TITLE = "TurtleBot3 Mode Launcher"


def _resolve_maps_dir():
    """Locate the package repository's maps/ directory regardless of CWD."""
    real_path = os.path.realpath(__file__)
    scripts_dir = os.path.dirname(real_path)
    repo_dir = os.path.dirname(scripts_dir)
    if (
        os.path.basename(scripts_dir) == "scripts"
        and os.path.isfile(os.path.join(repo_dir, "package.xml"))
    ):
        return os.path.join(repo_dir, "maps")

    cur = os.path.dirname(os.path.abspath(__file__))
    while cur and cur != os.path.dirname(cur):
        if os.path.basename(cur) == "install":
            ws_root = os.path.dirname(cur)
            direct_repo = os.path.join(ws_root, "src", "turtlebot3_slam_house")
            if os.path.isfile(os.path.join(direct_repo, "package.xml")):
                return os.path.join(direct_repo, "maps")
            for pkg_xml in glob.glob(os.path.join(ws_root, "src", "*", "package.xml")):
                try:
                    with open(pkg_xml, "r", encoding="utf-8") as f:
                        if "<name>turtlebot3_slam_house</name>" in f.read():
                            return os.path.join(os.path.dirname(pkg_xml), "maps")
                except OSError:
                    pass
            break
        cur = os.path.dirname(cur)

    return os.path.abspath(os.path.join(os.getcwd(), "maps"))


def _live_pids_in_pgrp(pgid):
    """Return PIDs of non-zombie processes currently in process group pgid."""
    alive = []
    for stat_path in glob.glob("/proc/[0-9]*/stat"):
        try:
            with open(stat_path, "r", encoding="utf-8") as f:
                stat_text = f.read()
            rparen = stat_text.rfind(")")
            if rparen == -1:
                continue
            fields = stat_text[rparen + 2 :].split()
            if len(fields) < 3:
                continue
            state = fields[0]
            proc_pgrp = int(fields[2])
            if proc_pgrp == pgid and state != "Z":
                pid = int(os.path.basename(os.path.dirname(stat_path)))
                alive.append(pid)
        except (OSError, ValueError):
            continue
    return alive


def _terminate_process_group(proc, pgid, timeout_sec=STOP_TIMEOUT_SEC, progress_cb=None):
    """Stop a process group with SIGINT, wait up to timeout_sec, then SIGKILL."""
    try:
        os.killpg(pgid, signal.SIGINT)
    except ProcessLookupError:
        pass

    start = time.monotonic()
    last_reported = -1
    deadline = start + timeout_sec
    while time.monotonic() < deadline:
        proc.poll()
        live_pids = _live_pids_in_pgrp(pgid)
        if proc.poll() is not None and not live_pids:
            return "SIGINT"
        elapsed = int(time.monotonic() - start)
        if progress_cb is not None and elapsed != last_reported:
            last_reported = elapsed
            remaining = max(0, int(round(deadline - time.monotonic())))
            progress_cb(f"Waiting for processes to stop ({remaining} s left)...")
        time.sleep(POLL_INTERVAL_SEC)

    if progress_cb is not None:
        progress_cb("Force-killing remaining processes (SIGKILL)...")
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass

    kill_deadline = time.monotonic() + 3.0
    while time.monotonic() < kill_deadline:
        proc.poll()
        if proc.poll() is not None and not _live_pids_in_pgrp(pgid):
            break
        time.sleep(0.1)
    try:
        proc.wait(timeout=1.0)
    except subprocess.TimeoutExpired:
        pass
    return "SIGKILL"


class LauncherApp:
    """Tkinter control panel for SLAM, Nav2, map saving, and clean shutdown."""

    def __init__(self, root):
        self.root = root
        self.root.title(DEFAULT_WINDOW_TITLE)
        self.root.geometry("420x350")
        self.root.resizable(False, False)
        self.root.configure(bg="#1E1E2E")

        self.maps_dir = _resolve_maps_dir()
        self.map_prefix = os.path.abspath(os.path.join(self.maps_dir, "my_house_map"))
        self.saved_map_yaml = None
        self.slam_map_saved = False

        self.launch_proc = None
        self.launch_pgid = None
        self.current_mode = None
        self.busy = False
        self.close_after_busy = False

        self.status_var = tk.StringVar(value="Idle - ready to launch")
        self.map_info_var = tk.StringVar(
            value="Nav2 map: default reference map (map/house.yaml)"
        )

        self._build_ui()
        self._update_buttons()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(500, self._poll_child_process)

    def _set_status(self, text):
        self.status_var.set(text)
        print(f"[launcher_gui] {text}", flush=True)

    def _build_ui(self):
        tk.Label(
            self.root,
            text="TurtleBot3 SLAM & Nav2 Launcher",
            font=("Sans", 13, "bold"),
            fg="#CDD6F4",
            bg="#1E1E2E",
        ).pack(pady=(14, 6))

        btn_frame = tk.Frame(self.root, bg="#1E1E2E")
        btn_frame.pack(pady=6, padx=24, fill="x")

        btn_style = {
            "font": ("Sans", 11, "bold"),
            "fg": "#11111B",
            "activeforeground": "#11111B",
            "disabledforeground": "#585B70",
            "bd": 0,
            "height": 2,
            "cursor": "hand2",
        }

        self.btn_slam = tk.Button(
            btn_frame,
            text="SLAM",
            bg="#89B4FA",
            activebackground="#74C7EC",
            command=self.on_slam_click,
            **btn_style,
        )
        self.btn_slam.pack(fill="x", pady=4)

        self.btn_nav2 = tk.Button(
            btn_frame,
            text="Nav2",
            bg="#A6E3A1",
            activebackground="#94E2D5",
            command=self.on_nav2_click,
            **btn_style,
        )
        self.btn_nav2.pack(fill="x", pady=4)

        self.btn_save = tk.Button(
            btn_frame,
            text="Save Map",
            bg="#F9E2AF",
            activebackground="#FAB387",
            command=self.on_save_map_click,
            **btn_style,
        )
        self.btn_save.pack(fill="x", pady=4)

        self.btn_stop = tk.Button(
            btn_frame,
            text="Stop",
            bg="#F38BA8",
            activebackground="#EBA0AC",
            command=self.on_stop_click,
            **btn_style,
        )
        self.btn_stop.pack(fill="x", pady=4)

        tk.Label(
            self.root,
            textvariable=self.map_info_var,
            font=("Sans", 9),
            fg="#BAC2DE",
            bg="#1E1E2E",
            wraplength=380,
        ).pack(pady=(8, 2), padx=16)

        status_box = tk.Frame(self.root, bg="#313244", padx=10, pady=8)
        status_box.pack(fill="x", padx=20, pady=(4, 12))
        tk.Label(
            status_box,
            textvariable=self.status_var,
            font=("Sans", 9, "bold"),
            fg="#F9E2AF",
            bg="#313244",
            wraplength=370,
            justify="left",
            anchor="w",
        ).pack(fill="x")

    def _update_buttons(self):
        if self.busy:
            self.btn_slam.config(state=tk.DISABLED)
            self.btn_nav2.config(state=tk.DISABLED)
            self.btn_save.config(state=tk.DISABLED)
            self.btn_stop.config(state=tk.DISABLED)
            return

        running = self.launch_proc is not None
        in_slam = self.current_mode == "slam" and running

        self.btn_slam.config(state=tk.NORMAL)
        self.btn_nav2.config(state=tk.NORMAL)
        self.btn_save.config(state=tk.NORMAL if in_slam else tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL if running else tk.DISABLED)

    def _confirm_leave_slam(self, action_desc):
        if (
            self.launch_proc is not None
            and self.current_mode == "slam"
            and not self.slam_map_saved
        ):
            print(
                f"[launcher_gui] Prompting before leaving unsaved SLAM ({action_desc})",
                flush=True,
            )
            return messagebox.askyesno(
                "Unsaved SLAM Map",
                f"The current SLAM map has not been saved.\n"
                f"Leave SLAM to {action_desc} without saving?",
                parent=self.root,
            )
        return True

    def _stop_async(self, status_prefix, on_done):
        proc = self.launch_proc
        pgid = self.launch_pgid
        if proc is None or pgid is None:
            self.launch_proc = None
            self.launch_pgid = None
            self.current_mode = None
            on_done(None)
            return

        self.busy = True
        self._update_buttons()
        self._set_status(f"{status_prefix} (SIGINT sent)...")

        def worker():
            def on_progress(msg):
                self.root.after(
                    0,
                    lambda m=msg: self._set_status(f"{status_prefix}: {m}"),
                )

            method = _terminate_process_group(
                proc, pgid, timeout_sec=STOP_TIMEOUT_SEC, progress_cb=on_progress
            )
            self.root.after(0, lambda: self._after_stop(method, on_done))

        threading.Thread(target=worker, daemon=True).start()

    def _after_stop(self, method, on_done):
        self.launch_proc = None
        self.launch_pgid = None
        self.current_mode = None
        self.slam_map_saved = False
        self.busy = False
        if self.close_after_busy:
            self.root.destroy()
            return
        on_done(method)

    def _start_launch(self, mode, cmd, status_msg):
        env = os.environ.copy()
        env.setdefault("TURTLEBOT3_MODEL", "burger")
        try:
            proc = subprocess.Popen(
                cmd,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                env=env,
            )
        except OSError as exc:
            self.launch_proc = None
            self.launch_pgid = None
            self.current_mode = None
            self._set_status(f"Failed to start {mode}: {exc}")
            self._update_buttons()
            messagebox.showerror("Launch Error", str(exc), parent=self.root)
            return

        self.launch_proc = proc
        self.launch_pgid = proc.pid
        self.current_mode = mode
        if mode == "slam":
            self.slam_map_saved = False
        self._set_status(status_msg)
        self._update_buttons()

    def on_slam_click(self):
        if self.busy:
            return
        action = "restart SLAM" if self.current_mode == "slam" else "switch to SLAM"
        if not self._confirm_leave_slam(action):
            return

        cmd = [
            "ros2",
            "launch",
            "turtlebot3_slam_house",
            "slam_nav.launch.py",
            "use_teleop:=true",
        ]

        def launch_slam(_method):
            self._start_launch(
                "slam",
                cmd,
                "Running SLAM (slam_nav.launch.py use_teleop:=true)",
            )

        self._stop_async("Stopping active launch before starting SLAM", launch_slam)

    def on_nav2_click(self):
        if self.busy:
            return
        if not self._confirm_leave_slam("switch to Nav2"):
            return

        cmd = ["ros2", "launch", "turtlebot3_slam_house", "nav_house.launch.py"]
        if self.saved_map_yaml is not None:
            cmd.append(f"map:={self.saved_map_yaml}")
            status_msg = f"Running Nav2 (saved map: {self.saved_map_yaml})"
        else:
            status_msg = "Running Nav2 (default reference map)"

        def launch_nav2(_method):
            self._start_launch("nav2", cmd, status_msg)

        self._stop_async("Stopping active launch before starting Nav2", launch_nav2)

    def on_save_map_click(self):
        if self.busy or self.current_mode != "slam" or self.launch_proc is None:
            return

        self.busy = True
        self._update_buttons()
        self._set_status(f"Saving map to {self.map_prefix}...")

        def worker():
            try:
                os.makedirs(self.maps_dir, exist_ok=True)
                cmd = [
                    "ros2",
                    "run",
                    "nav2_map_server",
                    "map_saver_cli",
                    "-f",
                    self.map_prefix,
                    "--ros-args",
                    "-p",
                    "use_sim_time:=true",
                ]
                res = subprocess.run(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=30.0,
                )
                yaml_path = f"{self.map_prefix}.yaml"
                pgm_path = f"{self.map_prefix}.pgm"
                ok = (
                    res.returncode == 0
                    and os.path.isfile(yaml_path)
                    and os.path.isfile(pgm_path)
                )
                detail = (res.stderr or res.stdout or "").strip()
            except Exception as exc:
                ok = False
                yaml_path = f"{self.map_prefix}.yaml"
                detail = str(exc)

            self.root.after(0, lambda: self._after_save_map(ok, yaml_path, detail))

        threading.Thread(target=worker, daemon=True).start()

    def _after_save_map(self, ok, yaml_path, detail):
        self.busy = False
        if ok:
            self.slam_map_saved = True
            self.saved_map_yaml = yaml_path
            self.map_info_var.set(f"Nav2 map: saved {yaml_path}")
            self._set_status(f"Saved map: {yaml_path}")
        else:
            self._set_status("Save Map failed (check terminal output)")
            if not self.close_after_busy:
                messagebox.showerror(
                    "Save Map Failed",
                    detail or "map_saver_cli did not produce the map files.",
                    parent=self.root,
                )

        if self.close_after_busy:
            self.close_after_busy = False
            self.on_close()
            return
        self._update_buttons()

    def on_stop_click(self):
        if self.busy or self.launch_proc is None:
            return
        if not self._confirm_leave_slam("stop"):
            return

        def finish_stop(method):
            suffix = f" ({method})" if method else ""
            self._set_status(f"Stopped{suffix} - ready to launch")
            self._update_buttons()

        self._stop_async("Stopping active launch", finish_stop)

    def _poll_child_process(self):
        if not self.busy and self.launch_proc is not None:
            rc = self.launch_proc.poll()
            if rc is not None and not _live_pids_in_pgrp(self.launch_pgid):
                mode = self.current_mode or "launch"
                self.launch_proc = None
                self.launch_pgid = None
                self.current_mode = None
                self._set_status(f"{mode.upper()} exited (code {rc})")
                self._update_buttons()
        self.root.after(500, self._poll_child_process)

    def on_close(self):
        if self.busy:
            self.close_after_busy = True
            self._set_status("Waiting for current operation before closing...")
            return
        if not self._confirm_leave_slam("exit"):
            return
        if self.launch_proc is not None:
            self._stop_async(
                "Stopping processes before exit", lambda _m: self.root.destroy()
            )
            return
        self.root.destroy()

    def force_cleanup_sync(self):
        """Ensure child process group is stopped if interpreter exits abruptly."""
        if self.launch_proc is not None and self.launch_pgid is not None:
            _terminate_process_group(self.launch_proc, self.launch_pgid)
            self.launch_proc = None
            self.launch_pgid = None


def main():
    root = tk.Tk()
    app = LauncherApp(root)
    try:
        root.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        app.force_cleanup_sync()


if __name__ == "__main__":
    main()
