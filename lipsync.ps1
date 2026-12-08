# 口型同步（LatentSync 1.5 / RTX 5060 Ti）
# 用法: .\lipsync.ps1 -Video "F:\v.mp4" -Audio "F:\a.wav" [-Out "F:\out.mp4"]
param(
  [Parameter(Mandatory = $true)][string]$Video,
  [Parameter(Mandatory = $true)][string]$Audio,
  [string]$Out
)
# WSL 会吞掉反斜杠，先统一成正斜杠
$Video = $Video -replace '\\', '/'
$Audio = $Audio -replace '\\', '/'
if ($Out) { $Out = $Out -replace '\\', '/' }

$a = @($Video, $Audio)
if ($Out) { $a += $Out }
$env:WSL_UTF8 = 1
wsl -d Ubuntu-22.04 -u root -- bash /mnt/f/Aigc/LatentSync/run.sh @a
if ($LASTEXITCODE -ne 0) { Write-Host "推理失败，退出码 $LASTEXITCODE" -ForegroundColor Red }