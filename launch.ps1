$ErrorActionPreference = 'Continue'
$probe = 'import tkinter as tk; root=tk.Tk(); root.withdraw(); root.destroy()'
$candidates = @(
    (Join-Path $PSScriptRoot '.venv/Scripts/python.exe'),
    'C:/Python314/python.exe',
    'C:/Users/alain/AppData/Local/Programs/Python/Python312/python.exe'
)

foreach ($python in $candidates) {
    if (-not (Test-Path -LiteralPath $python)) { continue }
    & $python -c $probe *> $null
    if ($LASTEXITCODE -eq 0) {
        & $python (Join-Path $PSScriptRoot 'main.py')
        exit $LASTEXITCODE
    }
}

throw 'No installed Python interpreter with a working Tk 8.6 runtime was found.'
