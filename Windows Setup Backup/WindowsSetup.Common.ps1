#requires -Version 5.1
# Shared helpers. Run Backup-WindowsSetup.ps1 or Restore-WindowsSetup.ps1.
$script:SetupBackupVersion = '1.6.3.0'
function Write-SetupJson {
    param($Value, [string]$Path)
    ConvertTo-Json -InputObject $Value -Depth 12 | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Invoke-SetupNative {
    # Windows PowerShell 5.1 turns native stderr into errors that stop scripts running with ErrorActionPreference Stop;
    # npm, Node.js, VS Code and pip print harmless warnings there. Success is judged by $LASTEXITCODE only.
    param([Parameter(Mandatory)][string]$FilePath, [string[]]$ArgumentList = @())
    & { $ErrorActionPreference = 'Continue'; & $FilePath @ArgumentList 2>&1 } |
        ForEach-Object { if ($_ -is [Management.Automation.ErrorRecord]) { $_.Exception.Message } else { $_ } }
}

function Get-SetupDevProgramGroups {
    # Program list for Install-DevSetup.ps1; independent of any backup.
    param([string]$Path = (Join-Path $PSScriptRoot 'dev-programs.json'))
    $document = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($document.SchemaVersion -ne 1) { throw "Unbekannte Version von $(Split-Path $Path -Leaf)." }
    $groups = @()
    foreach ($group in @($document.Groups | Where-Object { $_ })) {
        $name = [string]$group.Name
        if ($name -notmatch '^[A-Za-z0-9_-]+$') { throw "Ungültiger Gruppenname in $(Split-Path $Path -Leaf): $name" }
        $programs = @()
        foreach ($entry in @($group.Programs | Where-Object { $_ })) {
            $program = [pscustomobject]@{ Name = [string]$entry.Name; Winget = [string]$entry.Winget; Npm = [string]$entry.Npm; Command = [string]$entry.Command }
            if (-not $program.Name -or [bool]$program.Winget -eq [bool]$program.Npm) { throw "Programm in Gruppe $name braucht einen Namen und genau eines von Winget oder Npm: $($program.Name)" }
            if ($program.Winget -and $program.Winget -notmatch '^[A-Za-z0-9][A-Za-z0-9.+_-]*$') { throw "Ungültige WinGet-ID in Gruppe ${name}: $($program.Winget)" }
            if ($program.Npm -and $program.Npm -notmatch '^(@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$') { throw "Ungültiges npm-Paket in Gruppe ${name}: $($program.Npm)" }
            if ($program.Command -and $program.Command -notmatch '^[A-Za-z0-9][A-Za-z0-9.+_-]*$') { throw "Ungültiger Befehl in Gruppe ${name}: $($program.Command)" }
            $programs += $program
        }
        if ($programs.Count -eq 0) { throw "Gruppe $name in $(Split-Path $Path -Leaf) enthält keine Programme." }
        $groups += [pscustomobject]@{ Name = $name; Description = [string]$group.Description; Programs = $programs }
    }
    if ($groups.Count -eq 0) { throw "$(Split-Path $Path -Leaf) enthält keine Gruppen." }
    return $groups
}

function Find-SetupDevCommand {
    # Finds a program however it was installed (manually, other WinGet ID, npm, Store).
    # The python/python3 placeholders in WindowsApps only open the Store and do not count.
    param([string]$Name)
    if (-not $Name) { return $null }
    $stub = '\\Microsoft\\WindowsApps\\python3?\.exe$'
    return Get-Command $Name -All -CommandType Application,ExternalScript -ErrorAction SilentlyContinue |
        Where-Object { $_.Source -notmatch $stub } | Select-Object -First 1 -ExpandProperty Source
}

function Get-SetupSevenZipPath {
    foreach ($candidate in @("$env:ProgramFiles\7-Zip\7z.exe", "${env:ProgramFiles(x86)}\7-Zip\7z.exe")) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) { return $candidate }
    }
    $command = Get-Command 7z.exe -CommandType Application -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    return $null
}

function Assert-SetupArchivePassword {
    param([string]$Value)
    # 7-Zip's own command-line parser treats every " as a quote toggle, so -p can never carry one.
    if ($Value.Contains('"')) { throw 'Das Archivpasswort darf kein Anfuehrungszeichen (") enthalten, weil 7-Zip es ueber die Kommandozeile nicht verarbeiten kann.' }
}

function Test-SetupClaudePath {
    # Claude Code memories and user settings only; credentials, transcripts, file history and caches never qualify.
    param([string]$Relative)
    $path = $Relative.Replace('/','\')
    if ($path -match '(^|\\)\.\.(\\|$)' -or $path.Contains(':')) { return $false }
    # Synced skills are downloaded again from the Claude account and have paths beyond MAX_PATH.
    if ($path -match '^skills\\synced(\\|$)') { return $false }
    if ($path -in @('settings.json','settings.local.json','CLAUDE.md','keybindings.json')) { return $true }
    if ($path -match '^projects\\[^\\]+\\memory\\.+') { return $true }
    return $path -match '^(skills|commands|agents|hooks|plans|output-styles)\\.+'
}

function Test-SetupOpenCodePath {
    # OpenCode user config only; node_modules and lock files are rebuilt by OpenCode, *.bak-* are old copies.
    param([string]$Relative)
    $path = $Relative.Replace('/','\')
    if ($path -match '(^|\\)\.\.(\\|$)' -or $path.Contains(':')) { return $false }
    if ($path -match '(^|\\)node_modules(\\|$)' -or $path -match '\.bak') { return $false }
    if ($path -in @('opencode.json','opencode.jsonc','tui.json','tui.jsonc','AGENTS.md','package.json')) { return $true }
    return $path -match '^(agents?|commands?|modes?|plugins?|skills?|tools?|themes)\\.+'
}

function Test-SetupOpenCodeSecretPath {
    # The main config carries provider API keys and MCP headers, so it is backed up only into encrypted archives.
    param([string]$Relative)
    return $Relative -match '^opencode\.jsonc?$'
}

function Get-SetupJsonSerializer {
    # Keeps foreign JSON (e.g. ~\.claude.json) intact: case-sensitive keys and no depth limit, unlike ConvertFrom-Json in 5.1.
    Add-Type -AssemblyName System.Web.Extensions
    $serializer = [Web.Script.Serialization.JavaScriptSerializer]::new()
    $serializer.MaxJsonLength = [int]::MaxValue
    $serializer.RecursionLimit = 1000
    return $serializer
}

function Get-SetupItems {
    # @($null) has one element in 5.1; older backups lack newer lists entirely.
    param($Value)
    return @(@($Value) | Where-Object { $null -ne $_ })
}

function Get-SetupChocolateyPath {
    foreach ($candidate in @("$env:ChocolateyInstall\bin\choco.exe", "$env:LOCALAPPDATA\UniGetUI\Chocolatey\bin\choco.exe", "$env:ProgramData\chocolatey\bin\choco.exe")) {
        if ($candidate -and (Test-Path -LiteralPath $candidate -PathType Leaf)) { return $candidate }
    }
    $command = Get-Command choco.exe -CommandType Application -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    return $null
}

function Get-SetupLocations {
    $documents = [Environment]::GetFolderPath('MyDocuments')
    [ordered]@{
        StartMenuUser = @{ Path = [Environment]::GetFolderPath('Programs'); Filter = '*.lnk','*.url'; Developer = $false }
        StartMenuCommon = @{ Path = [Environment]::GetFolderPath('CommonPrograms'); Filter = '*.lnk','*.url'; Developer = $false }
        PowerShell5 = @{ Path = Join-Path $documents 'WindowsPowerShell'; Filter = '*profile.ps1'; Developer = $true }
        PowerShell7 = @{ Path = Join-Path $documents 'PowerShell'; Filter = '*profile.ps1'; Developer = $true }
        Git = @{ Path = $env:USERPROFILE; Filter = '.gitconfig','.gitignore_global'; Developer = $true }
        VSCode = @{ Path = Join-Path $env:APPDATA 'Code\User'; Filter = 'settings.json','keybindings.json'; Developer = $true }
        VSCodeSnippets = @{ Path = Join-Path $env:APPDATA 'Code\User\snippets'; Filter = '*'; Developer = $true }
        Terminal = @{ Path = Join-Path $env:LOCALAPPDATA 'Packages\Microsoft.WindowsTerminal_8wekyb3d8bbwe\LocalState'; Filter = 'settings.json'; Developer = $true }
        TerminalUnpackaged = @{ Path = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows Terminal'; Filter = 'settings.json'; Developer = $true }
    }
}

function Get-SetupRegistrySpec {
    @(
        @{ Path = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced'; Names = @('HideFileExt','Hidden','ShowSuperHidden','LaunchTo','TaskbarAl','ShowTaskViewButton') }
        @{ Path = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'; Names = @('AppsUseLightTheme','SystemUsesLightTheme','EnableTransparency') }
    )
}

function Get-SetupRegistryValues {
    foreach ($spec in Get-SetupRegistrySpec) {
        if (Test-Path -LiteralPath $spec.Path) {
            $key = Get-Item -LiteralPath $spec.Path
            foreach ($name in $spec.Names) {
                if ($key.GetValueNames() -contains $name -and $key.GetValueKind($name) -eq 'DWord') {
                    [pscustomobject]@{ Path = $spec.Path; Name = $name; Value = $key.GetValue($name); Type = 'DWord' }
                }
            }
        }
    }
}

function Join-SetupSafePath {
    param([string]$Root, [string]$Relative)
    $base = [IO.Path]::GetFullPath($Root).TrimEnd('\') + '\'
    if ([IO.Path]::IsPathRooted($Relative) -or $Relative.Contains(':')) { throw "Ungueltiger relativer Pfad: $Relative" }
    $result = [IO.Path]::GetFullPath((Join-Path $base $Relative))
    if (-not $result.StartsWith($base, [StringComparison]::OrdinalIgnoreCase)) { throw "Pfad verlaesst den Zielordner: $Relative" }
    return $result
}

function Assert-SetupNoReparsePoint {
    param([Parameter(Mandatory)][string]$Path)
    $current = [IO.Path]::GetFullPath($Path)
    while ($current) {
        if (Test-Path -LiteralPath $current) {
            $item = Get-Item -LiteralPath $current -Force -ErrorAction Stop
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -and $item.LinkType) {
                throw "Verknüpfte Pfadkomponente ist für die Wiederherstellung nicht zulässig: $current"
            }
        }
        $parent = Split-Path -Path $current -Parent
        if (-not $parent -or $parent -eq $current) { break }
        $current = $parent
    }
}

function Assert-SetupDocumentSchema {
    param($Document, [string]$Name)
    if ($null -eq $Document -or $Document.SchemaVersion -ne 1) { throw "Unbekannte oder fehlende Schemaversion: $Name" }
}

function Test-SetupFileAllowed {
    param([string]$Key, [string]$Relative, $Location)
    if ($Key -notin @('StartMenuUser','StartMenuCommon','VSCodeSnippets') -and $Relative -match '[/\\]') { return $false }
    foreach ($pattern in $Location.Filter) {
        if ([IO.Path]::GetFileName($Relative) -like $pattern) { return $true }
    }
    return $false
}
