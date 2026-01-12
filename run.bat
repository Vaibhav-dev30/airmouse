@echo off
if not exist hand_landmarker.task (
    echo Downloading Hand Landmarker Model...
    python download_model.py
)
echo Installing requirements...
pip install -r requirements.txt
echo Starting Antigravity Air Mouse...
python main.py
pause
