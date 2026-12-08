# 口型同步（LatentSync 1.5）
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
# LatentSync 与本项目同级，按脚本自身位置推导，换盘符不用改
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent $here
$wslRepo = "/mnt/$($repo.Substring(0,1).ToLower())" + ($repo.Substring(2) -replace '\\', '/')
wsl -d Ubuntu-22.04 -u root -- bash "$wslRepo/LatentSync/run.sh" @a
if ($LASTEXITCODE -ne 0) { Write-Host "推理失败，退出码 $LASTEXITCODE" -ForegroundColor Red }