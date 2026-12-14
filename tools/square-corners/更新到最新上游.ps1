<#
  把「直角界面」重建到最新上游之上。上游更新后跑这一个脚本即可。

  用法（PowerShell）：
      .\更新到最新上游.ps1                 # 只重建分支，不启动程序
      .\更新到最新上游.ps1 -Run            # 重建完直接 cargo run
      .\更新到最新上游.ps1 -Repo D:\src\rustyfiles

  原理：改动分两层。core-square-corners.patch 是开关本身（几个文件，手工写的）；
  其余 80 个文件的圆角改写由 normalize_corners.py 现场重新生成。
  所以更新时永远是「拉最新上游 → 打核心补丁 → 跑脚本」，不跟历史冲突纠缠。
#>
param(
    [string]$Repo = (Join-Path $PSScriptRoot "rustyfiles"),
    [switch]$Run
)

$ErrorActionPreference = "Stop"
$patch  = Join-Path $PSScriptRoot "core-square-corners.patch"
$delta  = Join-Path $PSScriptRoot "delta-square-extras.patch"
$brand  = Join-Path $PSScriptRoot "branding-square.patch"
$normal = Join-Path $PSScriptRoot "normalize_corners.py"

function Fail($msg) { Write-Host "`n× $msg" -ForegroundColor Red; exit 1 }

if (-not (Test-Path $Repo)) { Fail "找不到仓库：$Repo（用 -Repo 指定 rustyfiles 目录）" }
Set-Location $Repo

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Fail "没装 git：winget install Git.Git" }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { Fail "没装 Python：winget install Python.Python.3.12" }

if (git status --porcelain) { Fail "工作区有未提交的改动，先 commit 或 stash 再跑" }

Write-Host "→ 拉取上游 gelenmedya/rustyfiles" -ForegroundColor Cyan
if (-not (git remote | Select-String -SimpleMatch "upstream")) {
    git remote add upstream https://github.com/gelenmedya/rustyfiles.git
}
git fetch upstream --prune
$head = git rev-parse --short upstream/main
Write-Host "  上游最新：$head"

Write-Host "→ 以它为基重建 square-corners 分支" -ForegroundColor Cyan
git checkout -B square-corners upstream/main | Out-Null

Write-Host "→ 打核心补丁（开关本身）" -ForegroundColor Cyan
git apply --3way $patch
if ($LASTEXITCODE -ne 0) {
    Write-Host "`n核心补丁有冲突。上游改到了这几个文件之一：" -ForegroundColor Yellow
    Write-Host "  theme.rs / settings.rs / settings_view.rs / window.rs / glass.rs / rtl_markdown.rs / i18n_en.rs"
    Write-Host "手工合并办法：git apply --reject $patch  →  改冲突文件（找 .rej）→ git add -A 后重跑本脚本的后面两步" -ForegroundColor Yellow
    exit 2
}

Write-Host "→ 重新生成圆角改写并补翻译" -ForegroundColor Cyan
python $normal .

if (Test-Path $delta) {
    Write-Host "→ 打附加补丁（默认直角、便携数据、镜片直角）" -ForegroundColor Cyan
    git apply --3way $delta
    if ($LASTEXITCODE -ne 0) { Fail "附加补丁有冲突：手工合并（git apply --reject $delta，改 .rej）后重跑" }
}

if (Test-Path $brand) {
    Write-Host "→ 打品牌补丁（季节装饰文案、小尺寸图标）" -ForegroundColor Cyan
    git apply --3way $brand
    if ($LASTEXITCODE -ne 0) { Fail "品牌补丁有冲突：手工合并（git apply --reject $brand，改 .rej）后重跑" }
}

Write-Host "→ 提交" -ForegroundColor Cyan
git add -A
$ident = @()
if (-not (git config user.email)) { $ident = @('-c','user.name=square corners','-c','user.email=square@localhost') }
git @ident commit -m "Settings > Appearance: square corners, rebuilt on upstream $(git rev-parse --short upstream/main)" | Out-Null
Write-Host "`n✓ 完成：分支 square-corners（基于 $head）" -ForegroundColor Green

if ($Run) {
    Write-Host "→ 启动" -ForegroundColor Cyan
    cargo run -p rf-app --bin rustyfiles -- C:\
}
