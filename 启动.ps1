# 言影 YanYing 一键启动：WSL + LatentSync(口型) + IndexTTS-2/edge-tts(配音)
$ErrorActionPreference = "Stop"
$env:WSL_UTF8 = 1
$url = "http://127.0.0.1:7860/"

function Test-Server {
  try {
    $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 4
    return ($r.StatusCode -eq 200)
  } catch { return $false }
}

Write-Host "检查服务状态..." -ForegroundColor Cyan
if (-not (Test-Server)) {
  Write-Host "服务未运行，正在启动（首次约需 8 秒）..." -ForegroundColor Yellow
  Start-Process -FilePath "wsl.exe" -ArgumentList '-d','Ubuntu-22.04','-u','root','--','bash','/mnt/f/Aigc/yanying/serve.sh' -WindowStyle Hidden
  $ok = $false
  for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep 1
    if (Test-Server) { $ok = $true; break }
  }
  if (-not $ok) {
    Write-Host "启动失败，日志看这里：\\wsl.localhost\Ubuntu-22.04\mnt\f\Aigc\yanying\server.log" -ForegroundColor Red
    exit 1
  }
}

Write-Host "服务已就绪：$url" -ForegroundColor Green
Start-Process $url
Write-Host ""
Write-Host "用法：网页里 选视频 → 粘文案 → 选音色 → 开始生成" -ForegroundColor Gray
Write-Host "成片保存在 F:\Aigc\ui_data\outputs\" -ForegroundColor Gray
Write-Host "关闭服务：wsl -d Ubuntu-22.04 -u root -- pkill -f app.py" -ForegroundColor DarkGray