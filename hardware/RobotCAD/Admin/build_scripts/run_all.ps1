# run_all.ps1 - rebuild RoamView CAD and outputs
$ErrorActionPreference = 'Stop'
$dir = "C:\Users\sanom\OneDrive - Concordia University - Canada\ENGR 490  - Capstone\RoamView\hardware\RobotCAD\Admin\build_scripts"
Set-Location $dir

$scripts = @(
    'build_500_cots.py',
    'build_300_printed.py',
    'build_100_assemblies.py',
    'bom.py',
    'bom_purpose.py',
    'hand_calcs.py',
    'fea.py',
    'bay_video.py'
)

foreach ($s in $scripts) {
    Write-Host "`n=== Running $s ===" -ForegroundColor Cyan
    $t = Measure-Command { python $s | Out-Host }
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAILED: $s (exit $LASTEXITCODE)" -ForegroundColor Red
        exit $LASTEXITCODE
    }
    Write-Host ("OK: {0} ({1:N0}s)" -f $s, $t.TotalSeconds) -ForegroundColor Green
}

Write-Host "`nAll scripts finished." -ForegroundColor Green