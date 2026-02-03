@echo off
D:
cd D:\capstone\neurocast_dt\dashboard
echo Starting npm install... > D:\capstone\npm_progress.txt
npm install >> D:\capstone\npm_progress.txt 2>&1
echo Finished npm install. >> D:\capstone\npm_progress.txt
