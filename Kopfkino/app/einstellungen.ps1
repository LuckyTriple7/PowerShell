# Reads and writes kopfkino.ini; used by start.ps1 and the installer.
function Get-Entry([string]$ini, [string]$name) {
  if (-not (Test-Path -LiteralPath $ini)) { return }
  $line = Get-Content -LiteralPath $ini -Encoding UTF8 | Where-Object { $_ -match "^\s*$name\s*=\s*\S" } | Select-Object -Last 1
  if ($line) { ($line -split '=', 2)[1].Trim().Trim('"') }
}

function Get-Setting([string]$ini, [string]$name) {
  $entry = Get-Entry $ini $name
  if (-not $entry) { return }
  $path = [Environment]::ExpandEnvironmentVariables($entry).TrimEnd('\')
  if ($path -notmatch '^([A-Za-z]:\\.|\\\\[^\\]+\\[^\\]+)') { throw "kopfkino.ini: $name braucht einen vollständigen Ordner, zum Beispiel D:\Kopfkino\$name (nicht $path)" }
  $path
}

# The file always exists and always shows the folders in use; own changes and comments stay
function Set-Setting([string]$ini, [hashtable]$values) {
  $lines = @(if ((Test-Path -LiteralPath $ini) -and (Get-Item -LiteralPath $ini).Length) { Get-Content -LiteralPath $ini -Encoding UTF8 } else {
    '; Ordner von Kopfkino. Ändern geht in Kopfkino über das Zahnrad oder hier: Pfad hinter dem = ändern, speichern, Kopfkino neu starten.'
    ''
    '; Hier landen die fertigen Bilder.'
    'Bilder='
    ''
    '; Hier liegen die Modelle. Unterordner: background_removal, checkpoints, diffusion_models,'
    '; loras, text_encoders, upscale_models, vae und vae_approx. LoRAs gehören also in ...\loras.'
    'Modelle='
  })
  foreach ($name in 'Bilder', 'Modelle') {
    if (-not $values[$name]) { continue }
    $entry = "$name=$($values[$name].TrimEnd('\'))"
    $at = @(0..($lines.Count - 1) | Where-Object { $lines[$_] -match "^\s*$name\s*=" })
    if ($at.Count) { $lines[$at[-1]] = $entry } else { $lines += $entry }
  }
  if (-not ($lines -match '^\s*SkySend\s*=')) {
    $lines += '', '; Optional: Adresse eines eigenen SkySend-Servers, um Bilder verschlüsselt per Link zu teilen,', '; zum Beispiel https://share.example.com. Leer heißt aus.', 'SkySend='
  }
  if (-not ($lines -match '^\s*Branch\s*=')) {
    $lines += '', '; Woher neue Versionen von Kopfkino kommen: main (stabil) oder dev (das Neueste, weniger getestet).', "Branch=$(if ($values.Branch) { $values.Branch } else { 'main' })"
  }
  if (-not ($lines -match '^\s*Verschlüsselung\s*=')) {
    $lines += '', '; Neue Bilder verschlüsselt speichern: an oder aus. Bitte über das Zahnrad in Kopfkino ändern,', '; dort gibt es auch den Schlüssel für ein Backup.', 'Verschlüsselung=aus'
  }
  [IO.File]::WriteAllLines($ini, [string[]]$lines, (New-Object Text.UTF8Encoding $true)) # with BOM, so every editor shows the umlauts
}
