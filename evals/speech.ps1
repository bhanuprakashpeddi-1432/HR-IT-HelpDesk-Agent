# Generate synthetic, mono PCM test fixtures using an installed Windows voice.
param([string]$Folder = "$env:TEMP/goaified-audio")
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$voice.Rate = -1
try {
    foreach ($case in (Get-Content "$PSScriptRoot/cases.json" -Raw | ConvertFrom-Json)) {
        $voice.SetOutputToWaveFile((Join-Path $Folder "$($case.id).wav"), $format)
        $voice.Speak($case.ask.Replace('E205','E two zero five').Replace('demo@example.test','demo at example dot test'))
        $voice.SetOutputToNull()
    }
} finally { $voice.Dispose() }
