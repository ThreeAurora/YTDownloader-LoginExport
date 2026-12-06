# -*- coding: utf-8 -*-
# 验证 yt-dlp 能解析问题视频；退出码 0 表示通过。
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$ytdlp = Join-Path $env:USERPROFILE ".ytDownloader\ytdlp.exe"
$cookies = Join-Path $env:USERPROFILE ".ytDownloader\cookies.txt"
$node = Join-Path $root "resources\app\node.exe"

if (-not (Test-Path -LiteralPath $ytdlp)) { throw "yt-dlp 不存在：$ytdlp" }
if (-not (Test-Path -LiteralPath $node)) { throw "内置 node.exe 不存在：$node" }

& $ytdlp --version
& $ytdlp --cookies $cookies --js-runtime "node:$node" --simulate --no-warnings `
    --print "%(title)s | %(duration)s" "https://www.youtube.com/watch?v=qX2GsMj7154"

if ($LASTEXITCODE -ne 0) { throw "yt-dlp 解析失败（退出码 $LASTEXITCODE）" }
Write-Output "OK"
