$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$target = Join-Path $projectRoot "frontend"
$backup = Join-Path $projectRoot ("frontend_backup_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
$source = $PSScriptRoot

if (-not (Test-Path $target)) {
    throw "Frontend directory not found: $target"
}

Write-Host "Backing up current frontend to $backup"
Copy-Item $target $backup -Recurse -Force

Write-Host "Copying redesigned frontend files..."
Get-ChildItem $source -Force |
    Where-Object { $_.Name -notin @("install-redesign.ps1", "README.md") } |
    ForEach-Object {
        Copy-Item $_.FullName $target -Recurse -Force
    }

Write-Host "Redesign installed."
Write-Host "Next: cd frontend; npm install; npm run build; npm run dev"
