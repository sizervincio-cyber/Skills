# Manual de instalação

Kit curado de **skills, plugins e servidores MCP** para o Claude Code, com cada componente auditado
(`SEGURANCA.md`) e fixado no commit revisado. Manual de uso visual: [`docs/manual.html`](docs/manual.html).

## TL;DR

```bash
git clone https://github.com/sizervincio-cyber/Skills.git
```

```bash
cd Skills && bash install/install.sh
```

Windows (PowerShell, na pasta do repositório):

```powershell
powershell -ExecutionPolicy Bypass -File install\install.ps1
```

O script **verifica antes de instalar** e pula o que já existe. Rodar duas vezes é seguro.

## 1. Duas formas de ter o kit ativo

| Forma | Quando usar | O que acontece |
|---|---|---|
| **Abrir este repositório no Claude Code** | Sessões na nuvem (claude.ai/code) ou local dentro desta pasta | `.claude/settings.json` registra o marketplace e liga os 10 plugins; `.claude/skills/` traz as 7 skills; `.mcp.json` traz os 6 MCPs. Na 1ª abertura o Claude Code pede para aprovar os MCPs do projeto. |
| **Rodar `install/install.sh` no seu computador** | Quer o kit em **qualquer** projeto (escopo usuário) | Instala plugins com `--scope user`, copia as skills para `~/.claude/skills`, registra MCPs com `--scope user` e mescla as travas de segurança no seu `~/.claude/settings.json` (com backup). |

> O marketplace é lido do branch padrão do GitHub. Faça o merge deste branch no `main` antes de usar em outra máquina.

## 2. Pré-requisitos

| Item | Mínimo | Conferir |
|---|---|---|
| Claude Code | atual | `claude --version` |
| Git | qualquer | `git --version` |
| Node.js | 22+ | `node --version` |
| Python | 3.10+ (3.12+ para treg/last30days) | `python3 --version` |
| uv | opcional (ElevenLabs, graphify) | `uv --version` |
| gh, ffmpeg | opcionais | o script instala via brew/winget se faltar |

## 3. Opções do instalador

| Comando | Adiciona |
|---|---|
| `bash install/install.sh` | Marketplace, 10 plugins, 7 skills, MCPs sem chave (Playwright, Apify, Granola), travas e opt-out de telemetria |
| `--com-clis` | Codex CLI 0.172.0, Gemini CLI 0.71.1, Vercel CLI 68.0.0, graphify 0.9.123 |
| `--com-gstack` | gstack no commit auditado, **sem** hooks globais e sem `--team` (precisa de Bun) |
| `--com-whisper` | Whisper em `~/.venvs/whisper` (download grande, PyTorch) |
| `--tudo` | Todos os opcionais |
| `--dry-run` | Mostra o que faria, sem alterar nada |

## 4. Chaves de API (MCPs que só entram com chave)

Exporte antes de rodar o script. Nunca coloque chaves em arquivos versionados.

```bash
export PERPLEXITY_API_KEY="..."
```

```bash
export FIRECRAWL_API_KEY="..."
```

```bash
export ELEVENLABS_API_KEY="..."
```

```bash
export ZAPIER_MCP_URL="https://mcp.zapier.com/api/v1/connect?..."   # gerada no painel zapier.com/mcp
```

Depois rode `bash install/install.sh` de novo: ele instala só os pendentes. Em sessões na nuvem, guarde as chaves
nas variáveis/segredos do ambiente, não no repositório.

## 5. O que fica a seu cargo (não automatizável com segurança)

| Item | Ação |
|---|---|
| Conectores de conta (Figma, Drive, Gmail, Calendar, Notion, Slack, Metricool, Higgsfield, HyperFrames) | Já estão conectados na sua conta. Novos: claude.ai → Customize → Connectors |
| Apify, Granola, Vercel, treg | Concluir o OAuth no 1º uso (`/mcp` dentro do Claude Code) |
| Codex | `/codex:setup` dentro do Claude Code (ou `codex login`) |
| Claude HUD | Rodar a skill `/hud` e aceitar a statusLine |
| Claude in Chrome | Instalar a extensão (claude.com/chrome) e iniciar `claude --chrome` |
| Ollama | Instalador oficial em ollama.com/download (no Linux, baixe e leia o script antes) |
| Puppeteer | `npm i puppeteer` dentro do projeto que precisar |
| n8n (fluxos comerciais) | n8n Cloud ou `npx n8n`; ver seção 5 do guia em `docs/` |

## 6. Conferência pós-instalação

```bash
claude plugin list
```

```bash
claude mcp list
```

```bash
ls ~/.claude/skills
```

Dentro do Claude Code: `/plugin` (plugins e comandos), `/mcp` (status e OAuth), `/skills` (catálogo).

## 7. Atualizar ou remover

- **Atualizar:** só após nova auditoria. Troque o `sha` em `.claude-plugin/marketplace.json`, registre em `SEGURANCA.md`, depois `claude plugin marketplace update sizervincio-skills`.
- **Remover um plugin:** `claude plugin uninstall <nome>@sizervincio-skills --scope user`.
- **Remover um MCP:** `claude mcp remove <nome> --scope user` e revogue o OAuth no fornecedor.
- **Remover uma skill:** apague a pasta em `~/.claude/skills/<nome>`.
- **Desfazer as travas:** restaure o `~/.claude/settings.json.bak.<data>` criado pelo script.

## 8. Diagnóstico rápido

| Sintoma | Verifique |
|---|---|
| `Plugin not found in marketplace` | O branch com `.claude-plugin/marketplace.json` já está no `main`? Rode `claude plugin marketplace update sizervincio-skills` |
| MCP "Pending approval" | Abra `claude` na pasta do repositório e aprove os servidores do projeto |
| MCP HTTP "Failed to connect" | OAuth pendente (`/mcp`) ou rede bloqueada (sessão na nuvem com rede restrita) |
| MCP com chave não aparece | A variável estava exportada no terminal em que o script rodou? |
| Skill não aparece | Reabra a sessão; confira `~/.claude/skills/<nome>/SKILL.md` |

## Estrutura do repositório

```
.claude-plugin/marketplace.json   marketplace curado (plugins fixados por sha)
.claude/settings.json             plugins ligados, travas (deny/ask), opt-out de telemetria
.claude/skills/                   7 skills vendorizadas e revisadas
.mcp.json                         6 servidores MCP do projeto
CLAUDE.md                         regras de uso seguro para o Claude
SEGURANCA.md                      relatório de auditoria
catalogo/catalogo.json            os 42 componentes (+ treg) com status e uso
install/install.sh | install.ps1  instaladores idempotentes
docs/manual.html                  manual de uso
docs/guia-de-instalacao-e-orquestracao.md  guia de referência original
```
