import os
import sys
import json
import threading
import pystray
from PIL import Image, ImageDraw
from datetime import datetime
import tkinter as tk
from tkinter import scrolledtext, ttk
import subprocess


class TallyBotMonitor:
    def __init__(self):
        self.config = self.load_config()
        self.log_file = os.path.join(self.config["paths"]["logs"], "service.log")
        self.is_running = False
        self.bot_process = None
        
    def load_config(self):
        config_path = os.path.join(os.path.dirname(__file__), "config.json")
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def create_image(self):
        # Create tray icon
        width = 64
        height = 64
        color1 = "#4CAF50" if self.is_running else "#F44336"
        
        image = Image.new("RGB", (width, height), color1)
        dc = ImageDraw.Draw(image)
        dc.rectangle((10, 10, width - 10, height - 10), fill="white")
        dc.ellipse((20, 20, width - 20, height - 20), fill=color1)
        
        return image
    
    def show_logs(self, icon, item):
        # Create log viewer window
        log_window = tk.Tk()
        log_window.title("TallyBot Logs")
        log_window.geometry("800x600")
        
        text_area = scrolledtext.ScrolledText(log_window, wrap=tk.WORD, width=100, height=30)
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        try:
            if os.path.exists(self.log_file):
                with open(self.log_file, "r", encoding="utf-8") as f:
                    text_area.insert(tk.END, f.read())
                text_area.see(tk.END)
            else:
                text_area.insert(tk.END, "No log file found.")
        except Exception as e:
            text_area.insert(tk.END, f"Error reading logs: {str(e)}")
        
        text_area.config(state=tk.DISABLED)
        
        ttk.Button(log_window, text="Refresh", command=lambda: self.refresh_logs(text_area)).pack(pady=5)
        
        log_window.mainloop()
    
    def refresh_logs(self, text_area):
        text_area.config(state=tk.NORMAL)
        text_area.delete(1.0, tk.END)
        try:
            with open(self.log_file, "r", encoding="utf-8") as f:
                text_area.insert(tk.END, f.read())
            text_area.see(tk.END)
        except Exception as e:
            text_area.insert(tk.END, f"Error reading logs: {str(e)}")
        text_area.config(state=tk.DISABLED)
    
    def show_status(self, icon, item):
        status_window = tk.Tk()
        status_window.title("TallyBot Status")
        status_window.geometry("400x300")
        
        frame = ttk.Frame(status_window, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        status_text = "🟢 Running" if self.is_running else "🔴 Stopped"
        ttk.Label(frame, text=f"Status: {status_text}", font=("Arial", 14, "bold")).pack(pady=10)
        
        ttk.Label(frame, text=f"Tally URL: {self.config.get('tally_url')}", font=("Arial", 10)).pack(pady=5)
        ttk.Label(frame, text=f"Allowed Users: {len(self.config.get('allowed_user_ids', []))}", font=("Arial", 10)).pack(pady=5)
        ttk.Label(frame, text=f"Log File: {self.log_file}", font=("Arial", 10)).pack(pady=5)
        
        if os.path.exists(self.log_file):
            mod_time = os.path.getmtime(self.log_file)
            last_update = datetime.fromtimestamp(mod_time).strftime("%Y-%m-%d %H:%M:%S")
            ttk.Label(frame, text=f"Last Activity: {last_update}", font=("Arial", 10)).pack(pady=5)
        
        ttk.Button(frame, text="Close", command=status_window.destroy).pack(pady=20)
        
        status_window.mainloop()
    
    def start_bot(self, icon, item):
        if not self.is_running:
            try:
                python_exe = sys.executable
                main_py = os.path.join(os.path.dirname(__file__), "main.py")
                self.bot_process = subprocess.Popen([python_exe, main_py])
                self.is_running = True
                icon.icon = self.create_image()
                icon.notify("TallyBot started", "Bot is now running")
            except Exception as e:
                icon.notify("Error", f"Failed to start bot: {str(e)}")
    
    def stop_bot(self, icon, item):
        if self.is_running and self.bot_process:
            try:
                self.bot_process.terminate()
                self.bot_process.wait(timeout=5)
                self.is_running = False
                icon.icon = self.create_image()
                icon.notify("TallyBot stopped", "Bot has been stopped")
            except Exception as e:
                icon.notify("Error", f"Failed to stop bot: {str(e)}")
    
    def open_config(self, icon, item):
        try:
            python_exe = sys.executable
            setup_py = os.path.join(os.path.dirname(__file__), "gui_setup.py")
            subprocess.Popen([python_exe, setup_py])
        except Exception as e:
            icon.notify("Error", f"Failed to open config: {str(e)}")
    
    def quit_app(self, icon, item):
        self.stop_bot(icon, item)
        icon.stop()
    
    def run(self):
        icon = pystray.Icon("TallyBot")
        icon.icon = self.create_image()
        icon.title = "TallyBot Monitor"
        
        menu = pystray.Menu(
            pystray.MenuItem("Status", self.show_status),
            pystray.MenuItem("View Logs", self.show_logs),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Start Bot", self.start_bot),
            pystray.MenuItem("Stop Bot", self.stop_bot),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Configuration", self.open_config),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self.quit_app)
        )
        
        icon.menu = menu
        icon.run()


if __name__ == "__main__":
    monitor = TallyBotMonitor()
    monitor.run()
