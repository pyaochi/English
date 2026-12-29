param([switch]$MissingOnly)
$ErrorActionPreference = "Stop"
$base = Split-Path $PSScriptRoot -Parent
$out = Join-Path $base "static\listening\workshops"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$voice = New-Object -ComObject SAPI.SpVoice
$voice.Rate = -1
Get-ChildItem "$base\learning\content\plus\listening\*.txt" | ForEach-Object {
    $blocks = (Get-Content $_.FullName -Raw -Encoding UTF8).Trim() -split "\r?\n\r?\n"
    foreach ($block in $blocks) {
        $lines = $block -split "\r?\n"
        $code = $lines[0].Split('|')[0]
        if ($code -notmatch '^[a-z0-9-]+$') { throw "Invalid audio key" }
        $file = Join-Path $out "plus-listening-$code.wav"
        if ($MissingOnly -and (Test-Path $file)) { continue }
        $voice.Rate = if ($_.BaseName -match '^A') { -1 } else { 0 }
        $speaker = [int]($code -notin @('platform','keys','orchard','coats','harbour'))
        if ($code -match '^field-(\d+)$') { $speaker = [int]$Matches[1] % 2 }
        $voice.Voice = $voice.GetVoices().Item($speaker % $voice.GetVoices().Count)
        $stream = New-Object -ComObject SAPI.SpFileStream
        if ($code -like 'field-*') { $stream.Format.Type = 18 } # 16 kHz, 16-bit mono
        $stream.Open($file, 3, $false)
        try {
            $voice.AudioOutputStream = $stream
            $null = $voice.Speak($lines[3].Replace('\n', ' '), 16)
        } finally {
            $stream.Close()
        }
    }
}
