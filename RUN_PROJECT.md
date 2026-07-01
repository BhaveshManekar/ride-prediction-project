# Run Ride-Sharing Project

## 1. Open PowerShell

## 2. Go to the project folder
```powershell
cd C:\Users\bhave\Desktop\ride-sharing-project
```

## 3. Activate the virtual environment
```powershell
. .\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned -Force
. .\venv\Scripts\Activate.ps1
```

## 4. Upgrade pip
```powershell
python -m pip install --upgrade pip
```

## 5. Install dependencies
```powershell
python -m pip install -r requirements.txt
```

## 6. Initialize MongoDB data
```powershell
python init_mongodb.py
```

This will create the database `ride_forecast_db` and the required collections.

## 7. Start the Flask app
```powershell
python website.py
```

## 8. Open the app in your browser

Go to:
```
http://127.0.0.1:5000
```

Login using:
- username: `admin`
- password: `admin123`

## 9. Optional: View data in MongoDB Compass

Use this connection string:
```
mongodb://localhost:27017
```

Then open database `ride_forecast_db` and inspect collections:
- `users`
- `forecast_logs`
- `driver_allocations`

## Alternate shell

If you use Command Prompt (cmd.exe):
```cmd
cd C:\Users\bhave\Desktop\ride-sharing-project
venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python init_mongodb.py
python website.py
```

If you use Git Bash:
```bash
cd /c/Users/bhave/Desktop/ride-sharing-project
source venv/Scripts/activate
python -m pip install -r requirements.txt
python init_mongodb.py
python website.py
```

## Notes
- If the app gives a template error, confirm you are in the project folder and start the app with `python website.py`.
- If MongoDB is not running, start the service with:
```powershell
Start-Service -Name MongoDB
```
