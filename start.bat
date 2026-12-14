@echo off
cd /d "%~dp0"
start "Gain Harvester" /min python -m gain_harvester %*
