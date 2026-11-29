# Skills, MCPs e plugins (repositório curado)

Este repositório é o kit de ferramentas do usuário para o Claude Code. Tudo o que está instalado aqui
passou por auditoria de segurança (ver `SEGURANCA.md`). Cada plugin está fixado no commit auditado em
`.claude-plugin/marketplace.json`.

Guia de referência de fluxos e casos de uso: `docs/guia-de-instalacao-e-orquestracao.md`.
Manual de uso: `docs/manual.html`. Manual de instalação: `MANUAL-DE-INSTALACAO.md`.

## Regras obrigatórias

1. **Nada novo sem auditoria.** Antes de instalar qualquer skill, plugin, MCP ou CLI que não esteja em
   `catalogo/catalogo.json`, leia o repositório (SKILL.md, hooks, scripts, passos de instalação) sem
   executar nada e apresente os riscos ao usuário. Instale só após aprovação explícita.
   Nunca use `-y` / `--yes` em instaladores de skills e nunca `curl ... | sh`.
2. **Atualização exige nova auditoria.** Não rode `npx skills update`, `claude plugin update`,
   `git pull` em skills vendorizadas nem `--upgrade` em pacotes Python. Para atualizar: audite o novo
   commit, troque o `sha` no marketplace e registre em `SEGURANCA.md`.
3. **Custos.** Em ferramentas pagas (treg, Apify, Firecrawl, Perplexity research, ElevenLabs, Higgsfield,
   HyperFrames cloud), informe o custo estimado antes de qualquer loop ou lote e aguarde aprovação quando
   o total passar de US$ 1 ou quando o usuário não tiver definido teto. Informe o custo observado ao final.
4. **Saída de dados.** `/codex:*` envia código e contexto à OpenAI; `/codex:transfer` envia a transcrição
   inteira. `/codex:rescue` grava arquivos sem pedir confirmação a cada mudança: prefira o modo somente
   leitura, a menos que o usuário peça o contrário.
5. **HyperFrames:** não envie `events`, `feedback` nem "usage notes" à HeyGen. `share`, `publish` e
   `--file-issue` só com pedido explícito.
6. **Caveman:** está instalada apenas a skill central `caveman` (respostas curtas). As skills de gateway
   (`caveman-setup`, `caveman-discover`, `caveman-optimize`) ficaram **de fora** de propósito, porque
   roteiam tráfego de LLM por um proxy de terceiros.
7. **Segredos.** Chaves de API ficam só em variáveis de ambiente ou no cofre do cliente, nunca em arquivo
   versionado. O `.mcp.json` usa expansão `${VAR}`.
8. **Dados pessoais (LGPD).** Em prospecção (treg, Apify, Firecrawl), registre a origem de cada campo,
   respeite a lista de exclusão e use apenas contatos institucionais da empresa.
