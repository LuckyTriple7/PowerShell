<#
.SYNOPSIS
  Installiert Kopfkino: ComfyUI, die Bildmodelle, die Seite und ein Desktop-Symbol.
.DESCRIPTION
  Kann jederzeit erneut gestartet werden: Vorhandenes bleibt, abgebrochene Downloads gehen weiter, die Seite wird aktualisiert.
.PARAMETER Target
  Installationsordner, z. B. D:\Kopfkino. Eine vorhandene portable ComfyUI-Installation darin wird weiterbenutzt.
.PARAMETER Modelle
  Eigener Ordner für die Bildmodelle, z. B. D:\KI\Modelle. Steht danach in kopfkino.ini.
.PARAMETER Bilder
  Eigener Ordner für die fertigen Bilder. Steht danach in kopfkino.ini.
.PARAMETER ZImage
  Installiert zusätzlich Z-Image-Turbo (10 GB).
.PARAMETER Chroma
  Installiert zusätzlich Chroma1-HD (14 GB).
.PARAMETER SDXL
  Installiert zusätzlich SDXL 1.0 (6,5 GB).
.PARAMETER Extras
  Installiert zusätzlich SeedVR2 (Fotos schärfen), SAM 3.1 (Stelle suchen) und SDPose (Körperhaltung übernehmen), zusammen 7,4 GB.
.PARAMETER Yes
  Fragt nicht nach.
.PARAMETER NoShortcut
  Legt kein Desktop-Symbol an.
#>
[CmdletBinding()]
param([string]$Target, [string]$Modelle, [string]$Bilder, [switch]$ZImage, [switch]$Chroma, [switch]$SDXL, [switch]$Extras, [switch]$Yes, [switch]$NoShortcut)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue' # the progress bar of Expand-Archive slows it down
$version = '0.29.2.0'
. "$PSScriptRoot\app\einstellungen.ps1"

# Fixed revisions with checksums, so everyone gets the tested files
$comfy = @{ Name = 'ComfyUI 0.50.0'; Size = 1970315900; Hash = 'ee186ed7678eba4ce4afde6c1d4c0ff8eff708043fa7bf926c2bdb28e7b59f1d'
  Url = 'https://github.com/Comfy-Org/ComfyUI/releases/download/v0.50.0/ComfyUI_windows_portable_nvidia.7z' }
$hf = 'https://huggingface.co'
$krea = "$hf/Comfy-Org/Krea-2/resolve/588feaf955b08b9ac4723eeb751752ab045dba71"
$zimg = "$hf/Comfy-Org/z_image_turbo/resolve/6fc90a3b1b653e935a0d175e260736de25b84df5/split_files"
$chromaHd = "$hf/Comfy-Org/Chroma1-HD/resolve/595f6c4194ea076c87f2d88f753f331edc221644/split_files"
$seed = "$hf/Comfy-Org/SeedVR2/resolve/a31b4bb015e3c4c5e0f518cfbe071c808e3929ce"
$pose = "$hf/Comfy-Org/SDPose/resolve/acb43fbe8142b54d9ebd52b720b81dd4e14c8d81"
$models = @(
  @{ Set = 'Krea'; Path = 'diffusion_models\krea2_turbo_nvfp4.safetensors'; Size = 7673668448; Url = "$krea/diffusion_models/krea2_turbo_nvfp4.safetensors"; Hash = '61527003b2d537055494d01bc8efe51d6e86e64192ba23e3721a5647231fe394' }
  @{ Set = 'Krea'; Path = 'text_encoders\qwen3vl_4b_fp8_scaled.safetensors'; Size = 5242467968; Url = "$krea/text_encoders/qwen3vl_4b_fp8_scaled.safetensors"; Hash = '54bd5144df0bbc25dd6ccadfcb826b521445a1b06ae5a42570bdd2974ca87094' }
  @{ Set = 'Krea'; Path = 'vae\qwen_image_vae.safetensors'; Size = 253806246; Url = "$krea/vae/qwen_image_vae.safetensors"; Hash = 'a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f' }
  @{ Set = 'Krea'; Path = 'loras\krea2_identity_edit_v2_r128.safetensors'; Size = 914188768; Url = "$hf/conradlocke/krea2-identity-edit/resolve/f33b26291c640e8ec50b0da420bfee3c9a660daa/krea2_identity_edit_v2_r128.safetensors"; Hash = '2082515f1eb66532f5efb5343eb15048a29e3abe9f356e35e784cc60d00b45f7' }
  @{ Set = 'Krea'; Path = 'loras\krea2_general_edit_v2_r128.safetensors'; Size = 914188760; Url = "$hf/conradlocke/krea2-identity-edit/resolve/f33b26291c640e8ec50b0da420bfee3c9a660daa/krea2_general_edit_v2_r128.safetensors"; Hash = 'fbca6ab74b9bef3db8de1d4a49b93d4fe7a778f5d4ae6995e0769ea8de736f00' }
  @{ Set = 'Krea'; Path = 'upscale_models\RealESRGAN_x4plus.safetensors'; Size = 66857836; Url = "$hf/Comfy-Org/Real-ESRGAN_repackaged/resolve/5fd49b7b278836f48af63ecd314d0f98ab336105/RealESRGAN_x4plus.safetensors"; Hash = '37f9a931c215f040aa6d50f711f2cb115f713c46df1d0d6469a8bd7bfe9a60bb' }
  @{ Set = 'Krea'; Path = 'background_removal\birefnet.safetensors'; Size = 444473596; Url = "$hf/Comfy-Org/BiRefNet/resolve/884af709e9b795d89dafbf97f29c8d6a2386f5c6/background_removal/birefnet.safetensors"; Hash = '9ab37426bf4de0567af6b5d21b16151357149139362e6e8992021b8ce356a154' }
  @{ Set = 'Extras'; Path = 'diffusion_models\seedvr2_3b_int8_convrot.safetensors'; Size = 3458259704; Url = "$seed/diffusion_models/seedvr2_3b_int8_convrot.safetensors"; Hash = 'c3dec8bcc5916843a8a858572970597462e1f2dc598d6dfd818f6cd40f53a157' }
  @{ Set = 'Extras'; Path = 'vae\seedvr2_ema_vae_fp16.safetensors'; Size = 501324814; Url = "$seed/vae/seedvr2_ema_vae_fp16.safetensors"; Hash = '20678548f420d98d26f11442d3528f8b8c94e57ee046ef93dbb7633da8612ca1' }
  @{ Set = 'Extras'; Path = 'checkpoints\sam3.1_multiplex_fp16.safetensors'; Size = 1745546848; Url = "$hf/Comfy-Org/sam3.1/resolve/7bb8374780a725b4353ed31f3a9395c9742b5621/checkpoints/sam3.1_multiplex_fp16.safetensors"; Hash = '9ba99c92703c2e8b4f47de2d34a539bb8e18923049e238b780d70dbe6368eb03' }
  @{ Set = 'Extras'; Path = 'checkpoints\sdpose_wholebody_fp16.safetensors'; Size = 1916645792; Url = "$pose/checkpoints/sdpose_wholebody_fp16.safetensors"; Hash = '63d01f9a7494560693b24767f4469d59c9d3266b31ff0a253e74d1e611442721' }
  @{ Set = 'Extras'; Path = 'diffusion_models\rt_detr_v4-x-hgnet_fp16.safetensors'; Size = 123968978; Url = "$pose/diffusion_models/rt_detr_v4-x-hgnet_fp16.safetensors"; Hash = '581f9af9bbabb664d1891cbccd823308b176ecd409146f954dfa39af3bec2476' }
  @{ Set = 'Extras'; Path = 'loras\krea2_turbo_openpose_controlnet.safetensors'; Size = 228587504; Url = "$hf/thedeoxen/Krea-2-pose-controlnet/resolve/1da9762ca46e6c9e4014b309bf0147889f10982a/krea2_turbo_openpose_controlnet.safetensors"; Hash = '0ddc3aafce4abdf7af3309b2f00c1bacdf15df1f2b4fb7adc9ff71795da90ecf' }
  @{ Set = 'ZImage'; Path = 'diffusion_models\z_image_turbo_nvfp4.safetensors'; Size = 4509509600; Url = "$zimg/diffusion_models/z_image_turbo_nvfp4.safetensors"; Hash = 'a553c889dbcb910de4c98293237573219a37007c1074a3f04576646a088bd5c8' }
  @{ Set = 'ZImage'; Path = 'text_encoders\qwen_3_4b_fp8_mixed.safetensors'; Size = 5631994051; Url = "$zimg/text_encoders/qwen_3_4b_fp8_mixed.safetensors"; Hash = '72450b19758172c5a7273cf7de729d1c17e7f434a104a00167624cba94f68f15' }
  @{ Set = 'ZImage', 'Chroma'; Path = 'vae\z_image_ae.safetensors'; Size = 335304388; Url = "$zimg/vae/ae.safetensors"; Hash = 'afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38' }
  @{ Set = 'Chroma'; Path = 'diffusion_models\Chroma1-HD-fp8mixed.safetensors'; Size = 9193379316; Url = "$chromaHd/diffusion_models/Chroma1-HD-fp8mixed.safetensors"; Hash = 'a2928ca6075f308f4d5e2182e2b96120fa8ad270ec6ea9b1b5c724c85c49a575' }
  @{ Set = 'Chroma'; Path = 'text_encoders\t5xxl_fp8_e4m3fn_scaled.safetensors'; Size = 5157348688; Url = "$hf/comfyanonymous/flux_text_encoders/resolve/6af2a98e3f615bdfa612fbd85da93d1ed5f69ef5/t5xxl_fp8_e4m3fn_scaled.safetensors"; Hash = 'a498f0485dc9536735258018417c3fd7758dc3bccc0a645feaa472b34955557a' }
  @{ Set = 'SDXL'; Path = 'checkpoints\sd_xl_base_1.0.safetensors'; Size = 6938078334; Url = "$hf/stabilityai/stable-diffusion-xl-base-1.0/resolve/462165984030d82259a11f4367a4eed129e94a7b/sd_xl_base_1.0.safetensors"; Hash = '31e35c80fc4829d14f90153f4c74cd59c90b779f6afe05a74cd6120b893f7e5b' }
)
$preview = @{ Size = 22642902; Hash = '04766eac0221b5390b985ae3fdcca652cbb4b1e8b82b28ea7ff89dfad1b1a93f'
  Url = 'https://raw.githubusercontent.com/madebyollin/taehv/9055eee0391548d1787938d040a161cbe396bf98/safetensors/taew2_1.safetensors' }

function Write-Step([string]$text) { Write-Host "`n$text" -ForegroundColor Cyan }
function Get-Gb([double]$bytes) { '{0:N1} GB' -f ($bytes / 1GB) }
function Test-Answer([string]$question) { (Read-Host "$question (j/n)") -match '^\s*(j|y)' }

# Downloads to <file>.part, continues an interrupted download and only accepts the expected content
function Get-File([hashtable]$file, [string]$path) {
  $part = "$path.part"
  [void](New-Item -ItemType Directory -Force (Split-Path $path))
  foreach ($try in 1, 2) {
    $have = if (Test-Path -LiteralPath $part) { (Get-Item -LiteralPath $part).Length } else { 0 }
    if ($have -lt $file.Size) {
      & "$env:SystemRoot\System32\curl.exe" --location --fail --retry 5 --retry-delay 3 --continue-at - --progress-bar --output $part $file.Url
      if ($LASTEXITCODE) { throw "Download abgebrochen (curl-Fehler $LASTEXITCODE): $($file.Url)`nInstaller einfach noch einmal starten, er macht an dieser Stelle weiter." }
    }
    Write-Host '  Prüfsumme wird geprüft ...'
    if ((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -eq $file.Hash) { Move-Item -LiteralPath $part $path; return }
    Remove-Item -LiteralPath $part
    Write-Host '  Die Datei war beschädigt und wird noch einmal geladen.' -ForegroundColor Yellow
  }
  throw "Die Prüfsumme stimmt nicht: $($file.Url)"
}

function Expand-7z([string]$archive, [string]$folder) {
  $zip = @("$env:ProgramFiles\7-Zip\7z.exe", "${env:ProgramFiles(x86)}\7-Zip\7z.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($zip) { & $zip x $archive "-o$folder" -y -bso0 } else { & "$env:SystemRoot\System32\tar.exe" -xf $archive -C $folder }
  if ($LASTEXITCODE) { throw "ComfyUI konnte nicht entpackt werden. Installiere 7-Zip (winget install 7zip.7zip) und starte den Installer noch einmal." }
}

function Install-Kopfkino {
  Write-Host "Kopfkino $version - Installation" -ForegroundColor Green
  if (-not [Environment]::Is64BitOperatingSystem) { throw 'Kopfkino braucht ein 64-Bit-Windows.' }
  if (-not $Target) {
    $default = 'C:\Kopfkino'
    if (-not $Yes) { $Target = (Read-Host "Installationsordner (Eingabetaste = $default)").Trim().Trim('"') }
    if (-not $Target) { $Target = $default }
  }
  if (-not [IO.Path]::IsPathRooted($Target) -or $Target -notmatch '^[A-Za-z]:\\.') { throw "Bitte einen vollständigen Ordner angeben, zum Beispiel C:\Kopfkino (nicht `"$Target`")." }
  $Target = [IO.Path]::GetFullPath($Target).TrimEnd('\')
  if ($Target -match 'OneDrive|Nextcloud|Dropbox') { throw 'Bitte keinen Cloud-Ordner nehmen, sonst werden die großen Modelle hochgeladen.' }
  $hasComfy = (Test-Path -LiteralPath "$Target\ComfyUI\main.py") -and (Test-Path -LiteralPath "$Target\python_embeded\python.exe")
  if (-not $hasComfy -and (Test-Path -LiteralPath "$Target\ComfyUI")) { throw "In $Target liegt schon ein Ordner `"ComfyUI`", aber keine vollständige portable Installation. Nimm bitte einen anderen Ordner." }
  # Unpacking replaces folders, so only an empty folder or the own interrupted attempt is allowed
  $inside = if (Test-Path -LiteralPath $Target) { @((Get-ChildItem -LiteralPath $Target -Force).Name) } else { @() }
  if (-not $hasComfy -and $inside -and -not ($inside | Where-Object { $_ -in 'ComfyUI.7z', 'ComfyUI.7z.part', 'entpackt', 'kopfkino.ini' })) { throw "Der Ordner $Target ist nicht leer. Nimm bitte einen neuen oder leeren Ordner." }

  # Paths given now go into kopfkino.ini, otherwise what is already there counts
  $ini = "$Target\kopfkino.ini"
  $chosen = @{ Modelle = $Modelle; Bilder = $Bilder }; $default = @{ Modelle = "$Target\ComfyUI\models"; Bilder = "$Target\Bilder" }
  foreach ($key in @($chosen.Keys)) {
    if (-not $chosen[$key]) { $chosen[$key] = Get-Setting $ini $key }
    elseif ($chosen[$key] -notmatch '^[A-Za-z]:\\.') { throw "Für -$key bitte einen vollständigen Ordner angeben, zum Beispiel D:\Kopfkino\$key." }
    if (-not $chosen[$key]) { $chosen[$key] = $default[$key] }
  }

  Write-Step '1. Rechner prüfen'
  $gpu = try { & nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits 2>$null | Select-Object -First 1 } catch { $null }
  if (-not $gpu) { throw 'Keine NVIDIA-Grafikkarte gefunden. Kopfkino braucht eine mit mindestens 8 GB Speicher und aktuellem Treiber.' }
  $name, $memory, $driver = $gpu -split ',\s*'
  Write-Host "  $name, $([math]::Round([int]$memory / 1024)) GB, Treiber $driver"
  $warnings = @()
  if ([int]$memory -lt 7500) { $warnings += 'Die Grafikkarte hat weniger als 8 GB Speicher. Bilder dauern sehr lange oder schlagen fehl.' }
  if ([int]($driver -split '\.')[0] -lt 580) { $warnings += 'Der NVIDIA-Treiber ist zu alt (nötig ist 580 oder neuer). Bitte vorher aktualisieren.' }
  if ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory -lt 30GB) { $warnings += 'Weniger als 32 GB Arbeitsspeicher: Das Laden der Modelle kann lange dauern oder fehlschlagen.' }
  $warnings | ForEach-Object { Write-Host "  Achtung: $_" -ForegroundColor Yellow }

  if (-not $Yes) {
    Write-Host "`nKrea 2 wird immer installiert (Bilder aus Text und aus Fotos). Zusätzlich möglich:"
    if (-not $ZImage) { $ZImage = Test-Answer '  Z-Image-Turbo, nur aus Text, 10 GB?' }
    if (-not $Chroma) { $Chroma = Test-Answer '  Chroma1-HD, nur aus Text, langsamer, 14 GB?' }
    if (-not $SDXL) { $SDXL = Test-Answer '  SDXL 1.0, älter, viele LoRAs, 6,5 GB?' }
    if (-not $Extras) { $Extras = Test-Answer '  Fotos schärfen, Stellen im Bild suchen, Körperhaltung übernehmen, 7,4 GB?' }
  }
  $sets = @('Krea') + @(if ($ZImage) { 'ZImage' }) + @(if ($Chroma) { 'Chroma' }) + @(if ($SDXL) { 'SDXL' }) + @(if ($Extras) { 'Extras' })
  $root = $chosen.Modelle.TrimEnd('\')
  $todo = @($models | Where-Object { (@($_.Set) -match "^($($sets -join '|'))$") -and -not (Test-Path -LiteralPath "$root\$($_.Path)", "$Target\ComfyUI\models\$($_.Path)" | Where-Object { $_ }) })
  $download = [double]($todo | ForEach-Object { $_.Size } | Measure-Object -Sum).Sum
  # What each drive needs; the models may lie on another one
  $programDrive = $Target.Substring(0, 2); $modelDrive = Split-Path $root -Qualifier -ErrorAction SilentlyContinue
  $need = @{ $programDrive = 1GB }
  if ($modelDrive) { $need[$modelDrive] += $download }
  # The archive and the unpacked program lie side by side for a moment
  if (-not $hasComfy) { $download += $comfy.Size; $need[$programDrive] += $comfy.Size + 8GB }
  Write-Host "`n  Ordner:    $Target`n  Modelle:   $root`n  Bilder:    $($chosen.Bilder)`n  Download:  $(Get-Gb $download)"
  foreach ($drive in $need.Keys) {
    $free = (New-Object IO.DriveInfo $drive).AvailableFreeSpace
    Write-Host "  Platz auf ${drive} $(Get-Gb $need[$drive]) nötig, $(Get-Gb $free) frei"
    if ($free -lt $need[$drive]) { throw "Laufwerk $drive fehlt oder hat zu wenig Platz." }
  }
  Write-Host "`n  Die Modelle haben eigene Lizenzen, Krea 2 und Identity Edit mit Einschränkungen. Links stehen in der README."
  if (-not $Yes -and -not (Test-Answer 'Lizenzen beachten und Installation starten?')) { Write-Host 'Abgebrochen, nichts wurde geändert.'; return }
  [void](New-Item -ItemType Directory -Force $Target)
  # The ZIP of GitHub unpacks into PowerShell-<branch>; an entry that is already there stays
  $chosen.Branch = if ($PSScriptRoot -match '\\PowerShell-dev(\\|$)') { 'dev' } else { 'main' }
  Set-Setting $ini $chosen # now, so an interrupted installation remembers the folders

  Write-Step '2. ComfyUI'
  if ($hasComfy) { Write-Host '  Schon vorhanden, bleibt unverändert.' } else {
    $archive = "$Target\ComfyUI.7z"; $unpacked = "$Target\entpackt"
    if (-not (Test-Path -LiteralPath $archive)) { Get-File $comfy $archive }
    if (Test-Path -LiteralPath $unpacked) { Remove-Item -LiteralPath $unpacked -Recurse -Force } # left by an interrupted run
    [void](New-Item -ItemType Directory $unpacked)
    Write-Host '  Wird entpackt, das dauert ein paar Minuten ...'
    Expand-7z $archive $unpacked
    # ComfyUI last: only then the installation counts as complete
    Get-ChildItem -LiteralPath "$unpacked\ComfyUI_windows_portable" | Sort-Object { $_.Name -eq 'ComfyUI' } | ForEach-Object {
      if (Test-Path -LiteralPath "$Target\$($_.Name)") { Remove-Item -LiteralPath "$Target\$($_.Name)" -Recurse -Force } # half moved before
      Move-Item -LiteralPath $_.FullName $Target
    }
    Remove-Item -LiteralPath $unpacked, $archive -Recurse -Force
  }

  Write-Step '3. Erweiterung für Fotos (krea2edit)'
  $nodes = "$Target\ComfyUI\custom_nodes"; $edit = "$nodes\comfyui-krea2edit-2.0.0"
  if (Test-Path -LiteralPath $edit) { Write-Host '  Schon vorhanden.' } else {
    $temp = Join-Path ([IO.Path]::GetTempPath()) "kopfkino-$([guid]::NewGuid())"
    try {
      [void](New-Item -ItemType Directory $temp)
      Invoke-WebRequest 'https://github.com/lbouaraba/comfyui-krea2edit/archive/refs/tags/v2.0.0.zip' -OutFile "$temp\edit.zip" -UseBasicParsing
      Expand-Archive "$temp\edit.zip" $temp
      # GitHub may pack the archive anew, so the program file itself is checked
      if ((Get-FileHash "$temp\comfyui-krea2edit-2.0.0\__init__.py").Hash -ne '20c89b7ac7a8c911c05a983b0c1b2b519b7feb7387d2f9d2cb6134ef1731bf77') { throw 'Die Erweiterung krea2edit hat einen unerwarteten Inhalt.' }
      Copy-Item "$temp\comfyui-krea2edit-2.0.0" $edit -Recurse
    } finally { Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue }
  }

  Write-Step '4. Bildmodelle'
  if (-not $todo) { Write-Host '  Alle schon vorhanden.' }
  $i = 0
  foreach ($file in $todo) {
    $i++
    Write-Host "  $i von $($todo.Count): $(Split-Path $file.Path -Leaf) ($(Get-Gb $file.Size))"
    Get-File $file "$root\$($file.Path)"
  }
  $small = "$root\vae_approx\lighttaew2_1.safetensors"
  if (-not (Test-Path -LiteralPath $small)) {
    Write-Host '  Vorschaumodell'
    $raw = "$Target\vorschau.safetensors"
    Get-File $preview $raw
    [void](New-Item -ItemType Directory -Force (Split-Path $small))
    & "$Target\python_embeded\python.exe" -I "$PSScriptRoot\app\preview-model.py" $raw $small
    if ($LASTEXITCODE) { throw 'Das Vorschaumodell konnte nicht umgewandelt werden.' }
    Remove-Item -LiteralPath $raw
  }

  Write-Step '5. Kopfkino'
  $page = "$nodes\einfache-seite"
  [void](New-Item -ItemType Directory -Force "$page\web")
  Copy-Item "$PSScriptRoot\app\einfache-seite\*.py" $page -Force
  Copy-Item "$PSScriptRoot\app\einfache-seite\web\*" "$page\web" -Force
  Copy-Item "$PSScriptRoot\app\start.ps1", "$PSScriptRoot\app\einstellungen.ps1", "$PSScriptRoot\app\kopfkino.ico", "$PSScriptRoot\app\LoRA umwandeln.cmd" $Target -Force
  if (-not $NoShortcut) {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Kopfkino.lnk'))
    $link.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $link.Arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$Target\start.ps1`""
    $link.WorkingDirectory = $Target
    $link.IconLocation = "$Target\kopfkino.ico,0"
    $link.Save()
  }
  Write-Host "`nFertig." -ForegroundColor Green
  Write-Host "$(if ($NoShortcut) { "Start: $Target\start.ps1" } else { 'Start über das Symbol "Kopfkino" auf dem Desktop.' }) Das erste Bild dauert länger, weil die Modelle geladen werden."
  Write-Host "Die Ordner für Bilder und Modelle stehen in $ini und lassen sich dort ändern."
  if ($hasComfy) { Write-Host 'Lief Kopfkino gerade, dann schließe das Textfenster und starte es neu.' }
}

try { Install-Kopfkino } catch { Write-Host "`nFehler: $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
