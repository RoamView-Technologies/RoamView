# run_all.ps1 - rebuild whatever the last design change affects (see rebuild.py --help)
#   powershell -ExecutionPolicy Bypass -File run_all.ps1 [--dry-run] [--only dock] [--all] ...
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
& (Join-Path $here '..\.venv\Scripts\python.exe') (Join-Path $here 'rebuild.py') @args
exit $LASTEXITCODE
