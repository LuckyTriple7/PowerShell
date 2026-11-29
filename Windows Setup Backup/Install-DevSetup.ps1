#requires -Version 5.1
<#
.SYNOPSIS
Installiert die Programme aus dev-programs.json auf einem frischen Windows, unabhängig von einer Sicherung.
.DESCRIPTION
Die Programme stehen in Gruppen in dev-programs.json (Basis, KI, Server, Notizen). Ohne -Groups werden alle Gruppen installiert.
Installiert nur Programme. Einstellungen kommen danach aus einer WindowsSetup-Sicherung; -OpenRestore öffnet dafür die GUI.
Bereits vorhandene Programme werden übersprungen, das Skript kann also beliebig oft laufen.
.EXAMPLE
.\Install-DevSetup.cmd -ListGroups
.EXAMPLE
powershell.exe -ExecutionPolicy Bypass -File .\Install-DevSetup.ps1 -Groups Basis,KI -WhatIf
.EXAMPLE
powershell.exe -ExecutionPolicy Bypass -File .\Install-DevSetup.ps1 -WingetPackages Git.Git -NpmPackages opencode-ai
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [string[]]$Groups = @(),
    # Default dev-programs.json next to the script; $PSScriptRoot is empty in param defaults under powershell.exe -File.
    [string]$ConfigPath = '',
    # Explicit lists replace dev-programs.json entirely.
    [string[]]$WingetPackages = @(),
    [string[]]$NpmPackages = @(),
    [switch]$ListGroups,
    [switch]$OpenRestore
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'WindowsSetup.Common.ps1')
if (-not $ConfigPath) { $ConfigPath = Join-Path $PSScriptRoot 'dev-programs.json' }
$failed = New-Object System.Collections.Generic.List[string]
# powershell.exe -File passes "a,b" as one string instead of an array.
$Groups = @($Groups -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$WingetPackages = @($WingetPackages -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$NpmPackages = @($NpmPackages -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })

if ($WingetPackages.Count -eq 0 -and $NpmPackages.Count -eq 0) {
    $available = Get-SetupDevProgramGroups $ConfigPath
    if ($ListGroups) {
        foreach ($group in $available) { Write-Host ("{0,-10} {1}" -f $group.Name, $group.Description) }
        return
    }
    $unknown = @($Groups | Where-Object { $_ -notin $available.Name })
    if ($unknown.Count -gt 0) { throw "Unbekannte Gruppe: $($unknown -join ', '). Vorhanden: $($available.Name -join ', ')" }
    $selected = if ($Groups.Count -gt 0) { @($available | Where-Object { $_.Name -in $Groups }) } else { $available }
    Write-Host "Gruppen: $($selected.Name -join ', ')"
    $WingetPackages = @($selected | ForEach-Object { $_.Winget } | Select-Object -Unique)
    $NpmPackages = @($selected | ForEach-Object { $_.Npm } | Select-Object -Unique)
}

$wingetCommand = Get-Command winget.exe -ErrorAction SilentlyContinue
if ($WingetPackages.Count -gt 0 -and -not $wingetCommand) { throw 'WinGet fehlt. Im Microsoft Store "App-Installer" installieren oder aktualisieren und das Skript erneut starten.' }

foreach ($id in $WingetPackages) {
    & $wingetCommand.Source list --id $id --exact --source winget --accept-source-agreements --disable-interactivity | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Host "Bereits installiert: $id"; continue }
    if ($PSCmdlet.ShouldProcess($id, 'Mit WinGet installieren')) {
        Write-Host "Installiere $id ..."
        & $wingetCommand.Source install --id $id --exact --source winget --accept-package-agreements --accept-source-agreements --disable-interactivity
        if ($LASTEXITCODE -ne 0) { $failed.Add("WinGet: $id (Exitcode $LASTEXITCODE)") }
    }
}

# Installers extend PATH only for new processes; reload it so npm and code are usable right away.
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')

$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
foreach ($package in $NpmPackages) {
    if (-not $npm) {
        if ($WhatIfPreference) { Write-Host "WhatIf: npm install -g $package (nach der Node.js-Installation)" }
        else { $failed.Add("npm: $package (npm nicht gefunden, Gruppe Basis bzw. Node.js installieren)") }
        continue
    }
    Invoke-SetupNative $npm.Source @('ls','-g',$package,'--depth=0') | Out-Null
    if ($LASTEXITCODE -eq 0) { Write-Host "Bereits installiert: $package (npm)"; continue }
    if ($PSCmdlet.ShouldProcess($package, 'Mit npm global installieren')) {
        Write-Host "Installiere $package (npm) ..."
        # npm and Node.js print deprecation warnings on stderr; only the exit code counts.
        Invoke-SetupNative $npm.Source @('install','-g',$package)
        if ($LASTEXITCODE -ne 0) { $failed.Add("npm: $package (Exitcode $LASTEXITCODE)") }
    }
}

Write-Host ''
if ($failed.Count -gt 0) {
    Write-Warning 'Nicht installiert:'
    $failed | ForEach-Object { Write-Warning "  $_" }
} elseif ($WhatIfPreference) { Write-Host 'Vorschau beendet; nichts installiert.' }
else { Write-Host 'Alle ausgewählten Programme sind installiert.' -ForegroundColor Green }
Write-Host 'Danach von Hand, weil Anmeldungen bewusst nicht gesichert werden:'
Write-Host '  gh auth login; gh auth setup-git   GitHub CLI und Git-Zugang'
Write-Host '  claude                             Claude Code anmelden'
Write-Host '  opencode auth login                nur für Anbieter ohne API-Schlüssel in opencode.jsonc'
Write-Host '  Tailscale, Nextcloud               in der jeweiligen App anmelden'
Write-Host '  VS Code                            Einstellungssynchronisierung und Claude-Code-Erweiterung anmelden'

if ($OpenRestore -and $PSCmdlet.ShouldProcess('WindowsSetup-GUI', 'Zum Wiederherstellen der Einstellungen öffnen')) {
    Start-Process -FilePath (Join-Path $PSScriptRoot 'Start-GUI.cmd')
}
if ($failed.Count -gt 0) { exit 1 }
