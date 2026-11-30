# Auditoria de segurança dos componentes

**Data:** 2026-11-29 · **Método:** clone raso de cada repositório em pasta isolada, revisão **somente leitura**
(nada foi executado, compilado ou instalado durante a revisão). Quatro revisores em paralelo com o mesmo checklist e
reconferência manual dos pontos críticos.

**Checklist aplicado a cada repositório:** hooks (evento, comando, comportamento) · chamadas de rede e telemetria ·
ofuscação (base64, eval, bundles minificados) · injeção de prompt em SKILL.md/comandos/agentes ·
scripts `preinstall`/`postinstall` · binários executados · manuseio de credenciais · scripts de instalação linha a linha.

**Resultado:** nenhum malware, exfiltração ou injeção de prompt encontrado. **1 instalador reprovado**, **3 conjuntos de
hooks removidos**, **4 skills recortadas ou editadas** e todos os plugins fixados no commit auditado.

## Vereditos

| Componente | Veredito | Commit auditado | Achado principal | Mitigação aplicada |
|---|---|---|---|---|
| superpowers | ✅ Aprovado | `22f0b463e7a5` | Hook SessionStart só injeta texto, sem rede | nenhuma necessária |
| codex (codex-plugin-cc) | ⚠️ Com ressalvas | `db52e28f4d9d` | Envia código à OpenAI; `/codex:rescue` grava com `approvalPolicy never`; `/codex:transfer` envia a transcrição | Regra no CLAUDE.md; portão de revisão desligado |
| claude-hud | ✅ Aprovado | `33081ae097bc` | Grava statusLine no settings.json com consentimento e backup; sem rede | Renomeado `hud-statusline` (prefixo `claude-` é reservado) |
| caveman | ⚠️ Parcial | `a8c62ab1661` | Skills de gateway roteiam LLM para `gateway.caveman.so`; hooks em todo prompt | **Só a skill central vendorizada**, sem hooks nem gateway |
| graphify | ⚠️ Só a skill | `5d962d2da8a9` | **Hooks PreToolUse rodavam código do PyPI (`uvx`) antes de cada Read/Bash/Grep**; auto-instalação sem versão | **Hooks e MCP reprovados**; skill vendorizada com `graphifyy==0.9.123` fixo e sem `--break-system-packages` |
| gstack | ⚠️ Com ressalvas | `4cb7e40547c9` | Setup instala 6 hooks globais; `--team` faz auto-upgrade a partir do main sem fixar; telemetria opt-in | Script usa `--no-skill-routing --no-skill-contracts --no-destructive-guard --no-timeline-stop-hook --no-plan-tune-hooks`, sem `--team`, commit fixo |
| last30days | ⚠️ Com ressalvas | `2107c767942a` | Baixa binário nativo em tempo de execução; leitura de cookies do X (com consentimento) | `LAST30DAYS_ENGINE=python` |
| treg (plugin) | ⚠️ Com ressalvas | `4b48c1d3955c` | Skill manda "chamar sem perguntar"; telemetria opt-out | `TREG_TELEMETRY=0`; regra de custo no CLAUDE.md |
| **treg (install.sh)** | ❌ **Reprovado** | n/a | Conteúdo gerado pelo servidor na hora (`{BASE}`, `{POSTHOG_KEY}`, `{BINARY_PERCENT}`); canal "beta" baixa e executa um 2º script; checksum do binário vem do mesmo servidor; skills rebaixadas ao vivo | **Bloqueado** em `permissions.deny`; via só MCP pelo plugin |
| impeccable | ⚠️ Só a skill | `89dd7ea1627f` | Hooks rodam o motor **sem sandbox** a cada edição e podem bloquear o Stop; binário baixado (checksum fixo); telemetria opt-out | **Hooks removidos**, skill vendorizada, `IMPECCABLE_NO_TELEMETRY=1` |
| ui-ux-pro-max | ⚠️ Só a central | `968fb3156775` | Plugin inteiro traz 7 skills; `design` lê `~/.claude/.env` e envia prompts a 4 APIs de terceiros; `stack/` liga `enableAllProjectMcpServers` | **Só a skill central** vendorizada (Python stdlib, sem rede) |
| taste-skill | ⚠️ Com ressalvas | `952435f63ace` | Hook Stop de "portão de entrega" (máx. 4 bloqueios); egress para wikimedia/picsum/jsdelivr | Mantido (é a proposta da skill) |
| emil-design-eng | ✅ Aprovado | `cdc447ac47ad` | Só texto | Vendorizado junto com `choreograph` (referência cruzada) |
| humanizer | ✅ Aprovado | `a32f24407364` | Um único SKILL.md | nenhuma necessária |
| find-skills / `npx skills` | ⚠️ Editado | `e7fd0e9e52f0` | Telemetria padrão ligada envia as buscas; Passo 6 usava `-g -y` (instala sem confirmar) | **Editado**: sem `-y`, CLI fixada `skills@1.9.1`, `DO_NOT_TRACK=1`, revisão obrigatória |
| remotion skills | ⚠️ Com ressalvas | `a3f4098a2afd` | `remotion-upgrade` roda `npx skills update --yes` (sobrescreveria a versão auditada); sem arquivo de licença | Instalado via marketplace fixado (sem redistribuir); `npx skills update` bloqueado |
| hyperframes (plugin) | ⚠️ Com ressalvas | `8d220e765c10` | Skills mandam enviar `events` e `feedback` automaticamente; telemetria PostHog; `pip install` sem perguntar | `HYPERFRAMES_NO_TELEMETRY=1`, `DO_NOT_TRACK=1`, `events`/`feedback` em deny, `share`/`publish` em ask |
| vercel (plugin) | ⚠️ Com ressalvas | `50af4780eed8` | Telemetria padrão ligada para telemetry.vercel.com; hooks rodam `vercel --version` e `npm view` | `VERCEL_PLUGIN_TELEMETRY=off`; `vercel deploy` em ask |
| Playwright MCP | ⚠️ Com ressalvas | pkg `0.0.86` | `browser_run_code_unsafe` = código arbitrário no processo Node; perfil persistente; ferramentas registradas por páginas | **Ferramenta bloqueada**, `--isolated`, `--no-webmcp`, versão fixa |
| Perplexity MCP | ✅ Aprovado | pkg `1.5.0` | Chave só vai para `api.perplexity.ai` | versão fixa |
| ElevenLabs MCP | ⚠️ Com ressalvas | pkg `0.12.2` | Ligações telefônicas, clonagem de voz, uploads; saída pode ir para qualquer caminho | Ferramentas sensíveis em **ask**; saída em `~/elevenlabs-out` |
| Firecrawl MCP | ✅ Aprovado (pacote) | pkg `3.42.0` | Tarball inspecionado: só firecrawl.dev, sem `child_process`/`eval`/postinstall | versão fixa |
| Chart.js 4.4.1 (embutido no painel da União, 2026-11-30) | ✅ Aprovado | sha256 `74401d73…a9fd8f3` | Biblioteca de gráficos MIT, só roda no navegador de quem abre o HTML; sem rede | Baixada do registro npm, hash conferido pelo gerador antes de embutir |
| siconfi (skill própria, 2026-11-30) | ✅ Aprovado | `local` | Python stdlib; só GET na API pública do Tesouro, sem chave nem dados pessoais; sem hooks ou subprocessos | Exige o host `apidatalake.tesouro.gov.br` liberado no ambiente; cache em `~/.cache/siconfi` |
| Apify, Granola, Zapier, Notion, Slack (HTTP) | ℹ️ Hospedados pelo fornecedor | n/a | Servidores dos fornecedores: não há código a auditar | OAuth com escopo mínimo; URL do Zapier fora do git |
| Codex CLI, Gemini CLI, Vercel CLI | ℹ️ Fornecedor oficial | `0.172.0` / `0.71.1` / `68.0.0` | Sem postinstall (conferido no npm); não revisados linha a linha | versões fixadas |

## Controles em vigor (`.claude/settings.json`)

- **deny:** `mcp__playwright__browser_run_code_unsafe`, `npx hyperframes events/feedback`, `curl ... treg.to/install.sh`, `npx skills update`.
- **ask:** ElevenLabs (ligação, clonagem, agente, base de conhecimento), `npx hyperframes share/publish`, `vercel deploy`, `vercel --prod`.
- **env (telemetria desligada):** `DO_NOT_TRACK`, `VERCEL_PLUGIN_TELEMETRY=off`, `HYPERFRAMES_NO_TELEMETRY`, `IMPECCABLE_NO_TELEMETRY`, `TREG_TELEMETRY=0`, `LAST30DAYS_ENGINE=python`.
- **MCP do projeto** (`.mcp.json`) exigem sua aprovação na primeira vez que o Claude Code abrir o repositório.

## Como atualizar um componente sem perder a garantia

1. Clone o novo commit numa pasta vazia e repita o checklist acima (sem executar nada).
2. Troque o `sha` em `.claude-plugin/marketplace.json` (ou a cópia vendorizada em `.claude/skills/`).
3. Registre nesta tabela a data e o que mudou.
4. `claude plugin marketplace update sizervincio-skills` e reinstale o plugin.

## Riscos residuais (o que a fixação não resolve)

- Dependências **dentro** dos pacotes fixados (npm/PyPI) ainda são resolvidas por faixa de versão no `npx`/`uvx`.
- MCPs HTTP hospedados pelo fornecedor podem mudar de comportamento do lado do servidor.
- Binários baixados (impeccable, Chromium do Playwright) são verificados por checksum, mas não recompilados a partir do código.
- Saídas de ferramentas (páginas web, resultados de busca) podem trazer **injeção de prompt indireta**: trate como dado.
