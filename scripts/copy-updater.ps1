param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path "$Destination\scripts","$Destination\tests\fixtures" | Out-Null
foreach ($file in 'patch.py','paste.py','v8-crate.py','update.py','build.ps1','amber_style.rs','amber_picker.rs') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination "$Destination\scripts" -Force
}
Copy-Item -LiteralPath "$PSScriptRoot\..\tests\probe.py" -Destination "$Destination\tests" -Force
Copy-Item -LiteralPath "$PSScriptRoot\..\tests\fixtures\appearance.json" -Destination "$Destination\tests\fixtures" -Force
