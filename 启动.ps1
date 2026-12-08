# 言影 YanYing 一键启动：WSL + LatentSync(口型) + IndexTTS-2/edge-tts(配音)
# 路径全部按脚本自身位置推导，项目搬到哪个盘哪个目录都不用改
$ErrorActionPreference = "Stop"
$env:WSL_UTF8 = 1
$url = "http://127.0.0.1:7860/"

$here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$root  = Split-Path -Parent $here          # 工作目录（ui_data 在这一级）
$drive = $here.Substring(0, 1).ToLower()
$wslDir = "/mnt/$drive" + ($here.Substring(2) -replace '\\', '/')
$serve  = "$wslDir/serve.sh"
$logWin = Join-Path $here "server.log"
$outWin = Join-Path $root "ui_data\outputs"

function Test-Server {
  try {
    $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 4
    return ($r.StatusCode -eq 200)
  } catch { return $false }
}

Write-Host "检查服务状态..." -ForegroundColor Cyan
if (-not (Test-Server)) {
  Write-Host "服务未运行，正在启动（首次约需 8 秒）..." -ForegroundColor Yellow
  Start-Process -FilePath "wsl.exe" -ArgumentList '-d','Ubuntu-22.04','-u','root','--','bash',$serve -WindowStyle Hidden
  $ok = $false
  for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep 1
    if (Test-Server) { $ok = $true; break }
  }
  if (-not $ok) {
    Write-Host "启动失败，日志看这里：$logWin" -ForegroundColor Red
    exit 1
  }
}

Write-Host "服务已就绪：$url" -ForegroundColor Green
Start-Process $url
Write-Host ""
Write-Host "用法：网页里 选视频 → 粘文案 → 选音色 → 开始生成" -ForegroundColor Gray
Write-Host "成片保存在 $outWin" -ForegroundColor Gray
Write-Host "关闭服务：wsl -d Ubuntu-22.04 -u root -- pkill -f app.py" -ForegroundColor DarkGray