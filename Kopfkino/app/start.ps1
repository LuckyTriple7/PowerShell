# Opens the simple image page; starts ComfyUI first if it is not running. ASCII only (PowerShell 5.1).
$Host.UI.RawUI.WindowTitle = 'Kopfkino Programm (offen lassen)'
$url = 'http://127.0.0.1:8188/extensions/einfache-seite/index.html'
# the version suffix avoids a stale cached page
$open = $url + '?v=' + (Get-Item "$PSScriptRoot\ComfyUI\custom_nodes\einfache-seite\web\index.html").LastWriteTime.Ticks
function Test-Page { try { (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { $false } }
Add-Type -Namespace KI -Name Win -MemberDefinition @"
[DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string cls, string title);
[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr window, int command);
"@
function Get-PageWindow {
  $w = [IntPtr]::Zero
  while (($w = [KI.Win]::FindWindowEx([IntPtr]::Zero, $w, 'Chrome_WidgetWin_1', 'Kopfkino')) -ne [IntPtr]::Zero) { $w }
}
# always a new, maximized window without tabs and address bar; without Chrome and Edge the default browser decides
function Open-Page {
  $before = @(Get-PageWindow)
  $started = $false
  foreach ($browser in 'chrome', 'msedge') { try { Start-Process $browser -ArgumentList "--app=$open" -ErrorAction Stop; $started = $true; break } catch { } }
  if (-not $started) { Start-Process $open; return }
  # Chrome ignores --start-maximized while it is already running, so the new window is maximized from here
  foreach ($i in 1..50) {
    $new = @(Get-PageWindow | Where-Object { $_ -notin $before })
    if ($new) { $new | ForEach-Object { [void][KI.Win]::ShowWindow($_, 3) }; return }
    Start-Sleep -Milliseconds 200
  }
}
if (Test-Page) { Open-Page; exit }
Write-Host 'Kopfkino startet, bitte etwa eine halbe Minute warten ...'
Write-Host 'Dieses Fenster offen lassen. Es schliesst sich von selbst, sobald du Kopfkino schliesst.' -ForegroundColor Yellow
$opened = $false
while ($true) {
  # Also after a restart from the page, which may have changed them
  try {
    . "$PSScriptRoot\einstellungen.ps1"
    $ini = "$PSScriptRoot\kopfkino.ini"; $ownModels = "$PSScriptRoot\ComfyUI\models"
    $pictures = Get-Setting $ini 'Bilder'; $models = Get-Setting $ini 'Modelle'
    $missing = @{}
    if (-not $pictures) { $missing.Bilder = $pictures = "$PSScriptRoot\Bilder" }
    if (-not $models) { $missing.Modelle = $models = $ownModels }
    if ($missing.Count -or @('SkySend', 'Branch', 'Verschl\S*' | Where-Object { -not (Select-String -LiteralPath $ini -Pattern "^\s*$_\s*=" -Quiet) }).Count) { Set-Setting $ini $missing }
    # Optional, so a wrong address must not keep Kopfkino from starting
    $share = "$(Get-Entry $ini 'SkySend')".TrimEnd('/')
    if ($share -and $share -notmatch '^https://[^\s"/?#]+(/[^\s"?#]*)?$') { Write-Host "kopfkino.ini: SkySend braucht eine Adresse mit https:// (nicht $share). Teilen ist aus." -ForegroundColor Yellow; $share = '' }
    $env:KOPFKINO_SKYSEND = $share
    $branch = "$(Get-Entry $ini 'Branch')".ToLower()
    if ($branch -notin '', 'main', 'dev') { Write-Host "kopfkino.ini: Branch kann nur main oder dev sein (nicht $branch). Es gilt main." -ForegroundColor Yellow }
    $env:KOPFKINO_BRANCH = if ($branch -eq 'dev') { 'dev' } else { 'main' }
    [void](New-Item -ItemType Directory -Force $pictures -ErrorAction Stop)
    $extra = ''
    if ($models -ne $ownModels) {
      if (-not (Test-Path -LiteralPath $models)) { throw "Der Modellordner aus kopfkino.ini fehlt: $models" }
      # ComfyUI reads further model folders from such a file; its own folder stays in use
      $yaml = "$PSScriptRoot\modellordner.yaml"
      $kinds = 'background_removal', 'checkpoints', 'diffusion_models', 'loras', 'text_encoders', 'upscale_models', 'vae', 'vae_approx'
      [IO.File]::WriteAllText($yaml, "kopfkino:`n  base_path: '$($models.Replace("'", "''"))'`n" + (($kinds | ForEach-Object { "  ${_}: $_`n" }) -join ''))
      $extra = " --extra-model-paths-config `"$yaml`""
    }
  } catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    Read-Host 'Eingabetaste zum Schliessen'
    exit 1
  }
  # Messages and progress bars go straight to this window
  $p = Start-Process "$PSScriptRoot\python_embeded\python.exe" -WorkingDirectory $PSScriptRoot -NoNewWindow -PassThru -ArgumentList "-s ComfyUI\main.py --windows-standalone-build --disable-auto-launch --offline --listen 127.0.0.1 --port 8188 --output-directory `"$pictures`"$extra"
  $null = $p.Handle # keeps the exit code readable after the end
  $end = (Get-Date).AddMinutes(3)
  while (-not (Test-Page)) {
    if ($p.HasExited -or (Get-Date) -gt $end) {
      Write-Host 'Start fehlgeschlagen, siehe Meldungen oben.' -ForegroundColor Red
      if (-not $p.HasExited) { taskkill /PID $p.Id /T /F | Out-Null }
      Read-Host 'Eingabetaste zum Schliessen'
      exit 1
    }
    Start-Sleep 1
  }
  Write-Host 'Bereit.' -ForegroundColor Green
  if (-not $opened) { Open-Page; $opened = $true }
  $p.WaitForExit()
  if ($p.ExitCode -eq 76) { Write-Host 'Kopfkino startet neu ...'; continue } # the restart button of the page
  # 75 comes from einfache-seite/__init__.py; the page is still open and works again after the restart
  if ($p.ExitCode -ne 75) { break }
  Write-Host 'Kopfkino ist abgestuerzt, meist weil der Speicher der Grafikkarte nicht gereicht hat. Es startet jetzt neu ...' -ForegroundColor Yellow
}
if ($p.ExitCode) {
  # Otherwise the window would close together with the error message
  Write-Host 'Kopfkino wurde unerwartet beendet, siehe Meldungen oben.' -ForegroundColor Red
  Read-Host 'Eingabetaste zum Schliessen'
}
