@echo off
chcp 65001 >nul
title 反重力 x Gemini 多 Agent 协作中枢
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-hub.ps1"
pause
