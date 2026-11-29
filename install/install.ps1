# =============================================================================
# Instalador do kit curado sizervincio-cyber/Skills (Windows / PowerShell 5.1+)
# Mesma lógica do install.sh: verifica antes, não repete o que já existe,
# versões fixadas, nada de "irm | iex".
#
# Uso (na raiz do repositório clonado):
#   powershell -ExecutionPolicy Bypass -File install\install.ps1
#   powershell -ExecutionPolicy Bypass -File install\install.ps1 -DryRun
#   powershell -ExecutionPolicy Bypass -File install\install.ps1 -ComClis
# =============================================================================
param([switch]$DryRun, [switch]$ComClis)
$ErrorActionPreference = "Stop"

$RepoSlug    = "sizervincio-cyber/Skills"
$Marketplace = "sizervincio-skills"
$RepoDir     = Split-Path -Parent $PSScriptRoot
$ClaudeDir   = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
$MkSource    = if ($env:KIT_MARKETPLACE_SOURCE) { $env:KIT_MARKETPLACE_SOURCE } else { $RepoSlug }
$Plugins     = "superpowers","codex","hud-statusline","vercel","hyperframes","remotion","taste-skill","humanizer","last30days","treg"
$Instalados = @(); $Pulados = @(); $Pendentes = @()

function Ok($m)   { Write-Host "[ok] $m" -ForegroundColor Green }
function Skip($m) { Write-Host "[já existe] $m" -ForegroundColor Cyan }
function Warn($m) { Write-Host "[atenção] $m" -ForegroundColor Yellow }
function Have($b) { [bool](Get-Command $b -ErrorAction SilentlyContinue) }
# Roda o claude a partir do HOME para não confundir configuração do projeto com a do usuário.
function Cl { Push-Location $HOME; try { & claude @args 2>&1 } finally { Pop-Location } }
function Run([scriptblock]$b) { if ($DryRun) { Write-Host "  (dry-run) $b" } else { & $b } }

Write-Host "== 1. Pré-requisitos"
foreach ($b in "git","node","python","claude") {
  if (Have $b) { Skip $b } else { throw "$b não encontrado. Instale e rode de novo." }
}
$nodeMajor = [int](node -p "process.versions.node.split('.')[0]")
if ($nodeMajor -lt 22) { throw "Node $nodeMajor: o kit pede Node 22+." }
foreach ($b in @(@{bin="gh";id="GitHub.cli"}, @{bin="ffmpeg";id="Gyan.FFmpeg"}, @{bin="uv";id="astral-sh.uv"})) {
  if (Have $b.bin) { Skip $b.bin }
  elseif (Have "winget") { Run { winget install --id $b.id -e --accept-package-agreements } ; $Instalados += $b.bin }
  else { Warn "$($b.bin) ausente (opcional)"; $Pendentes += $b.bin }
}

Write-Host "== 2. Marketplace curado"
if ((Cl plugin marketplace list) -match $Marketplace) { Skip $Marketplace; Run { Cl plugin marketplace update $Marketplace | Out-Null } }
else { Run { Cl plugin marketplace add $MkSource }; Ok "marketplace $Marketplace" }

Write-Host "== 3. Plugins (fixados no commit auditado)"
$lista = (Cl plugin list) -join "`n"
foreach ($p in $Plugins) {
  if ($lista -match [regex]::Escape("$p@$Marketplace")) { Skip "plugin $p"; $Pulados += "plugin $p" }
  else { Run { Cl plugin install "$p@$Marketplace" --scope user }; Ok "plugin $p"; $Instalados += "plugin $p" }
}

Write-Host "== 4. Skills revisadas -> $ClaudeDir\skills"
New-Item -ItemType Directory -Force -Path (Join-Path $ClaudeDir "skills") | Out-Null
Get-ChildItem -Directory (Join-Path $RepoDir ".claude\skills") | ForEach-Object {
  $dst = Join-Path $ClaudeDir "skills\$($_.Name)"
  if (Test-Path $dst) { Skip "skill $($_.Name)"; $Pulados += "skill $($_.Name)" }
  else { Run { Copy-Item -Recurse $_.FullName $dst }; Ok "skill $($_.Name)"; $Instalados += "skill $($_.Name)" }
}

Write-Host "== 5. Servidores MCP (escopo user)"
function Add-Mcp($name, $obj, $needVar) {
  Cl mcp get $name | Out-Null
  if ($LASTEXITCODE -eq 0) { Skip "MCP $name"; $script:Pulados += "MCP $name"; return }
  if ($needVar -and -not [Environment]::GetEnvironmentVariable($needVar)) {
    Warn "MCP $name pendente: defina $needVar e rode de novo"; $script:Pendentes += "MCP $name ($needVar)"; return
  }
  $json = $obj | ConvertTo-Json -Compress -Depth 5
  Run { Cl mcp add-json $name $json --scope user }; Ok "MCP $name"; $script:Instalados += "MCP $name"
}
Add-Mcp "playwright" @{command="npx"; args=@("-y","@playwright/mcp@0.0.86","--isolated","--no-webmcp","--output-dir",".playwright-mcp")}
Add-Mcp "apify"   @{type="http"; url="https://mcp.apify.com"}
Add-Mcp "granola" @{type="http"; url="https://mcp.granola.ai/mcp"}
Add-Mcp "perplexity" @{command="npx"; args=@("-y","@perplexity-ai/mcp-server@1.5.0"); env=@{PERPLEXITY_API_KEY=$env:PERPLEXITY_API_KEY}} "PERPLEXITY_API_KEY"
Add-Mcp "firecrawl"  @{command="npx"; args=@("-y","firecrawl-mcp@3.42.0"); env=@{FIRECRAWL_API_KEY=$env:FIRECRAWL_API_KEY}} "FIRECRAWL_API_KEY"
Add-Mcp "elevenlabs" @{command="uvx"; args=@("elevenlabs-mcp==0.12.2"); env=@{ELEVENLABS_API_KEY=$env:ELEVENLABS_API_KEY; ELEVENLABS_MCP_BASE_PATH=(Join-Path $HOME "elevenlabs-out"); ELEVENLABS_MCP_OUTPUT_MODE="files"}} "ELEVENLABS_API_KEY"
if ($env:ZAPIER_MCP_URL) { Add-Mcp "zapier" @{type="http"; url=$env:ZAPIER_MCP_URL} } else { $Pendentes += "MCP zapier (ZAPIER_MCP_URL)" }

Write-Host "== 6. Telemetria e travas no settings do usuário"
if (-not $DryRun) {
  $dst = Join-Path $ClaudeDir "settings.json"
  $kit = Get-Content (Join-Path $RepoDir ".claude\settings.json") -Raw | ConvertFrom-Json
  $cur = if (Test-Path $dst) { Copy-Item $dst "$dst.bak.$([DateTimeOffset]::Now.ToUnixTimeSeconds())"; Get-Content $dst -Raw | ConvertFrom-Json } else { [pscustomobject]@{} }
  if (-not $cur.env) { $cur | Add-Member env ([pscustomobject]@{}) }
  foreach ($k in $kit.env.PSObject.Properties) { if (-not $cur.env.($k.Name)) { $cur.env | Add-Member $k.Name $k.Value -Force } }
  if (-not $cur.permissions) { $cur | Add-Member permissions ([pscustomobject]@{}) }
  foreach ($key in "deny","ask") {
    $lst = @($cur.permissions.$key) | Where-Object { $_ }
    foreach ($r in $kit.permissions.$key) { if ($lst -notcontains $r) { $lst += $r } }
    $cur.permissions | Add-Member $key $lst -Force
  }
  $cur | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 $dst
  Ok "settings mesclado (backup criado)"
}

if ($ComClis) {
  Write-Host "== 7. CLIs de fornecedor (versões fixadas)"
  foreach ($c in @(@{bin="codex";pkg="@openai/codex@0.172.0"}, @{bin="gemini";pkg="@google/gemini-cli@0.71.1"}, @{bin="vercel";pkg="vercel@68.0.0"})) {
    if (Have $c.bin) { Skip $c.bin } else { Run { npm install -g $c.pkg }; Ok $c.pkg; $Instalados += $c.pkg }
  }
  if (Have "graphify") { Skip "graphify" } elseif (Have "uv") { Run { uv tool install "graphifyy==0.9.123" }; $Instalados += "graphify" }
}

Write-Host "`n================ RESUMO ================"
Write-Host "Instalados agora ($($Instalados.Count)):"; $Instalados | ForEach-Object { Write-Host "  + $_" }
Write-Host "Já existiam ($($Pulados.Count)):";       $Pulados    | ForEach-Object { Write-Host "  = $_" }
Write-Host "Pendentes:";                              $Pendentes  | ForEach-Object { Write-Host "  ! $_" }
Write-Host "gstack e Whisper: no Windows siga MANUAL-DE-INSTALACAO.md (exigem WSL ou passos manuais)."
