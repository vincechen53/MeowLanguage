$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Install 64-bit Python 3.12 first (winget install -e --id Python.Python.3.12), then reopen PowerShell.'
}
function Invoke-Checked { param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Setup command failed (exit $LASTEXITCODE)." }
}
Invoke-Checked 'py' @('-3.12','-m','venv','.venv')
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
Invoke-Checked $python @('-m','pip','install','--upgrade','pip')
Invoke-Checked $python @('-m','pip','install','torch','--index-url','https://download.pytorch.org/whl/cpu')
Invoke-Checked $python @('-m','pip','install','-r','requirements.txt')
Invoke-Checked $python @('-m','unittest','-v','test_service')
Write-Host 'Setup complete. Run .\.venv\Scripts\python.exe start.py'