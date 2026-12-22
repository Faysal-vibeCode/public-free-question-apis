#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Stage (optional), commit (optional), and push OpenQuizForge changes to GitHub (origin) using Git Credential Manager.
#>
param(
    [string]$Message = "",
    [switch]$AutoCommit
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Clear IDE askpass overrides so Git uses Git Credential Manager with full repo permissions
$env:GIT_ASKPASS = ""
$env:VSCODE_GIT_ASKPASS_NODE = ""
$env:VSCODE_GIT_ASKPASS_MAIN = ""

$RepoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $RepoRoot
try {
    if ($Message -or $AutoCommit) {
        $status = git status --porcelain
        if ($status) {
            git add -A
            $commitMsg = if ($Message) { $Message } else { "chore: sync workspace changes ($(Get-Date -Format 'yyyy-MM-dd HH:mm'))" }
            $env:OPENQUIZ_SKIP_AUTO_PUSH = "1"
            git commit -m $commitMsg
            $env:OPENQUIZ_SKIP_AUTO_PUSH = "0"
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }

    git push -u origin HEAD
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
