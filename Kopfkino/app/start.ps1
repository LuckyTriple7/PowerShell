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
  while (($w = [KI.Win]::FindWindowEx([IntPtr]::Zero, $w, 'Chrome_WidgetWin_1', 'Kopfkino - Google Chrome')) -ne [IntPtr]::Zero) { $w }
}
# always a new, maximized window; without Chrome the default browser decides
function Open-Page {
  $before = @(Get-PageWindow)
  try { Start-Process chrome -ArgumentList '--new-window', $open -ErrorAction Stop } catch { Start-Process $open; return }
  # Chrome ignores --start-maximized while it is already running, so the new window is maximized from here
  foreach ($i in 1..50) {
    $new = @(Get-PageWindow | Where-Object { $_ -notin $before })
    if ($new) { $new | ForEach-Object { [void][KI.Win]::ShowWindow($_, 3) }; return }
    Start-Sleep -Milliseconds 200
  }
}
if (Test-Page) { Open-Page; exit }
Write-Host 'Kopfkino startet, bitte etwa eine halbe Minute warten ...'
Write-Host 'Dieses Fenster offen lassen. Schliessen beendet das Programm.' -ForegroundColor Yellow
# Messages and progress bars go straight to this window
$p = Start-Process "$PSScriptRoot\python_embeded\python.exe" -WorkingDirectory $PSScriptRoot -NoNewWindow -PassThru -ArgumentList "-s ComfyUI\main.py --windows-standalone-build --disable-auto-launch --offline --listen 127.0.0.1 --port 8188 --output-directory `"$PSScriptRoot\Bilder`""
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
Open-Page
$p.WaitForExit()
if ($p.ExitCode) {
  # Otherwise the window would close together with the error message
  Write-Host 'Kopfkino wurde unerwartet beendet, siehe Meldungen oben.' -ForegroundColor Red
  Read-Host 'Eingabetaste zum Schliessen'
}
