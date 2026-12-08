# 文字 → 数字人说话视频
# 用法:
#   .\t2v.ps1 -Video "F:\v.mp4" -Text "要说的话"
#   .\t2v.ps1 -Video "F:\v.mp4" -Text "F:\稿子.txt" -Voice zh-CN-YunxiNeural -Rate "+10%"
# 音色: zh-CN-XiaoxiaoNeural(女·温柔) zh-CN-XiaoyiNeural(女·活泼) zh-CN-YunxiNeural(男·阳光)
#       zh-CN-YunyangNeural(男·播音) zh-CN-YunjianNeural(男·激情) zh-CN-YunxiaNeural(男·童声)
param(
  [Parameter(Mandatory = $true)][string]$Video,
  [Parameter(Mandatory = $true)][string]$Text,
  [string]$Voice = "zh-CN-XiaoxiaoNeural",
  [string]$Out,
  [string]$Rate = "+0%"
)
$Video = $Video -replace '\\', '/'
if (Test-Path -LiteralPath $Text) { $Text = $Text -replace '\\', '/' }
if ($Out) { $Out = $Out -replace '\\', '/' }

$a = @($Video, $Text, $Voice)
if ($Out) { $a += $Out }
$a += $Rate
$env:WSL_UTF8 = 1
# LatentSync 与本项目同级，按脚本自身位置推导，换盘符不用改
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent $here
$wslRepo = "/mnt/$($repo.Substring(0,1).ToLower())" + ($repo.Substring(2) -replace '\\', '/')
wsl -d Ubuntu-22.04 -u root -- bash "$wslRepo/LatentSync/t2v.sh" @a
if ($LASTEXITCODE -ne 0) { Write-Host "失败，退出码 $LASTEXITCODE" -ForegroundColor Red }