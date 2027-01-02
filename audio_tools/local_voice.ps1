param([Parameter(Mandatory=$true)][string]$ScriptPath,
      [Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.Rate = 0
    $synth.Volume = 100
    $synth.SetOutputToWaveFile([IO.Path]::GetFullPath($OutputPath))
    $synth.Speak([IO.File]::ReadAllText([IO.Path]::GetFullPath($ScriptPath)))
} finally {
    $synth.Dispose()
}
