# Guia de instalação e orquestração de ferramentas para assistentes de IA

Use este arquivo como referência de projeto ou anexe-o a uma conversa. Comece pelo resultado desejado, identifique quais recursos o seu assistente oferece e instale apenas os componentes necessários para produzir e conferir esse resultado. Por exemplo, para transformar fotos de um veículo em uma vitrine 3D, bastam um modelo que leia imagens, uma forma de salvar HTML e um navegador com WebGL. Para responder a um formulário enquanto o chat está fechado, é necessário também um serviço que receba o evento, como o n8n.

**Navegação** · [Configuração por ambiente](#ambiente) · [Instalação por tipo](#instalacao) · [Catálogo dos 42](#catalogo) · [Revisão com Codex](#revisao) · [Dez fluxos comerciais](#vendas) · [Prospecção com treg](#treg) · [Showroom 3D](#showroom) · [Dez regras de CSS](#design) · [Diagnóstico e fontes](#diagnostico)

<a id="ambiente"></a>

## 1. Como aplicar o guia na sua IA

O **cliente** é o aplicativo ou serviço que hospeda a conversa. Ele determina se a IA pode abrir arquivos, executar programas, receber eventos ou conectar contas. A mesma instrução de revisão funciona em vários modelos. O comando que abre o revisor depende do cliente.

| Onde você trabalha | Onde colocar as instruções | Como a tarefa chega às ferramentas |
|---|---|---|
| Claude Code | Referencie este guia em `CLAUDE.md` na raiz. Regras específicas podem ficar em `.claude/rules/` e skills em `.claude/skills/<nome>/SKILL.md`. | Terminal, plugins, conectores e MCP habilitados na sessão. Comandos que começam com `/plugin` são digitados dentro do Claude Code. |
| Codex com projeto local | Referencie este guia no `AGENTS.md` do projeto. Para uma skill de projeto em clientes Codex compatíveis, use `.agents/skills/<nome>/SKILL.md`. | Ferramentas do ambiente e MCP disponível no cliente. Use `codex mcp --help` na CLI para consultar o registro de servidores. |
| Cursor | Crie uma regra em `.cursor/rules/<nome>.mdc` com o escopo do projeto e uma referência à seção pertinente. | Configure o servidor no painel de MCP ou no arquivo aceito pela versão instalada. Confirme que o agente recebeu as ferramentas. |
| Gemini, ChatGPT ou outro chat com anexos | Anexe o Markdown, os insumos e indique a seção a usar. Quando houver instruções de projeto, salve ali a referência. | Use os recursos disponíveis na conversa, como leitura de imagens, geração de arquivos e conectores. Para etapas locais, receba o arquivo ou o comando e leve-o ao ambiente de execução. |
| API própria ou modelo local, inclusive Ollama | A aplicação carrega a seção pertinente como contexto e mantém os arquivos e o histórico necessários. | A aplicação registra funções ou implementa um cliente MCP, valida os argumentos, executa as chamadas e devolve os resultados ao modelo. Um agendador ou webhook inicia os trabalhos recorrentes. |

### Texto para iniciar uma tarefa em qualquer cliente

> Use o guia anexado para entregar **[resultado]** a partir de **[arquivos ou fontes]**. O ambiente é **[cliente, sistema operacional e projeto]**. A saída deve ser **[formato e destino]**. As ações autorizadas são **[ler, criar arquivo local, alterar projeto, publicar etc.]**, com limite de **[valor, se aplicável]**. Identifique os recursos disponíveis e escolha o fluxo correspondente. Para cada dependência que faltar, informe sua origem, onde instalar e como conferir. Execute as etapas disponíveis dentro desse escopo. Entregue o resultado com as verificações realizadas e identifique qualquer etapa que dependa de outro ambiente.

### Contrato de execução

1. **Entrada.** Defina o evento ou pedido, um exemplo de entrada e o critério de conclusão. Exemplo comercial: “um formulário de teste gera exatamente uma linha no CRM e um rascunho com o nome e o produto corretos”.
2. **Roteamento.** O assistente seleciona a skill pelo objetivo. A skill descreve o procedimento. O executor pode ser um programa local, um servidor MCP, uma API ou um nó do n8n.
3. **Passagem de dados.** Cada etapa recebe campos explícitos e devolve um arquivo, identificador ou erro. Passe ao revisor a saída e as fontes, como a tabela de preços usada para montar um orçamento.
4. **Verificação.** Confira o resultado no destino. Em automações, registre o identificador do evento, da operação e da saída. Quando o evento se repetir, consulte o registro antes de criar um segundo contato, envio ou reserva.
5. **Entrega.** Informe caminho ou link, resultado do teste, custo observado quando disponível e pendências. Guarde versões do artefato e referências às credenciais no cofre do cliente.

<a id="instalacao"></a>

## 2. Instalação por tipo de componente

| Tipo | O que preparar e onde instalar | Como confirmar |
|---|---|---|
| Skill | Abra o repositório e localize o diretório que contém `SKILL.md`. Leia suas dependências e copie **o diretório completo**, inclusive scripts e referências, para a pasta de skills aceita pelo cliente. Se o projeto oferece instalador, selecione a skill, o cliente e o escopo. | Reabra a sessão, confira o catálogo de skills e peça um exemplo que use a habilidade. Num chat textual, forneça o conteúdo da skill e os arquivos de que ela depende. |
| Plugin | Identifique o cliente compatível e o marketplace do autor. No Claude Code, adicione o marketplace quando necessário, instale o identificador exato e recarregue a sessão. | Abra `/plugin` e confira os comandos registrados. Para portar o fluxo, identifique quais skills, servidores e executáveis o plugin agrupa. |
| MCP local, via stdio | Instale o runtime na máquina que executa o cliente MCP. Cadastre o executável e seus argumentos em campos separados. Configure as variáveis exigidas no ambiente do processo. | Liste as ferramentas e faça uma consulta com entrada conhecida. Se funcionar só no terminal, confira o PATH e o diretório de trabalho do aplicativo. |
| MCP remoto, via HTTP | Cadastre a URL do **endpoint MCP** no cliente. Conclua o OAuth ou configure a credencial indicada pelo provedor. | Confira a conta, o escopo e a lista de ferramentas. Faça uma leitura de um recurso a que essa conta tenha acesso. |
| Conector de conta | No catálogo do cliente, escolha o fornecedor e autorize os dados e ações necessários. No Claude, o caminho indicado nos guias é Customize → Connectors. | Leia um arquivo ou evento de teste. Confira separadamente as permissões de criação, atualização e envio que o fluxo exige. |
| CLI ou biblioteca | Instale a CLI no sistema que vai executá-la. Instale bibliotecas dentro do projeto ou do ambiente virtual. Em um agente remoto, preparar o notebook pessoal só atende às etapas executadas nele. | Consulte a versão e produza uma saída mínima, como um PNG com Puppeteer ou um trecho de áudio com ffmpeg. |
| API de modelo | Ative a API no provedor e forneça a credencial pelo cofre ou pela variável de ambiente da aplicação. Escolha um modelo com a modalidade necessária. | Faça uma chamada pequena e confira a resposta e o consumo no painel. Uma assinatura de chat pode ter faturamento separado da API. |

**Exemplo de skill.** Na raiz do projeto, o comando abaixo seleciona Humanizer no repositório do autor e direciona a instalação ao Claude Code. No instalador, confira o destino. A opção adicional `-g` amplia o escopo para o usuário. Em outros clientes, consulte os destinos de `npx skills add --help`.

```sh
npx skills add blader/humanizer --skill humanizer -a claude-code
```

**Exemplo de MCP local.** Este trecho serve para clientes cujo esquema JSON usa `mcpServers`. Mescle a entrada com a configuração existente. Clientes com TOML, CLI ou painel gráfico recebem os mesmos valores em sua própria sintaxe.

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"]
    }
  }
}
```

**Exemplo de MCP remoto.** Para Notion, use transporte HTTP e a URL abaixo. No Claude Code, execute o primeiro comando no terminal e abra `/mcp` na sessão para autenticar. No Codex CLI, use o segundo no lugar do primeiro e, quando o servidor solicitar OAuth, execute o terceiro. Teste pedindo o título de uma página de exemplo compartilhada com a conta.

```sh
# Claude Code
claude mcp add --transport http notion https://mcp.notion.com/mcp

# Codex CLI
codex mcp add notion --url https://mcp.notion.com/mcp
codex mcp login notion
```

**Pré-requisitos.** Verifique conforme a seleção: Git para projetos e revisão de diffs, Node.js com npm/npx para pacotes JS, Python em ambiente virtual para scripts e Whisper, ffmpeg para mídia. Os PDFs indicam Node 22.20+ para o instalador de skills, Python 3.12+ para treg e last30days e Python 3.10+ com uv para graphify. Confira o requisito da versão selecionada no README. `node --version`, `python3 --version` e `git --version` verificam instalações existentes. Para tarefas recorrentes, registre a versão que passou no teste antes de atualizar.

<a id="catalogo"></a>

## 3. Catálogo dos 42 complementos

Os comandos com barra são comandos de sessão do Claude Code. Os demais exemplos de CLI são de terminal. Nas linhas “HTTP”, copie a URL para o cliente MCP. Em conectores gerenciados, o caminho é a página do fornecedor ou o catálogo do cliente. Comandos e endpoints refletem os materiais de origem. Confirme a versão, as permissões e as condições de cobrança na fonte ao instalar.

### Construir e testar

| Nº | Componente e função | Instalação ou configuração | Origem |
|---|---|---|---|
| 1 | Superpowers · planejar e testar mudanças | `/plugin install superpowers@claude-plugins-official` | [obra/superpowers](https://github.com/obra/superpowers) |
| 2 | gstack · planejamento, revisão e QA | Com Git e Bun, clone o repo em `~/.claude/skills/gstack`. Revise e execute `./setup` dentro da pasta. O setup prepara também o navegador de teste. | [garrytan/gstack](https://github.com/garrytan/gstack) |
| 3 | graphify · consultar um grafo do projeto | `uv tool install graphifyy`, depois `graphify install`. Observe os dois “y” do pacote. | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) |
| 4 | GitHub CLI · issues, PRs e CI | macOS: `brew install gh`. Windows: `winget install --id GitHub.cli`. Autentique com `gh auth login` e confira com `gh auth status`. | [cli/cli](https://github.com/cli/cli) |
| 5 | Vercel · projetos, logs e deploy | CLI: `npm i -g vercel`. Integração no Claude: `/plugin install vercel@claude-plugins-official`. Confira equipe e projeto de destino antes do deploy. | [CLI](https://vercel.com/docs/cli) |
| 6 | Playwright MCP · testar interface no navegador | Use o exemplo stdio da seção 2 ou `claude mcp add playwright -- npx -y @playwright/mcp@latest`. | [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) |
| 7 | Codex no Claude Code · segunda revisão | Marketplace `openai/codex-plugin-cc`, plugin `codex@openai-codex`. Siga a seção 4 para login e teste. | [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc) |
| 8 | Claude HUD · contexto e progresso da sessão | `/plugin marketplace add jarrodwatts/claude-hud` → `/plugin install claude-hud@claude-hud` → `/claude-hud:setup`. | [jarrodwatts/claude-hud](https://github.com/jarrodwatts/claude-hud) |

### Design e animação

| Nº | Componente e função | Instalação ou configuração | Origem |
|---|---|---|---|
| 9 | Figma · ler componentes e variáveis do arquivo | HTTP: `https://mcp.figma.com/mcp`. Autentique e teste com o link de um frame compartilhado. | [Servidor Figma](https://developers.figma.com/docs/figma-mcp-server/) |
| 10 | UI UX Pro Max · definir o sistema visual | `/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill` → `/plugin install ui-ux-pro-max@ui-ux-pro-max-skill`. | [Repositório](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) |
| 11 | Impeccable · refinar uma interface | `npx impeccable install`. Escolha o cliente e o escopo oferecidos pelo instalador. | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) |
| 12 | Taste Skill · direção de arte de front-end | `npx skills add Leonxlnx/taste-skill --skill design-taste-frontend`. | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) |
| 13 | emil-design-eng · interação e movimento | `npx skills add emilkowalski/skills --skill emil-design-eng`. | [emilkowalski/skills](https://github.com/emilkowalski/skills) |
| 14 | HyperFrames · renderizar HTML animado em vídeo | No Claude: `/plugin install hyperframes@claude-plugins-official`. Confira o runtime Node e exporte um clipe curto. | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) |
| 15 | Remotion · vídeo programado em React | `npx skills add remotion-dev/skills`. Para renderizar, configure também um projeto Remotion e suas dependências. | [Skills](https://github.com/remotion-dev/skills) · [Documentação](https://www.remotion.dev/docs/ai/skills) |
| 16 | ffmpeg · converter áudio e vídeo | macOS: `brew install ffmpeg`. Em outros sistemas, escolha a distribuição indicada pelo projeto. Teste com `ffmpeg -version`. | [Downloads](https://ffmpeg.org/download.html) |
| 17 | Higgsfield · gerar imagens e vídeos | HTTP: `https://mcp.higgsfield.ai/mcp`. Associe a conta e confira os créditos da geração. | [Integração](https://higgsfield.ai/mcp) |

### Pesquisa e vendas

| Nº | Componente e função | Instalação ou configuração | Origem |
|---|---|---|---|
| 18 | Perplexity · pesquisa com fontes | MCP stdio com executável `npx`, argumentos `-y` e `@perplexity-ai/mcp-server`. Injete `PERPLEXITY_API_KEY` no ambiente do servidor. | [perplexityai/modelcontextprotocol](https://github.com/perplexityai/modelcontextprotocol) |
| 19 | Claude in Chrome · operar o navegador da conta | Instale a extensão do fornecedor em navegador compatível, inicie `claude --chrome` e consulte `/chrome`. | [Extensão](https://claude.com/chrome) |
| 20 | Firecrawl · extrair texto de páginas | HTTP indicado no PDF: `https://mcp.firecrawl.dev/v2/mcp`. Use a URL e o método de autenticação fornecidos para sua conta na documentação vigente. | [MCP Firecrawl](https://docs.firecrawl.dev/mcp-server) |
| 21 | Apify · executar coletores da Store | HTTP: `https://mcp.apify.com`. Autentique e selecione um Actor adequado à fonte e ao orçamento. | [MCP Apify](https://docs.apify.com/platform/integrations/mcp) |
| 22 | last30days · pesquisar menções recentes | `/plugin marketplace add mvanhorn/last30days-skill` → `/plugin install last30days`. Configure as chaves das fontes que for consultar. | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill) |
| 23 | Gemini CLI · consultar modelos Google no terminal | `npm install -g @google/gemini-cli`, depois `gemini` para selecionar a autenticação. Para analisar mídia, confira os formatos aceitos pelo modelo e cliente. | [google-gemini/gemini-cli](https://github.com/google-gemini/gemini-cli) |
| 24 | Humanizer · revisar o estilo de um texto | Instale a skill conforme a seção 2 ou use o marketplace `blader/humanizer` e `/plugin install humanizer@humanizer`. | [blader/humanizer](https://github.com/blader/humanizer) |
| 25 | Metricool · agendar posts e consultar métricas | HTTP: `https://ai.metricool.com/mcp`. Confirme a marca e faça uma consulta ao calendário antes de agendar. | [Fornecedor e planos](https://metricool.com/pricing/) |

### Conteúdo e mídia

| Nº | Componente e função | Instalação ou configuração | Origem |
|---|---|---|---|
| 26 | GPT Image · gerar ou editar imagens | Use geração de imagem no cliente ou a API da OpenAI. Para API, configure `OPENAI_API_KEY` e siga o exemplo do SDK para salvar a imagem devolvida. | [Geração de imagens](https://developers.openai.com/api/docs/guides/image-generation) |
| 27 | Nano Banana · edição de imagens no Gemini | No app, selecione geração ou edição de imagem. Na API Gemini, configure `GEMINI_API_KEY` e escolha um modelo de imagem disponível na conta. | [API Gemini](https://ai.google.dev/gemini-api/docs/image-generation) |
| 28 | ElevenLabs · locução e transcrição | HTTP indicado no PDF: `https://api.elevenlabs.io/v1/mcp`. Para servidor local, siga os requisitos e a autenticação do README. | [elevenlabs/elevenlabs-mcp](https://github.com/elevenlabs/elevenlabs-mcp) |
| 29 | Puppeteer · exportar HTML em PNG | Na pasta do projeto Node, `npm i puppeteer`. Renderize um HTML de teste e confirme o tamanho da captura. | [puppeteer/puppeteer](https://github.com/puppeteer/puppeteer) |
| 30 | Google Drive · ler e salvar arquivos | Ative Google Drive no painel de conectores e selecione a conta. Em automação, use o nó Drive com OAuth. | [Conector](https://claude.com/marketplace/connectors/google-drive) |
| 31 | Granola · consultar notas de reunião | HTTP: `https://mcp.granola.ai/mcp`. Autentique e localize uma reunião conhecida. | [Fornecedor e planos](https://www.granola.ai/pricing) |
| 32 | Whisper · transcrever áudio localmente | Instale ffmpeg, ative um ambiente virtual Python e execute `python -m pip install -U openai-whisper`. Teste com `whisper amostra.wav --language Portuguese`. | [openai/whisper](https://github.com/openai/whisper) |
| 33 | Python · transformar dados e gerar arquivos | Instale Python 3 pelo distribuidor do sistema ou pelo site. Na raiz do projeto, `python3 -m venv .venv` cria um ambiente isolado. | [Downloads](https://www.python.org/downloads/) |

### Escritório e infraestrutura

| Nº | Componente e função | Instalação ou configuração | Origem |
|---|---|---|---|
| 34 | Notion · consultar e atualizar páginas | HTTP: `https://mcp.notion.com/mcp`. Siga o exemplo da seção 2 e selecione o workspace. | [Conector](https://claude.com/marketplace/connectors/notion) |
| 35 | Gmail · buscar mensagens e preparar rascunhos | Ative Gmail em Connectors. Para n8n, configure OAuth no nó Gmail e teste criando um rascunho. | [Conector](https://claude.com/marketplace/connectors/gmail) |
| 36 | Google Calendar · disponibilidade e reservas | Ative Google Calendar em Connectors ou configure OAuth no n8n. Confirme calendário e fuso horário. | [Conector](https://claude.com/marketplace/connectors/google-calendar) |
| 37 | Slack · ler canais e publicar atualizações | Conecte o workspace pelo catálogo e confirme os canais disponíveis ao aplicativo. | [Conector](https://claude.com/marketplace/connectors/slack) |
| 38 | Zapier · executar ações em apps | Crie o servidor no painel Zapier MCP, selecione os apps e as ações e copie a URL de conexão da sua conta. O guia cita `https://mcp.zapier.com/api/v1/connect`. | [Zapier MCP](https://zapier.com/mcp) |
| 39 | Caveman · respostas mais curtas | `/plugin marketplace add JuliusBrussee/caveman` → `/plugin install caveman@caveman`. | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) |
| 40 | find-skills · descobrir skills por tarefa | `npx skills add vercel-labs/skills --skill find-skills`. Leia o repositório retornado antes de instalar a skill escolhida. | [vercel-labs/skills](https://github.com/vercel-labs/skills) |
| 41 | Node.js · executar JS, npm e npx | Instale uma versão compatível com os pacotes escolhidos. Confira `node --version`, `npm --version` e `npx --version` no ambiente de execução. | [Downloads](https://nodejs.org/en/download) |
| 42 | Ollama · executar modelos localmente | Instale a distribuição para seu sistema. Com o serviço ativo, use `ollama run <modelo>` com um nome do catálogo que caiba na memória da máquina. | [ollama/ollama](https://github.com/ollama/ollama) · [Downloads](https://ollama.com/download) |

<a id="revisao"></a>

## 4. Claude Code como executor e Codex como revisor

**Entrada:** um repositório Git com alterações, a referência de comparação e o comportamento esperado. **Saída:** achados vinculados a arquivos, decisão sobre cada achado e resultado dos testes.

1. No terminal do projeto, confira `git status`, `claude --version` e `node --version`. O PDF indica Node 18.18+ para o plugin. Se instalar o Codex CLI separadamente, use `npm install -g @openai/codex`, depois `codex login` e `codex login status`.
2. Dentro do Claude Code, execute as quatro linhas abaixo em sequência. Conclua o login quando solicitado e confira o diagnóstico de prontidão.

```text
/plugin marketplace add openai/codex-plugin-cc
/plugin install codex@openai-codex
/reload-plugins
/codex:setup
```

3. Para revisar alterações locais antes do commit, use `/codex:review`. Para comparar com uma branch, use `/codex:review --base main`, substituindo `main` pela base real. Para questionar decisões, use `/codex:adversarial-review` com foco concreto, como consistência de valores após uma repetição de evento.
4. Consulte `/codex:status` e `/codex:result` para trabalhos em segundo plano. Use `/codex:cancel` para interromper um trabalho. O guia também apresenta `/codex:rescue` para delegar uma investigação ou correção e `/codex:transfer` para transferir contexto. Confira as opções instaladas no menu do plugin.
5. Para cada achado, identifique arquivo, condição, efeito e teste. Em caso de discordância, execute o teste que distingue as duas interpretações. O portão opcional de revisão é ativado por `/codex:setup --enable-review-gate` e desativado por `/codex:setup --disable-review-gate`. Considere o consumo adicional de cada rodada.

**Em outro cliente:** forneça o diff, os requisitos e o resultado dos testes a uma sessão revisora. Peça: “Para cada regressão, mostre o trecho alterado, a entrada afetada e o resultado esperado. Indique como verificar a correção”. A sessão executora recebe os achados selecionados e repete os testes.

<a id="vendas"></a>

## 5. Dez fluxos comerciais com IA e n8n

O n8n recebe eventos, chama o modelo, espera uma resposta humana e grava o resultado mesmo quando a conversa está fechada. Para uma tarefa avulsa, o chat pode receber a mesma entrada por arquivo e devolver o rascunho. A tabela abaixo identifica as etapas que precisam de execução contínua ou de uma conta conectada.

**Preparação.** Abra um workspace n8n Cloud ou siga a instalação auto-hospedada do projeto. Crie um workflow de teste. Para executar localmente com Node compatível, `npx n8n` inicia a interface de configuração. Gatilhos externos precisam de uma URL de webhook alcançável pelo provedor. Configure as credenciais somente para os nós do fluxo escolhido: API do modelo, Google OAuth para Sheets/Docs/Drive/Gmail/Calendar, token do CRM e credenciais WhatsApp Business Cloud da Meta quando aplicável. Para voz, acrescente Twilio e ElevenLabs. [Repositório n8n](https://github.com/n8n-io/n8n) · [Instalação](https://docs.n8n.io/hosting/) · [OAuth Google](https://docs.n8n.io/integrations/builtin/credentials/google/oauth-single-service/) · [WhatsApp no n8n](https://docs.n8n.io/integrations/builtin/credentials/whatsapp/)

| Fluxo | Gatilho → execução → saída | Instrução para o modelo ou critério de decisão |
|---|---|---|
| 1. Voz | Chamada recebida na Twilio → ElevenLabs Agents → webhook de consulta → horários no Calendar → confirmação da pessoa → webhook de reserva → evento e registro no Sheets. | Identifique-se como assistente virtual. Repita nome, data, fuso e horário antes de reservar. Ofereça atendimento humano. |
| 2. Orçamento | Formulário, Gmail ou WhatsApp → tabela de preços → extração estruturada de itens → cálculo → modelo Docs → PDF no Drive → aprovação → envio e registro. | Devolva código do item e quantidade. Valide preço e total na tabela por cálculo determinístico. Encaminhe itens desconhecidos ao responsável. |
| 3. Leads | Agendamento → fontes autorizadas → normalização → classificação → atualização ou criação no Sheets e no CRM. | Para cada empresa, dê nota de aderência de 1 a 5 com evidência e informação faltante. Use identificador estável para deduplicar. |
| 4. Resposta imediata | Form ou WhatsApp Trigger → registro do evento → modelo lê interesse e histórico → canal permitido → atualização de status → espera → aviso ao vendedor. | Responda ao pedido com uma pergunta curta. Encaminhe ao vendedor quando faltar dado para responder. Confira consentimento e janela do canal. |
| 5. Follow-up | Agendamento em dias úteis → filtrar orçamentos abertos → ler histórico → gerar retorno → aprovação → envio → atualizar data e contador. | Retome um detalhe real do orçamento e faça uma pergunta. O PDF usa três dias de intervalo e encerra após três retornos sem resposta. Pare imediatamente em caso de saída. |
| 6. Bastidor | Webhook da loja → validar campos → atualizar etapa no CRM → registrar venda → avisar financeiro e equipe. | Reserve a IA para classificação ou resumo. Valide montantes e identificadores com regras fixas. Trate repetição do evento sem duplicar a venda. |
| 7. Proposta | Mudança de etapa ou notas da reunião → cases e tabela aprovados → modelo de Docs/Slides → PDF no Drive → aprovação → envio → CRM. | Inclua problema, escopo, entregáveis, cronograma, investimento e próximo passo. Destaque condições que ainda dependem da equipe. |
| 8. Marketing | Agenda semanal → oferta e datas no Sheets → calendário e textos → aprovação → publicação orgânica → consulta de métricas → relatório. | Relacione cada peça a objetivo, canal e data. Apresente a verba de mídia paga separadamente para decisão do responsável. |
| 9. Conteúdo | Nova pauta → pesquisa com fontes → versão longa segundo o guia de voz → adaptações LinkedIn/Instagram/X → aprovação → publicação e registro dos links. | Preserve evidências e ajuste abertura, formato e chamada para ação a cada canal. Confira os acessos de publicação de cada conta. |
| 10. Recrutamento | Requisição da vaga → descrição → formulário de candidatura → extração do currículo → quadro de evidências → decisão humana → agenda e retorno. | Aponte evidências relacionadas aos requisitos profissionais. Registre lacunas como perguntas para entrevista. A decisão de seleção cabe ao responsável pela vaga. |

**Primeiro fluxo para reproduzir.** Monte um Form Trigger com nome, contato e interesse → Edit Fields para normalizar os campos → Google Sheets para registrar o lead → nó de modelo de chat com saída estruturada `{assunto, mensagem, precisa_de_vendedor}` → nó IF → rascunho Gmail ou alerta interno. Use cinco leads fictícios, incluindo um pedido sem produto, e repita um evento com o mesmo identificador. Confira as linhas, os rascunhos e o encaminhamento. Depois, substitua o rascunho pela ação de envio prevista no fluxo aprovado. No WhatsApp, confirme o opt-in e as regras de janela e template da conta. Configure um workflow com Error Trigger, identificador da execução e aviso ao responsável. [Nó AI Agent](https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.agent/) · [Error Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.errortrigger/)

<a id="treg"></a>

## 6. Prospecção com treg e uma skill reutilizável

O treg dá acesso a provedores de busca por uma interface comum. O fluxo recebe nicho, cidade, quantidade desejada e teto de gasto. Entrega uma lista deduplicada, a origem dos campos e o custo observado. O envio de mensagens é uma etapa comercial posterior.

1. Abra o repositório e a página de instalação do seu cliente. No procedimento de terminal do PDF, o instalador requer Python 3.12+. Para inspecionar o instalador no macOS ou Linux, baixe-o antes de executá-lo. [superdesigndev/treg](https://github.com/superdesigndev/treg) · [Integração com Claude Code](https://treg.to/agents/claude-code)
2. No terminal, na pasta de trabalho, siga as etapas abaixo. Confira o destino exibido pelo registro MCP. Guarde o token na configuração privada do cliente.

```sh
curl -fsSL https://treg.to/install.sh -o treg-install.sh
less treg-install.sh
# Após revisar o arquivo e escolher instalar:
sh treg-install.sh
treg login
treg mcp install
treg catalog search "google maps places"
treg catalog get treg.google.serp.maps
treg catalog search "find work email by domain"
treg balance
```

3. Abra o catálogo de ferramentas do cliente e confira se o servidor responde. Consulte o preço atual de busca e enriquecimento. Estime o custo do piloto, faça uma busca pequena e compare o saldo antes e depois. [Preços](https://treg.to/pricing) · [Tomba](https://treg.to/tools/tomba)
4. Para repetir o processo, salve o bloco abaixo como `prospectar-empresas/SKILL.md` dentro da pasta de skills do cliente escolhido. Em um chat textual, use o bloco como instrução e forneça uma exportação das fontes para as etapas de organização.

```markdown
---
name: prospectar-empresas
description: Organiza e qualifica uma lista de empresas por nicho e cidade, com fonte e custo por etapa.
---

Receba nicho, cidade, bairros, critérios de aderência, quantidade e limite de gasto.
Consulte o catálogo e estime busca e enriquecimento antes do piloto.
Busque por região com país br e idioma pt. Preserve o identificador da origem.
Normalize telefone, domínio e endereço. Confira filiais antes de mesclar registros.
Procure o contato institucional publicado no site. Se necessário e dentro do teto,
consulte o provedor de e-mail por domínio. Registre o estado da verificação.
Use campo vazio quando não houver dado. Respeite a lista de exclusão.
Exporte leads.csv com empresa, bairro, telefone, site, email, estado_email,
nota_google, avaliacoes, fonte_por_campo, data_coleta, aderencia e justificativa.
Associe chamadas e custos por identificador, inclusive as buscas sem retorno.
Entregue os totais únicos, a cobertura de cada campo e o custo por lead qualificado.
```

**Validação.** Abra uma amostra das URLs de origem e confira se os contatos pertencem à empresa correta. Calcule custo por empresa única, por e-mail verificado e por lead qualificado dividindo o gasto pelo respectivo total. Informe “sem base de cálculo” se o denominador for zero. Para uso comercial, registre finalidade, base legal aplicável, canal permitido e pedidos de exclusão. [Orientações da ANPD](https://www.gov.br/anpd/pt-br) · [Política WhatsApp Business](https://whatsappbusiness.com/pt-br/policy/)

<a id="showroom"></a>

## 7. Das fotos de um veículo a um showroom 3D

**Entrada:** fotos dianteira em três quartos, lateral e traseira em três quartos, versão, ano, ficha técnica e cores. **Entrega:** um modelo ilustrativo navegável e um `index.html` testado. Para uso comercial, identifique quais medidas vieram da montadora e quais partes foram estimadas pelas fotos.

**Ambiente.** Use um modelo com visão para a ficha e um editor de HTML ou Canvas para a cena. A biblioteca é Three.js. O PDF usa a versão `0.187.0`; confira a disponibilidade da versão escolhida e use a mesma para o núcleo e os addons. Com um projeto Node, instale `npm install --save-exact three@0.187.0` e use o bundler do projeto. Para um HTML único, use um import map antes do primeiro módulo. Sirva a pasta localmente com `python3 -m http.server 8000 --bind 127.0.0.1` e abra `http://127.0.0.1:8000`. O HTML com CDN precisa de rede para carregar a biblioteca. [mrdoob/three.js](https://github.com/mrdoob/three.js) · [Instalação](https://threejs.org/manual/en/installation.html)

```html
<script type="importmap">
{
  "imports": {
    "three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/"
  }
}
</script>
```

| Etapa | Pedido que pode ser usado em qualquer IA | Resultado a conferir |
|---|---|---|
| 1. Ficha | “Leia as fotos e a ficha. Monte uma tabela em metros com dimensões, eixos, pneus e peças visíveis. Marque cada estimativa e sua fonte.” | Comprimento, largura, altura e entre-eixos batem com a versão escolhida. |
| 2. Veículo | “Crie a cena com uma unidade por metro, frente em +Z, peças agrupadas, um pivô por roda e OrbitControls. Centralize os parâmetros em FICHA.” | O carro gira, a câmera mantém o piso visível e as rodas continuam presas à carroceria. |
| 3. Direção | “Acrescente direção na neve, velocidade em km/h, suspensão e comandos por teclado e toque.” | Uma função de altura governa piso e rodas. A frente acompanha a aceleração e os botões respondem no celular. |
| 4. Vista explodida | “Separe grupos por função, identifique motor e rodas e permita voltar à montagem original.” | Cada peça retorna à posição original depois de alternar a vista. |
| 5. Modos | “Implemente Vitrine, Wireframe e Raio X. Guarde os materiais originais para restaurá-los.” | Alternar modos repetidamente mantém cor, transparência e desempenho. |
| 6. Showroom | “Conecte seletores de cor e versão, especificações e preços em reais aos dados fornecidos.” | A troca de versão mantém o preço correspondente. Use aviso de imagem ilustrativa e identifique preços ausentes. |
| 7. Entrega comercial | “Prepare uma demonstração e um rascunho de apresentação à concessionária com link, escopo e ajustes incluídos.” | A demonstração abre no celular. Os recursos descritos podem ser experimentados. |

**Diagnóstico da cena.** Para tela branca, leia o primeiro erro do console e confira import map, `type="module"` e versão de OrbitControls. Para rodas soltas, confira parentesco, centro do pivô e eixo de rotação. Para o carro atravessando o chão, use uma única função de terreno e posicione o centro de cada roda um raio acima do ponto de contato. Para arquivo truncado, retome a última versão funcional e peça apenas a próxima alteração. Para lentidão, limite a resolução a duas vezes a densidade de pixels, reaproveite partículas e use uma luz com sombra. Guarde um HTML funcional por etapa. Quando a publicação fizer parte do pedido, publique a pasta com `index.html` no destino autorizado e teste a URL em outro dispositivo. [GitHub Pages](https://docs.github.com/pages) · [Netlify Drop](https://app.netlify.com/drop)

<a id="design"></a>

## 8. Dez regras de CSS como instrução de projeto

Copie as regras aplicáveis para a convenção do seu cliente indicada na seção 1. Para auditar uma interface existente, peça: “Localize cada ocorrência, cite componente e linha, proponha a menor mudança e descreva como validá-la no navegador”. Os valores abaixo são pontos de partida do PDF. Confira contraste, identidade visual e comportamento do componente no projeto real.

| Regra | Aplicação | Verificação visual |
|---|---|---|
| 1. Raios concêntricos | Use raio interno igual ao externo menos a distância entre as bordas, com mínimo zero. Exemplo: 24 px de raio externo e 8 px de recuo resultam em 16 px internos. | Os arcos mantêm distância uniforme nos cantos. |
| 2. Bordas translúcidas | Experimente `rgb(0 0 0 / 0.12)` no tema claro e branco com transparência no escuro. | Confira a borda em todas as superfícies, especialmente sobre fotos e em controles que precisam de contraste. |
| 3. Paleta OKLCH | Para cores irmãs, mantenha L e C e varie o matiz. Ajuste o croma para cores reproduzíveis na tela. | Meça o contraste real entre texto e superfície. |
| 4. Gradientes | Declare primeiro um gradiente convencional e depois `linear-gradient(90deg in oklch, #2563eb, #f59e0b)`. | Confira o ponto médio e o comportamento do navegador de destino. |
| 5. Traço dos ícones | Para ícone de 20 px junto de texto de 16 px, o guia sugere traço 1,75 / 2 / 2,5 / 2,75 para pesos 400 / 500 / 600 / 700. | Observe na escala real e ajuste à fonte e ao desenho. |
| 6. Bordas do carrossel | Use `mask-image` com gradiente horizontal transparente nas pontas e opaco no centro. Acrescente `-webkit-mask-image` quando necessário. | Mantenha primeiro e último itens, foco e controles legíveis. |
| 7. Troca de ícone | Sobreponha os ícones e alterne opacidade e leve desfoque. Respeite `prefers-reduced-motion`. | A troca mantém o botão no mesmo lugar e o nome acessível corresponde ao estado. |
| 8. Profundidade no tema escuro | Aumente gradualmente a luminosidade da página para cartão e menu. Use bordas discretas entre níveis. | O menu aberto se distingue do cartão e o texto permanece legível. |
| 9. Altura no celular | Declare `min-height: 100vh` e depois `min-height: 100dvh`. Escolha `100svh` quando a estabilidade durante a rolagem for prioritária. | Abra e recolha a barra do navegador em um celular real. |
| 10. Fotos sobre fundo claro | Aplique `mix-blend-mode: multiply` à imagem de fundo branco e `isolation: isolate` ao cartão. | Verifique fidelidade da cor e detalhes brancos do produto. Se a mistura os prejudicar, use um recorte com transparência. |

**Aceite de interface.** Registre capturas antes e depois na mesma largura, confira claro/escuro, navegação por teclado e toque, contraste de texto e a tela móvel. Um teste com Playwright pode repetir o percurso. A altura dinâmica e a resposta ao toque também merecem uma passada no aparelho de destino. [OKLCH](https://oklch.com/) · [Traços de ícones Lucide](https://lucide.dev/guide/react/basics/stroke-width) · [Unidades de viewport](https://caniuse.com/viewport-unit-variants)

<a id="diagnostico"></a>

## 9. Diagnóstico e manutenção

| Sintoma | Próxima verificação |
|---|---|
| A skill existe no disco e o cliente não a encontra | Confira nome e posição de `SKILL.md`, cabeçalho exigido pelo cliente, raiz do projeto e escopo da instalação. Reabra a sessão e consulte o catálogo. |
| O comando com barra é desconhecido | Confira o cliente, o marketplace e o identificador do plugin. Recarregue. Em outro aplicativo, use o adaptador correspondente da seção 1. |
| O MCP aparece desconectado | Para stdio, confira executável, argumentos, runtime e ambiente do processo. Para HTTP, confira endpoint MCP, autenticação e compatibilidade do transporte. |
| A conta conecta, mas o arquivo não aparece | Confira o usuário, workspace, pasta compartilhada e escopos do OAuth. Refaça a leitura com um recurso conhecido. |
| Uma automação duplicou registros | Reprocesse um evento de teste com o mesmo ID. Confira a chave única no destino e o estado persistido antes de repetir escrita ou envio. |
| O serviço gastou mais que o estimado | Compare quantidade de chamadas, paginação, repetições e operações cobradas. Registre consumo observado e ajuste o tamanho do próximo lote. |

Para atualizar um componente, anote cliente, origem, versão atual, destino da instalação e teste de aceite. Faça a atualização e repita o mesmo teste. Para desativar, remova o registro no escopo em que foi criado e revogue a autorização no provedor quando o acesso à conta deixar de ser necessário.

## 10. Origem e abrangência

| PDF fornecido | Conteúdo incorporado |
|---|---|
| 42 complementos Claude — instalação | Inventário numerado, famílias de instalação, destinos e caminhos de fornecedores e repositórios. |
| Plugin Codex + Claude Code — guia completo | Instalação, autenticação, revisão normal, segunda revisão, delegação e acompanhamento. |
| Agentes de IA que vendem — 10 fluxos e prompts | Gatilhos, credenciais, processamento, aprovação, registros e saídas dos dez fluxos. |
| treg + Claude Code — lista de leads | Registro do MCP, consulta ao catálogo, estimativa de custo, enriquecimento, skill e validação do CSV. |
| Guia Gemini — da foto de carro ao modelo 3D | Insumos, dependências web, sete etapas do showroom e diagnóstico dos erros de renderização. |
| 10 ajustes finos de design CSS para o agente | Dez regras reutilizáveis, locais de configuração por cliente e critérios de auditoria visual. |

Este guia consolida os procedimentos dos PDFs. Os exemplos de adaptação entre clientes e de testes de aceite foram acrescentados para uso prático. Os links identificam a origem para consulta. A disponibilidade atual dos endpoints, os planos, os preços e a execução das instalações não foram validados nesta consolidação.
