@echo off
echo ==========================================
echo   SmartGrade - Installation Script
echo ==========================================
echo.

echo Step 1: Setting up Backend...
echo ==========================================
cd server

echo Creating Python virtual environment...
python -m venv venv

echo Activating virtual environment...
call venv\Scripts\activate

echo Installing Python dependencies...
pip install -r requirements.txt

echo.
echo Backend setup complete!
echo.
echo IMPORTANT: Please configure server/.env file with your API keys before running!
echo.

cd ..

echo Step 2: Setting up Frontend...
echo ==========================================
cd client

echo Installing Node.js dependencies...
call npm install

echo.
echo Frontend setup complete!
echo.

cd ..

echo ==========================================
echo   Installation Complete!
echo ==========================================
echo.
echo Next Steps:
echo 1. Configure server/.env file with your API keys
echo 2. Start MongoDB (if using local instance)
echo 3. Run start-backend.bat to start the backend
echo 4. Run start-frontend.bat to start the frontend
echo 5. Navigate to http://localhost:5173
echo.
echo See README.md for detailed setup instructions.
echo.
pause
