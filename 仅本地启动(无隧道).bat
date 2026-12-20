@echo off
chcp 65001 >nul
title 反重力 x 本地协作中枢（无隧道）
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-hub.ps1" -NoTunnel
pause
