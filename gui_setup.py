import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import hashlib
import os
import subprocess
import sys


class TallyBotSetup:
    def __init__(self, root):
        self.root = root
        self.root.title("Tally Telegram Bot - Setup")
        self.root.geometry("700x700")
        self.root.resizable(True, True)
        
        self.config_path = os.path.join(os.path.dirname(__file__), "config.json")
        self.config = self.load_config()
        
        self.create_widgets()
        self.load_current_config()
        
    def load_config(self):
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return self.get_default_config()
    
    def get_default_config(self):
        return {
            "bot_token": "",
            "password_sha256": "",
            "allowed_user_ids": [],
            "tally_url": "http://localhost:9000",
            "tally_company": "Sri Lakshminarsimha Industries",
            "tally_financial_year": "2025-26",
            "printer_name": "",
            "paths": {
                "base": "C:\\TallyBot",
                "temp": "C:\\TallyBot\\temp",
                "archive": "C:\\TallyBot\\archive",
                "logs": "C:\\TallyBot\\logs",
                "certs": "C:\\TallyBot\\certs",
                "cert_path": "C:\\TallyBot\\certs\\signature.pfx"
            },
            "allowed_items": [
                "Vijaykrishna Idli Rawa",
                "Veer Idli Rawa",
                "Veena Idli Rawa"
            ],
            "health_check_minutes": 5
        }
    
    def create_widgets(self):
        # Header
        header = tk.Label(
            self.root, 
            text="🤖 Tally Telegram Bot Configuration",
            font=("Arial", 16, "bold"),
            bg="#4CAF50",
            fg="white",
            pady=10
        )
        header.pack(fill=tk.X)
        
        # Create canvas and scrollbar for scrolling
        canvas = tk.Canvas(self.root)
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Main frame
        main_frame = ttk.Frame(scrollable_frame, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Telegram Bot Token
        ttk.Label(main_frame, text="Telegram Bot Token:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.token_entry = ttk.Entry(main_frame, width=70, show="*")
        self.token_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(main_frame, text="Get from @BotFather", font=("Arial", 8), foreground="gray").pack(anchor=tk.W)
        
        # Telegram User IDs
        ttk.Label(main_frame, text="Allowed Telegram User IDs (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.userids_entry = ttk.Entry(main_frame, width=70)
        self.userids_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(main_frame, text="Get your ID from @userinfobot", font=("Arial", 8), foreground="gray").pack(anchor=tk.W)
        
        # Password
        ttk.Label(main_frame, text="Bot Password:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.password_entry = ttk.Entry(main_frame, width=70, show="*")
        self.password_entry.pack(fill=tk.X, pady=(0, 5))
        self.show_password_var = tk.BooleanVar()
        ttk.Checkbutton(main_frame, text="Show password", variable=self.show_password_var, command=self.toggle_password).pack(anchor=tk.W)
        
        # Tally URL
        ttk.Label(main_frame, text="Tally Gateway URL:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.tally_url_entry = ttk.Entry(main_frame, width=70)
        self.tally_url_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(main_frame, text="Default: http://localhost:9000", font=("Arial", 8), foreground="gray").pack(anchor=tk.W)
        
        # Tally Company Name
        ttk.Label(main_frame, text="Tally Company Name:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.tally_company_entry = ttk.Entry(main_frame, width=70)
        self.tally_company_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(main_frame, text="Exact name as in Tally (e.g., Sri Lakshminarsimha Industries)", font=("Arial", 8), foreground="gray").pack(anchor=tk.W)
        
        # Tally Financial Year
        ttk.Label(main_frame, text="Tally Financial Year:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.tally_year_entry = ttk.Entry(main_frame, width=70)
        self.tally_year_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(main_frame, text="Format: 2025-26 or 2025-2026", font=("Arial", 8), foreground="gray").pack(anchor=tk.W)
        
        # Printer Name
        ttk.Label(main_frame, text="Printer Name (optional):", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.printer_entry = ttk.Entry(main_frame, width=70)
        self.printer_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(main_frame, text="Leave blank for default printer", font=("Arial", 8), foreground="gray").pack(anchor=tk.W)
        
        # Certificate Path
        cert_frame = ttk.Frame(main_frame)
        cert_frame.pack(fill=tk.X, pady=(10, 5))
        ttk.Label(cert_frame, text="Certificate (.pfx) Path (optional):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        cert_input_frame = ttk.Frame(cert_frame)
        cert_input_frame.pack(fill=tk.X, pady=(5, 0))
        self.cert_entry = ttk.Entry(cert_input_frame, width=55)
        self.cert_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(cert_input_frame, text="Browse", command=self.browse_cert).pack(side=tk.LEFT, padx=(5, 0))
        
        # Certificate Password
        ttk.Label(main_frame, text="Certificate Password:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        self.cert_pass_entry = ttk.Entry(main_frame, width=70, show="*")
        self.cert_pass_entry.pack(fill=tk.X)
        
        # Status
        self.status_label = ttk.Label(main_frame, text="", font=("Arial", 9), foreground="blue")
        self.status_label.pack(pady=10)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=15)
        
        ttk.Button(button_frame, text="💾 Save Configuration", command=self.save_config, width=20).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔧 Test Connection", command=self.test_tally, width=20).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🚀 Install Service", command=self.install_service, width=20).pack(side=tk.LEFT, padx=5)
    
    def toggle_password(self):
        if self.show_password_var.get():
            self.password_entry.config(show="")
        else:
            self.password_entry.config(show="*")
    
    def browse_cert(self):
        filename = filedialog.askopenfilename(
            title="Select Certificate File",
            filetypes=[("PFX files", "*.pfx"), ("All files", "*.*")]
        )
        if filename:
            self.cert_entry.delete(0, tk.END)
            self.cert_entry.insert(0, filename)
    
    def load_current_config(self):
        self.token_entry.insert(0, self.config.get("bot_token", ""))
        
        user_ids = self.config.get("allowed_user_ids", [])
        self.userids_entry.insert(0, ", ".join(map(str, user_ids)))
        
        self.tally_url_entry.insert(0, self.config.get("tally_url", "http://localhost:9000"))
        self.tally_company_entry.insert(0, self.config.get("tally_company", "Sri Lakshminarsimha Industries"))
        self.tally_year_entry.insert(0, self.config.get("tally_financial_year", "2025-26"))
        self.printer_entry.insert(0, self.config.get("printer_name", ""))
        
        cert_path = self.config.get("paths", {}).get("cert_path", "")
        self.cert_entry.insert(0, cert_path)
    
    def save_config(self):
        try:
            token = self.token_entry.get().strip()
            if not token:
                messagebox.showerror("Error", "Bot token is required!")
                return
            
            userids_text = self.userids_entry.get().strip()
            if not userids_text:
                messagebox.showerror("Error", "At least one user ID is required!")
                return
            
            user_ids = [int(uid.strip()) for uid in userids_text.split(",")]
            
            password = self.password_entry.get()
            if not password:
                messagebox.showerror("Error", "Password is required!")
                return
            
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            self.config["bot_token"] = token
            self.config["password_sha256"] = password_hash
            self.config["allowed_user_ids"] = user_ids
            self.config["tally_url"] = self.tally_url_entry.get().strip()
            self.config["tally_company"] = self.tally_company_entry.get().strip()
            self.config["tally_financial_year"] = self.tally_year_entry.get().strip()
            self.config["printer_name"] = self.printer_entry.get().strip()
            
            cert_path = self.cert_entry.get().strip()
            if cert_path:
                self.config["paths"]["cert_path"] = cert_path
            
            cert_password = self.cert_pass_entry.get()
            if cert_password:
                os.environ["CERT_PASSWORD"] = cert_password
                # Save to .env file
                env_path = os.path.join(os.path.dirname(__file__), ".env")
                with open(env_path, "w") as f:
                    f.write(f"CERT_PASSWORD={cert_password}\n")
            
            # Create directories
            for key in ["base", "temp", "archive", "logs", "certs"]:
                path = self.config["paths"].get(key)
                if path:
                    os.makedirs(path, exist_ok=True)
            
            # Save config
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=2)
            
            self.status_label.config(text="✅ Configuration saved successfully!", foreground="green")
            messagebox.showinfo("Success", "Configuration saved!\n\nYou can now start the bot service.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save configuration:\n{str(e)}")
    
    def test_tally(self):
        try:
            import requests
            url = self.tally_url_entry.get().strip()
            
            test_xml = """
<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <EXPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Company</REPORTNAME>
      </REQUESTDESC>
    </EXPORTDATA>
  </BODY>
</ENVELOPE>
""".strip()
            
            response = requests.post(url, data=test_xml.encode("utf-8"), headers={"Content-Type": "text/xml"}, timeout=5)
            
            if response.ok:
                messagebox.showinfo("Success", "✅ Connected to Tally successfully!")
                self.status_label.config(text="✅ Tally connection OK", foreground="green")
            else:
                messagebox.showerror("Error", f"Tally returned status {response.status_code}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to connect to Tally:\n{str(e)}\n\nMake sure:\n1. Tally is running\n2. F12 → HTTP Server is enabled\n3. Port is set to 9000")
    
    def install_service(self):
        try:
            # Check if running as admin
            import ctypes
            if not ctypes.windll.shell32.IsUserAnAdmin():
                messagebox.showwarning("Admin Required", "Please run this application as Administrator to install the service.")
                return
            
            # Save config first
            self.save_config()
            
            python_exe = sys.executable
            main_py = os.path.join(os.path.dirname(__file__), "main.py")
            
            result = messagebox.askyesno(
                "Install Windows Service",
                f"This will install TallyBot as a Windows service using NSSM.\n\n"
                f"Python: {python_exe}\n"
                f"Script: {main_py}\n\n"
                f"Make sure NSSM is installed and in PATH.\n\nContinue?"
            )
            
            if result:
                # Install service using NSSM
                subprocess.run(
                    ["nssm", "install", "TallyBot", python_exe, main_py],
                    check=True,
                    capture_output=True
                )
                
                # Set environment variable for cert password
                cert_password = self.cert_pass_entry.get()
                if cert_password:
                    subprocess.run(
                        ["nssm", "set", "TallyBot", "AppEnvironmentExtra", f"CERT_PASSWORD={cert_password}"],
                        check=True
                    )
                
                # Set to auto-start
                subprocess.run(["nssm", "set", "TallyBot", "Start", "SERVICE_AUTO_START"], check=True)
                
                # Start service
                subprocess.run(["nssm", "start", "TallyBot"], check=True)
                
                messagebox.showinfo("Success", "✅ Service installed and started!\n\nThe bot will now run in the background and start automatically on boot.")
                self.status_label.config(text="✅ Service installed", foreground="green")
                
        except FileNotFoundError:
            messagebox.showerror("Error", "NSSM not found!\n\nDownload from: https://nssm.cc/download\nExtract and add to PATH.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to install service:\n{str(e)}")


def main():
    root = tk.Tk()
    app = TallyBotSetup(root)
    root.mainloop()


if __name__ == "__main__":
    main()
