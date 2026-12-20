param(
    [int]$Port = 8787,
    [switch]$NoTunnel,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $Root '.venv\Scripts\python.exe'
$DataDir = Join-Path $Root 'data'
$ServerLog = Join-Path $DataDir 'server.log'

if (!(Test-Path $DataDir)) {
    New-Item -ItemType Directory -Path $DataDir -Force | Out-Null
}

if (!(Test-Path $PythonExe)) {
    Write-Host '[错误] 未找到虚拟环境 .venv，请先在目录内运行: uv sync' -ForegroundColor Red
    exit 1
}

function Test-HubHealth([int]$p) {
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$p/health" -TimeoutSec 2
        return [bool]$resp.ok
    } catch {
        return $false
    }
}

$ServerProc = $null

try {
    Write-Host '============================================================' -ForegroundColor Cyan
    Write-Host '  反重力 x Gemini 多 Agent 协作中枢 (collab-hub-mcp)' -ForegroundColor Cyan
    Write-Host '============================================================' -ForegroundColor Cyan

    # Clean up any leftover old collab_hub_mcp processes from previous window close
    $oldProcs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -match '^python' -and $_.CommandLine -match 'collab_hub_mcp' -and $_.ProcessId -ne $PID
    }
    if ($oldProcs) {
        Write-Host "[1/2] 清理残留的旧版后台进程，确保加载最新界面与代码..." -ForegroundColor Yellow
        foreach ($op in $oldProcs) {
            Stop-Process -Id $op.ProcessId -Force -ErrorAction SilentlyContinue
        }
        Start-Sleep -Milliseconds 600
    }

    Write-Host "[1/2] 正在启动本机协作中枢 (127.0.0.1:$Port)..." -ForegroundColor Yellow
    $ServerProc = Start-Process -FilePath $PythonExe `
        -ArgumentList @('-m', 'collab_hub_mcp', '--host', '127.0.0.1', '--port', "$Port") `
        -WorkingDirectory $Root `
        -RedirectStandardOutput $ServerLog `
        -RedirectStandardError (Join-Path $DataDir 'server.err.log') `
        -WindowStyle Hidden `
        -PassThru

    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 500
        if (Test-HubHealth -p $Port) { $ready = $true; break }
        if ($ServerProc.HasExited) {
            Write-Host '[错误] 协作中枢启动失败，日志如下：' -ForegroundColor Red
            if (Test-Path (Join-Path $DataDir 'server.err.log')) {
                Get-Content (Join-Path $DataDir 'server.err.log')
            }
            exit 1
        }
    }
    if (-not $ready) {
        throw '协作中枢启动超时'
    }
    Write-Host "[1/2] 本机协作中枢已就绪：http://127.0.0.1:$Port/" -ForegroundColor Green

    if (-not $NoBrowser) {
        Start-Process "http://127.0.0.1:$Port/"
    }

    if (-not $NoTunnel) {
        Write-Host '提示：保持本窗口开启即可维持协作台与 HTTPS 隧道在线；按 Ctrl+C 或关闭窗口自动退出。' -ForegroundColor DarkGray
        & $PythonExe -m collab_hub_mcp.tunnel_runner $Port
    } else {
        Write-Host "[2/2] 纯本地模式已启动：http://127.0.0.1:$Port/" -ForegroundColor Green
        Write-Host '提示：保持本窗口开启即可维持协作台在线；按 Ctrl+C 或关闭窗口自动退出。' -ForegroundColor DarkGray
        while ($true) {
            Start-Sleep -Seconds 2
            if ($ServerProc -and $ServerProc.HasExited) { break }
        }
    }
} finally {
    Write-Host "`n正在停止协作中枢..." -ForegroundColor Yellow
    if ($ServerProc -and -not $ServerProc.HasExited) {
        Stop-Process -Id $ServerProc.Id -Force -ErrorAction SilentlyContinue
    }
}
