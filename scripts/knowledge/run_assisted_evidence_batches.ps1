param(
    [Parameter(Mandatory)][string[]]$BatchNames,
    [string]$Model = 'gpt-6.3-astra'
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = (Resolve-Path (Join-Path $root '.venv/Scripts/python.exe')).Path.Replace('\','/')
$evaluation = Join-Path $root 'runs/knowledge_pilot/full_knowledge_evaluation'
$work = Join-Path $evaluation 'pilot'
$script = Join-Path $PSScriptRoot 'evaluate_evidence_batch.py'
$settings = 'mcp_servers.blender_manual={command="' + $python + '",cwd="' + $root.Replace('\','/') + '",args=["-X","utf8","-m","vrecon.knowledge_mcp"],required=true,startup_timeout_sec=35}'

foreach ($name in $BatchNames) {
    if ($name -notmatch '^[A-Za-z0-9-]+$') { throw "Invalid batch name: $name" }
    $batch = Join-Path $evaluation "evidence_batches/$name"
    if (Test-Path -LiteralPath (Join-Path $batch 'score.json')) {
        Write-Output "$name already scored."
        continue
    }
    if (-not (Test-Path -LiteralPath (Join-Path $batch 'key.json'))) {
        & $python -X utf8 $script prepare $evaluation $name --limit 24
        if ($LASTEXITCODE -eq 3) { break }
        if ($LASTEXITCODE -ne 0) { throw "Could not prepare $name." }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $batch 'answer.json'))) {
        $options = @('-c', $settings, 'exec', '--ephemeral', '--ignore-user-config', '--sandbox', 'read-only',
            '--skip-git-repo-check', '-m', $Model, '-C', $work, '--json',
            '--output-schema', (Join-Path $batch 'schema.json'), '-o', (Join-Path $batch 'answer.json'), '-')
        Get-Content -LiteralPath (Join-Path $batch 'prompt.md') -Raw -Encoding UTF8 |
            codex @options > (Join-Path $batch 'events.jsonl')
        if ($LASTEXITCODE -ne 0) { throw "Model run did not finish for $name." }
    }
    & $python -X utf8 $script score $evaluation $name
    if ($LASTEXITCODE -ne 0) { throw "Could not score $name." }
}
