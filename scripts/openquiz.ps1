#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Cross-platform PowerShell (pwsh 7+ and Windows PowerShell 5.1) launcher for OpenQuizForge CLI.
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvWin = Join-Path $RepoRoot '.venv\Scripts\python.exe'
$VenvUnix = Join-Path $RepoRoot '.venv/bin/python'

if (Test-Path $VenvWin) {
    $PythonBin = $VenvWin
} elseif (Test-Path $VenvUnix) {
    $PythonBin = $VenvUnix
} else {
    $PythonBin = 'python'
}

& $PythonBin -m openquizforge.cli @args
exit $LASTEXITCODE
