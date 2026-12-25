param([switch]$Bare)
$ErrorActionPreference = 'Stop'
$pilotRoot = $PSScriptRoot
$repoRoot = (Resolve-Path (Join-Path $pilotRoot '../../..')).Path
$pilotPython = Join-Path $repoRoot '.venv/Scripts/python.exe'
Set-Location -LiteralPath $pilotRoot
& $pilotPython -X utf8 (Join-Path $pilotRoot 'manage.py') start
if ($LASTEXITCODE -ne 0) { throw 'Dedicated Blender startup failed.' }
$pilotConfig = if ($Bare) { Join-Path $pilotRoot 'bare.mcp.json' } else { Join-Path $pilotRoot '.mcp.json' }
& claude --strict-mcp-config --mcp-config $pilotConfig --settings (Join-Path $pilotRoot 'host-settings.json')
