# TallyBot Deployment Guide

## 📋 Prerequisites

1. **Windows Server/PC** where Tally runs
2. **Tally Prime 6.1** installed and running
3. **Python 3.10+** installed
4. **NSSM** (for Windows service) - Download: https://nssm.cc/download

## 🚀 Deployment Steps

### Option A: Deploy as Executable (Recommended for Production)

1. **On Your Laptop (Development Machine):**

   ```powershell
   # Install dependencies
   & D:\VENV\gpu_torch\Scripts\Activate.ps1
   pip install -r requirements.txt
   
   # Build executables
   .\build_exe.bat
   ```

2. **Copy to Server:**
   
   Create deployment package:
   ```
   TallyBot/
   ├── dist/
   │   ├── TallyBot_Setup.exe
   │   └── TallyBot_Monitor.exe
   ├── main.py
   ├── modules/
   ├── config.json
   ├── requirements.txt
   └── .env (optional, for cert password)
   ```

3. **On Server:**

   a. Extract files to `C:\TallyBot\`
   
   b. Install Python dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
   
   c. Run Setup Tool:
   ```powershell
   TallyBot_Setup.exe
   ```
   
   d. Configure:
      - Telegram Bot Token
      - Your User ID
      - Password
      - Certificate (optional)
      - Click "Save Configuration"
      - Click "Test Connection" to verify Tally
   
   e. Install as Windows Service (Run as Admin):
   ```powershell
   # Method 1: Using Setup Tool
   TallyBot_Setup.exe → Click "Install Service"
   
   # Method 2: Manual NSSM
   nssm install TallyBot "C:\Python310\python.exe" "C:\TallyBot\main.py"
   nssm set TallyBot AppEnvironmentExtra CERT_PASSWORD=your_cert_pass
   nssm set TallyBot Start SERVICE_AUTO_START
   nssm start TallyBot
   ```

### Option B: Deploy from Git (Development/Testing)

1. **Push to Git:**
   ```powershell
   git init
   git add .
   git commit -m "Initial TallyBot setup"
   git remote add origin YOUR_REPO_URL
   git push -u origin main
   ```

2. **On Server:**
   ```powershell
   cd C:\
   git clone YOUR_REPO_URL TallyBot
   cd TallyBot
   
   pip install -r requirements.txt
   python gui_setup.py
   ```

## 🎯 What You Need to Configure

### 1. Telegram Bot Token
- Open Telegram, message **@BotFather**
- Send `/newbot`
- Follow prompts to create bot
- Copy the token (looks like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 2. Telegram User ID
- Message **@userinfobot** on Telegram
- Copy your ID (looks like: `987654321`)

### 3. Password
- Choose a strong password
- Used for bot authentication
- Will be hashed with SHA-256

### 4. Tally Setup
- Open Tally Prime 6.1
- Press **F12** (Configure)
- Go to **Connectivity** → **HTTP Server**
- Set **Enable HTTP Server**: Yes
- Set **Port**: 9000
- Click **Accept**

### 5. Certificate (Optional - For PDF Signing)
- Place `.pfx` file in `C:\TallyBot\certs\signature.pfx`
- Set password in configuration
- If not available, bot will send unsigned PDFs

### 6. Printer (Optional)
- Leave blank to use default printer
- Or specify printer name from Windows

## 🖥️ System Tray Monitor

After installation, run `TallyBot_Monitor.exe` for:
- ✅ Start/Stop bot
- 📊 View real-time logs
- ⚙️ Quick access to configuration
- 🔔 Status notifications

Right-click tray icon:
- **Status**: View bot status
- **View Logs**: See real-time activity
- **Start/Stop Bot**: Control service
- **Configuration**: Open setup tool
- **Quit**: Exit monitor

## 🔧 Tally Connection Details

Based on your Tally 6.1 screenshot:
- **Version**: TallyPrime 6.1 (Silver Edition)
- **Server**: VEERS_PC:9999 (Connected to internet)
- **Local Port**: 9000 (for bot connection)
- **Company**: Will load on startup

Make sure:
1. Tally is running
2. Company is loaded
3. HTTP Server is enabled (F12)
4. Port 9000 is not blocked by firewall

## 📝 Testing

1. **Test Tally Connection:**
   ```powershell
   python -c "import requests; r = requests.post('http://localhost:9000', data='<ENVELOPE><HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER></ENVELOPE>'); print('OK' if r.ok else 'FAIL')"
   ```

2. **Test Parser:**
   ```powershell
   python -m pytest tests\test_parser.py -v
   ```

3. **Test Bot (Dry Run):**
   - Message your bot on Telegram: `/start`
   - Enter password
   - Enter company: `Test Company`
   - Enter items:
     ```
     Vijaykrishna Idli Rawa 50 kg @ 40
     Veer Idli Rawa 100 kg @ 30
     ```
   - Bot should create invoice and send PDF

## 🔒 Security Checklist

- ✅ Password is hashed (SHA-256)
- ✅ Only whitelisted Telegram users allowed
- ✅ 3 failed attempts = 1 hour block
- ✅ Only 3 specific products allowed
- ✅ Certificate password in environment variable
- ✅ Service runs as Windows service (no console)

## 📁 File Locations

```
C:\TallyBot\
├── temp\           # Temporary PDFs (auto-deleted)
├── archive\        # Archived signed PDFs
│   └── 2026\
│       └── 02\
├── logs\           # Service logs
│   └── service.log
└── certs\          # SSL certificates
    └── signature.pfx
```

## 🐛 Troubleshooting

### Bot not connecting to Tally
- Verify Tally is running
- Check F12 → HTTP Server → Enabled
- Test: `curl http://localhost:9000`
- Check firewall settings

### Certificate errors
- Verify .pfx file exists
- Check password is correct
- Test: Bot will send unsigned PDF if cert fails

### Service not starting
- Run as Administrator
- Check logs: `C:\TallyBot\logs\service.log`
- Verify Python path in NSSM config

### Parser errors
- Only 3 products allowed (case-insensitive)
- Format must be: `ItemName Qty Unit @ Rate`
- Example: `Veer Idli Rawa 50 kg @ 40`

## 🔄 Auto-Start on Boot

Service is configured to auto-start. To verify:
```powershell
nssm status TallyBot
# Should show: SERVICE_RUNNING

# To stop:
nssm stop TallyBot

# To restart:
nssm restart TallyBot

# To remove:
nssm remove TallyBot confirm
```

## 📞 Support

Check logs for errors:
- Service log: `C:\TallyBot\logs\service.log`
- View via System Tray: Right-click → View Logs

Common log patterns:
- `alive` - Health check (every 5 minutes)
- `Tally not running` - Start Tally
- `Invalid format` - Check item format
- `Certificate error` - Check cert path/password
