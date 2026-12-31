param(
    [string]$Name = "未填写",
    [string]$Python = "python"
)

$ErrorActionPreference = "SilentlyContinue"

$os = Get-CimInstance Win32_OperatingSystem
$osText = if ($os) { "$($os.Caption) $($os.Version)" } else { "$env:OS" }

function Run-Text([scriptblock]$Block) {
    try { (& $Block 2>&1 | Out-String).Trim() } catch { "未安装/不可用" }
}

$pyVersion = Run-Text { & $Python --version }
$pipVersion = Run-Text { & $Python -m pip --version }
$deps = Run-Text {
    & $Python -c "import sqlite3; import importlib.metadata as m; print('sqlite=' + sqlite3.sqlite_version); print('flask=' + m.version('flask')); print('apscheduler=' + m.version('apscheduler'))"
}
$git = Run-Text { & git --version }
$node = Run-Text { & node --version }
$npm = Run-Text { & npm --version }
if ($npm -match "禁止运行脚本|running scripts is disabled") { $npm = "被 PowerShell 执行策略拦截" }

$flask = "未安装"
$aps = "未安装"
$sqlite = "未知"
foreach ($line in ($deps -split "`r?`n")) {
    if ($line -match '^sqlite=(.+)$') { $sqlite = $Matches[1] }
    if ($line -match '^flask=(.+)$') { $flask = $Matches[1] }
    if ($line -match '^apscheduler=(.+)$') { $aps = $Matches[1] }
}

$pipShort = if ($pipVersion -match 'pip\s+([0-9.]+)') { "pip " + $Matches[1] } else { $pipVersion }

"姓名：$Name"
"系统：$osText ($env:PROCESSOR_ARCHITECTURE)"
"Python：$pyVersion"
"pip：$pipVersion"
"Flask：$flask | APScheduler：$aps | SQLite：$sqlite"
"Git：$git"
"Node：$node | npm：$npm"
""
"--- 复制这一行填进《SRTP_经费台账与四人环境核对.xlsx》的「四人环境核对」表 ---"
"| $Name | $osText | $pyVersion | $pipShort | Flask $flask / APS $aps / SQLite $sqlite | $git | $node | 待补 |"
