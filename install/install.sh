#!/usr/bin/env bash
# =============================================================================
# Instalador do kit curado sizervincio-cyber/Skills (macOS e Linux)
#
# O que faz, sempre verificando antes para NÃO repetir o que já existe:
#   1. Confere pré-requisitos (git, node 22+, python3, uv, claude).
#   2. Registra o marketplace curado (plugins fixados no commit auditado).
#   3. Instala os plugins aprovados no escopo escolhido.
#   4. Copia as skills vendorizadas (revisadas) para ~/.claude/skills.
#   5. Registra os servidores MCP aprovados (os que precisam de chave só entram
#      se a variável de ambiente estiver definida).
#   6. Aplica opt-out de telemetria e as regras de bloqueio no settings do usuário
#      (com backup).
#   7. Opcional: CLIs (Codex, Gemini, Vercel, graphify), gstack e Whisper.
#
# Uso:
#   bash install/install.sh                 # instalação padrão (escopo user)
#   bash install/install.sh --dry-run       # mostra o que faria, sem alterar nada
#   bash install/install.sh --com-clis      # + Codex CLI, Gemini CLI, Vercel CLI, graphify
#   bash install/install.sh --com-gstack    # + gstack (com hooks globais desligados)
#   bash install/install.sh --com-whisper   # + Whisper local (venv em ~/.venvs/whisper)
#   bash install/install.sh --tudo          # tudo acima
#
# Nunca executa "curl | sh". Versões fixadas. Leia SEGURANCA.md antes de alterar.
# =============================================================================
set -euo pipefail

REPO_SLUG="sizervincio-cyber/Skills"
MARKETPLACE="sizervincio-skills"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

# Versões auditadas / fixadas
GSTACK_SHA="4cb7e40547c954ac439472d96faa581747c124de"
GRAPHIFY_VER="0.9.123"
CODEX_CLI_VER="0.172.0"
GEMINI_CLI_VER="0.71.1"
VERCEL_CLI_VER="68.0.0"

PLUGINS=(superpowers codex hud-statusline vercel hyperframes remotion taste-skill humanizer last30days treg)

DRY=0; COM_CLIS=0; COM_GSTACK=0; COM_WHISPER=0
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --com-clis) COM_CLIS=1 ;;
    --com-gstack) COM_GSTACK=1 ;;
    --com-whisper) COM_WHISPER=1 ;;
    --tudo) COM_CLIS=1; COM_GSTACK=1; COM_WHISPER=1 ;;
    -h|--help) sed -n 2,26p "$0"; exit 0 ;;
    *) echo "Opção desconhecida: $a"; exit 2 ;;
  esac
done

# ---------- utilitários -------------------------------------------------------
c_ok=$'\033[32m'; c_skip=$'\033[36m'; c_warn=$'\033[33m'; c_err=$'\033[31m'; c_0=$'\033[0m'
ok()   { printf '%s[ok]%s %s\n'      "$c_ok"   "$c_0" "$*"; }
skip() { printf '%s[já existe]%s %s\n' "$c_skip" "$c_0" "$*"; }
warn() { printf '%s[atenção]%s %s\n' "$c_warn" "$c_0" "$*"; }
err()  { printf '%s[erro]%s %s\n'    "$c_err"  "$c_0" "$*"; }
run()  { if [ "$DRY" = 1 ]; then echo "  (dry-run) $*"; else "$@"; fi; }
have() { command -v "$1" >/dev/null 2>&1; }
# Executa o claude a partir do $HOME para que a configuração de projeto (.mcp.json e
# .claude/settings.json deste repositório) não seja confundida com instalação do usuário.
cl() { (cd "$HOME" && claude "$@"); }
# Fonte do marketplace: GitHub por padrão; KIT_MARKETPLACE_SOURCE=caminho/local para testar.
MK_SOURCE="${KIT_MARKETPLACE_SOURCE:-$REPO_SLUG}"
INSTALADOS=(); PULADOS=(); PENDENTES=()

# ---------- 1. pré-requisitos ------------------------------------------------
echo "== 1. Pré-requisitos"
FALTANDO=0
for bin in git node python3 claude; do
  if have "$bin"; then skip "$bin ($($bin --version 2>/dev/null | head -1))"; else err "$bin não encontrado"; FALTANDO=1; fi
done
if have node; then
  NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]')
  [ "$NODE_MAJOR" -ge 22 ] || { err "Node $NODE_MAJOR: o kit pede Node 22+ (https://nodejs.org/en/download)"; FALTANDO=1; }
fi
if have uv; then skip "uv ($(uv --version))"; else warn "uv ausente: necessário para ElevenLabs MCP e graphify. Instale: brew install uv (ou veja https://docs.astral.sh/uv/)"; PENDENTES+=("uv"); fi
for opt in gh ffmpeg; do
  if have "$opt"; then skip "$opt"
  elif have brew; then run brew install "$opt" && ok "$opt instalado via brew" && INSTALADOS+=("$opt")
  else warn "$opt ausente (opcional). Linux: use o gerenciador de pacotes da distro."; PENDENTES+=("$opt"); fi
done
[ "$FALTANDO" = 0 ] || { err "Instale os itens acima e rode de novo."; exit 1; }

# ---------- 2. marketplace curado ---------------------------------------------
echo "== 2. Marketplace curado ($MARKETPLACE)"
if cl plugin marketplace list 2>/dev/null | grep -q "$MARKETPLACE"; then
  skip "marketplace $MARKETPLACE"; run cl plugin marketplace update "$MARKETPLACE" >/dev/null || true
else
  run cl plugin marketplace add "$MK_SOURCE" && ok "marketplace $MARKETPLACE registrado"
fi

# ---------- 3. plugins ---------------------------------------------------------
echo "== 3. Plugins (fixados no commit auditado)"
LISTA_PLUGINS="$(cl plugin list 2>/dev/null || true)"
for p in "${PLUGINS[@]}"; do
  if printf '%s' "$LISTA_PLUGINS" | grep -q "$p@$MARKETPLACE"; then skip "plugin $p"; PULADOS+=("plugin $p")
  else run cl plugin install "$p@$MARKETPLACE" --scope user && ok "plugin $p" && INSTALADOS+=("plugin $p"); fi
done

# ---------- 4. skills vendorizadas -----------------------------------------------
echo "== 4. Skills revisadas -> $CLAUDE_DIR/skills"
run mkdir -p "$CLAUDE_DIR/skills"
for d in "$REPO_DIR"/.claude/skills/*/; do
  n="$(basename "$d")"
  if [ -e "$CLAUDE_DIR/skills/$n" ]; then skip "skill $n"; PULADOS+=("skill $n")
  else run cp -R "$d" "$CLAUDE_DIR/skills/$n" && ok "skill $n" && INSTALADOS+=("skill $n"); fi
done

# ---------- 5. servidores MCP -----------------------------------------------------
echo "== 5. Servidores MCP (escopo user)"
add_mcp() { # nome json [VAR_OBRIGATORIA]
  local name="$1" json="$2" need="${3:-}"
  if cl mcp get "$name" >/dev/null 2>&1; then skip "MCP $name"; PULADOS+=("MCP $name"); return; fi
  if [ -n "$need" ] && [ -z "${!need:-}" ]; then
    warn "MCP $name pendente: exporte $need e rode o script de novo"; PENDENTES+=("MCP $name ($need)"); return
  fi
  run cl mcp add-json "$name" "$json" --scope user && ok "MCP $name" && INSTALADOS+=("MCP $name")
}
add_mcp playwright '{"command":"npx","args":["-y","@playwright/mcp@0.0.86","--isolated","--no-webmcp","--output-dir",".playwright-mcp"]}'
add_mcp apify      '{"type":"http","url":"https://mcp.apify.com"}'
add_mcp granola    '{"type":"http","url":"https://mcp.granola.ai/mcp"}'
add_mcp perplexity "{\"command\":\"npx\",\"args\":[\"-y\",\"@perplexity-ai/mcp-server@1.5.0\"],\"env\":{\"PERPLEXITY_API_KEY\":\"${PERPLEXITY_API_KEY:-}\"}}" PERPLEXITY_API_KEY
add_mcp firecrawl  "{\"command\":\"npx\",\"args\":[\"-y\",\"firecrawl-mcp@3.42.0\"],\"env\":{\"FIRECRAWL_API_KEY\":\"${FIRECRAWL_API_KEY:-}\"}}" FIRECRAWL_API_KEY
add_mcp elevenlabs "{\"command\":\"uvx\",\"args\":[\"elevenlabs-mcp==0.12.2\"],\"env\":{\"ELEVENLABS_API_KEY\":\"${ELEVENLABS_API_KEY:-}\",\"ELEVENLABS_MCP_BASE_PATH\":\"$HOME/elevenlabs-out\",\"ELEVENLABS_MCP_OUTPUT_MODE\":\"files\"}}" ELEVENLABS_API_KEY
if [ -n "${ZAPIER_MCP_URL:-}" ]; then add_mcp zapier "{\"type\":\"http\",\"url\":\"$ZAPIER_MCP_URL\"}"
else warn "Zapier pendente: crie o servidor em zapier.com/mcp, exporte ZAPIER_MCP_URL e rode de novo"; PENDENTES+=("MCP zapier (ZAPIER_MCP_URL)"); fi

# ---------- 6. telemetria e travas no settings do usuário ---------------------------
echo "== 6. Opt-out de telemetria e regras de bloqueio ($CLAUDE_DIR/settings.json)"
if [ "$DRY" = 1 ]; then echo "  (dry-run) mesclaria env + permissions de .claude/settings.json"
else
  python3 -I - "$CLAUDE_DIR/settings.json" "$REPO_DIR/.claude/settings.json" <<'PY'
import json, os, shutil, sys, time
dst, src = sys.argv[1], sys.argv[2]
cur = {}
if os.path.exists(dst):
    shutil.copy2(dst, f"{dst}.bak.{int(time.time())}")
    with open(dst, encoding="utf-8") as f: cur = json.load(f)
with open(src, encoding="utf-8") as f: kit = json.load(f)
cur.setdefault("env", {})
for k, v in kit["env"].items(): cur["env"].setdefault(k, v)   # não sobrescreve valores do usuário
perm = cur.setdefault("permissions", {})
for key in ("deny", "ask"):
    lst = perm.setdefault(key, [])
    for rule in kit["permissions"][key]:
        if rule not in lst: lst.append(rule)
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst, "w", encoding="utf-8") as f: json.dump(cur, f, indent=2, ensure_ascii=False)
print("  settings mesclado (backup .bak criado)")
PY
fi

# ---------- 7. opcionais ---------------------------------------------------------------
if [ "$COM_CLIS" = 1 ]; then
  echo "== 7a. CLIs de fornecedor (versões fixadas)"
  npm_cli() { # bin pacote@versão
    if have "$1"; then skip "$1"; PULADOS+=("$1"); else run npm install -g "$2" && ok "$2" && INSTALADOS+=("$2"); fi
  }
  npm_cli codex  "@openai/codex@$CODEX_CLI_VER"
  npm_cli gemini "@google/gemini-cli@$GEMINI_CLI_VER"
  npm_cli vercel "vercel@$VERCEL_CLI_VER"
  if have graphify; then skip "graphify"
  elif have uv; then run uv tool install "graphifyy==$GRAPHIFY_VER" && ok "graphify $GRAPHIFY_VER" && INSTALADOS+=("graphify")
  else warn "graphify precisa de uv"; fi
  PENDENTES+=("login: codex login | gemini (escolher auth) | vercel login | gh auth login")
fi

if [ "$COM_GSTACK" = 1 ]; then
  echo "== 7b. gstack (commit $GSTACK_SHA, hooks globais desligados)"
  G="$CLAUDE_DIR/skills/gstack"
  if [ -d "$G" ]; then skip "gstack em $G"
  elif ! have bun; then warn "gstack precisa de Bun (https://bun.sh). Instale e rode de novo."; PENDENTES+=("gstack (bun)")
  else
    run git clone https://github.com/garrytan/gstack.git "$G"
    run git -C "$G" checkout -q "$GSTACK_SHA"
    # Sem --team (auto-upgrade não fixado) e sem os hooks globais em todas as sessões.
    (cd "$G" && GSTACK_SKIP_FONTS=1 run ./setup --no-skill-routing --no-skill-contracts \
       --no-destructive-guard --no-timeline-stop-hook --no-plan-tune-hooks) && ok "gstack" && INSTALADOS+=("gstack")
    PENDENTES+=("gstack: responda 'off' ao convite de telemetria; gstack-config set update_check false")
  fi
fi

if [ "$COM_WHISPER" = 1 ]; then
  echo "== 7c. Whisper local"
  V="$HOME/.venvs/whisper"
  if [ -x "$V/bin/whisper" ]; then skip "whisper em $V"
  else run python3 -m venv "$V" && run "$V/bin/python" -m pip install -q "openai-whisper==20250625" && ok "whisper em $V/bin/whisper" && INSTALADOS+=("whisper"); fi
fi

# ---------- resumo ---------------------------------------------------------------------
echo; echo "================ RESUMO ================"
printf 'Instalados agora (%d):\n' "${#INSTALADOS[@]}"; for i in "${INSTALADOS[@]:-}"; do [ -n "$i" ] && echo "  + $i"; done
printf 'Já existiam, não repetidos (%d):\n' "${#PULADOS[@]}"; for i in "${PULADOS[@]:-}"; do [ -n "$i" ] && echo "  = $i"; done
printf 'Pendentes (ação sua):\n'; for i in "${PENDENTES[@]:-}"; do [ -n "$i" ] && echo "  ! $i"; done
echo "Reabra o Claude Code. Conectores de conta (Figma, Drive, Gmail, Calendar, Notion, Slack, Metricool,"
echo "Higgsfield, HyperFrames) são ativados em claude.ai > Customize > Connectors, não por este script."
echo "Manual: docs/manual.html  |  Auditoria: SEGURANCA.md"
