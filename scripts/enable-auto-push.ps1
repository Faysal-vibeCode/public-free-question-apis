#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Install the local Git post-commit hook that automatically pushes every commit to GitHub (origin).
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RepoRoot = Split-Path -Parent $PSScriptRoot
$HooksDir = Join-Path $RepoRoot '.git\hooks'
if (-not (Test-Path $HooksDir)) {
    throw "Git hooks directory not found at $HooksDir. Run 'git init' first."
}

$HookPath = Join-Path $HooksDir 'post-commit'
$HookContent = @'
#!/bin/sh
[ "${OPENQUIZ_SKIP_AUTO_PUSH:-0}" = "1" ] && exit 0
unset GIT_ASKPASS VSCODE_GIT_ASKPASS_NODE VSCODE_GIT_ASKPASS_MAIN
echo "[OpenQuizForge auto-push] Pushing commit to GitHub (origin)..."
git push -u origin HEAD || echo "[OpenQuizForge auto-push] Push skipped/failed (check GitHub login or network)."
'@

$Normalized = $HookContent.Replace("`r`n", "`n").TrimEnd() + "`n"
[System.IO.File]::WriteAllText($HookPath, $Normalized, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Installed Git post-commit auto-push hook at: $HookPath"
