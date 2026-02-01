# Tally Telegram Invoice Bot

Simple Telegram bot for Tally Prime invoice creation with PDF signing and approval workflow (no AI/LLM).

## Quick Start

1. **Install Python 3.10+** (already done with env at `D:\VENV\gpu_torch`)

2. **Install dependencies:**

```powershell
& D:\VENV\gpu_torch\Scripts\Activate.ps1
pip install -r requirements.txt
```

3. **Create Telegram bot:**
   - Message @BotFather on Telegram
   - `/newbot` → Follow prompts
   - Copy the bot token

4. **Enable Tally HTTP server:**
   - Open Tally Prime
   - Press **F12** → Configure → **HTTP Server** → Set to **Yes**
   - Port: **9000**

5. **Configure the bot:**
   
   Edit `config.json`:
   ```json
   {
     "bot_token": "YOUR_BOT_TOKEN_FROM_BOTFATHER",
     "password_sha256": "YOUR_PASSWORD_HASH",
     "allowed_user_ids": [YOUR_TELEGRAM_USER_ID],
     "tally_company": "Sri Lakshminarsimha Industries",
     "tally_financial_year": "2025-26",
     "printer_name": "",
     "allowed_items": [
       "Vijaykrishna Idli Rawa",
       "Veer Idli Rawa",
       "Veena Idli Rawa"
     ]
   }
   ```

6. **Generate password hash:**

```powershell
python -c "import hashlib; print(hashlib.sha256(b'your_password').hexdigest())"
```

7. **Get your Telegram user ID:**
   - Message @userinfobot on Telegram
   - Copy the ID number

8. **Set certificate password** (if using PDF signing):

```powershell
$env:CERT_PASSWORD = "your_cert_password"
```

9. **Run the bot:**

```powershell
& D:\VENV\gpu_torch\Scripts\Activate.ps1
python main.py
```

## Usage

1. Start conversation: `/start`
2. Enter password
3. Enter company name: `ABC Traders`
4. Enter items (one per line):
   ```
   Vijaykrishna Idli Rawa 50 kg @ 40
   Veer Idli Rawa 100 kg @ 30
   Veena Idli Rawa 20 L @ 35
   ```
5. Bot creates invoice in Tally, sends PDF
6. Click **✅ Approve & Print** or **❌ Reject**

## Windows Service (NSSM)

```powershell
nssm install TallyBot "D:\\VENV\\gpu_torch\\Scripts\\python.exe" "D:\\Ongoing\\Automation\\main.py"
nssm set TallyBot AppEnvironmentExtra CERT_PASSWORD=your_cert_password
nssm start TallyBot
```

## Testing

```powershell
& D:\VENV\gpu_torch\Scripts\Activate.ps1
python -m pytest tests\test_parser.py -v
```

## Notes
- Only 3 products allowed: **Vijaykrishna, Veer, Veena Idli Rawa**
- Tally must run on `http://localhost:9000`
- Signed PDFs: `C:\TallyBot\temp`
- Archived: `C:\TallyBot\archive\{year}\{month}`
- Logs: `C:\TallyBot\logs\service.log`
- One invoice at a time (no concurrency)
