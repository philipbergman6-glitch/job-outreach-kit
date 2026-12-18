# The PowerShell tool's PreToolUse hook (Windows): runs guard.py with the first Python 3.9+ among
# python, py -3, python3. With none yet (onboarding installs it), a plain check of the same names,
# so the commands that install Python still run. Exit 2 blocks.
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
# Stdin is read, and Python's stdin written, in the console input encoding: UTF-8 without a byte
# order mark, so non-ASCII text survives and no BOM goes ahead of the JSON (guard.py tolerates one).
try { [Console]::InputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
$in = [Console]::In.ReadToEnd()
$guard = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'guard.py'
foreach ($p in @(@('python'), @('py', '-3'), @('python3'))) {
    $exe = $p[0]
    $pre = @($p | Select-Object -Skip 1)
    if (-not (Get-Command $exe -CommandType Application -ErrorAction SilentlyContinue)) { continue }
    & $exe @pre -c 'import sys; sys.exit(sys.version_info < (3, 9))' *> $null
    if ($LASTEXITCODE -ne 0) { continue }  # the Microsoft Store stub, or a Python too old
    $in | & $exe @pre $guard
    exit $LASTEXITCODE
}
if ($in -match '(^|[^\w$])\.env([^\w.-]|$)|preview\.html|pending\.json|approval\.json|sent\.json|drafted\.json') {
    [Console]::Error.WriteLine('kit guard: no Python 3.9+ found, so a plain check ran: this command names the secrets file or a file of the green light, which you never open (AGENTS.md). Install Python first (flow/tools.md, section Python setup).')
    exit 2
}
exit 0
