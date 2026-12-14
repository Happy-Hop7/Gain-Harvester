@echo off
cd /d "%~dp0"
python demo\make_demo.py
start "Gain Harvester Demo" /min python -m gain_harvester --port 8766 --home demo
