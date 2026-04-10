---
name: pdf-capa-code
description: >
  Monta PDFs finalizados com capa para o VDE Concursos via Claude Code (terminal).
  Use esta skill sempre que o usuário fornecer um link de pasta do Google Drive de uma
  disciplina e pedir para montar, gerar, processar ou exportar os PDFs com capa — mesmo
  que não use essas palavras exatas. Frases como "monta os PDFs da disciplina X",
  "processa a pasta de Direito Civil", "gera os materiais finalizados" ou "coloca a capa
  nos docs" devem sempre acionar esta skill. Requer gws CLI autenticado e pypdf.
  Versão para Claude Code: usa bash puro, sem osascript.
---

# Skill: Montagem de PDFs com Capa — VDE Concursos (Claude Code)

Recebe o link de uma pasta de disciplina no Google Drive, percorre as subpastas configuradas,
exporta os Google Docs finalizados como PDF, aplica a capa como primeira página e faz upload
do resultado na pasta de destino. Tudo via `gws` CLI rodando diretamente no bash — sem osascript,
sem abrir navegador.

> **Diferença em relação à versão Cowork:** esta skill usa a ferramenta `Bash` do Claude Code
> diretamente. Não há `mcp__Control_your_Mac__osascript` — todos os comandos `gws` e `python3`
> são chamados via `Bash`.

---

## ⚙️ CONFIGURAÇÃO (edite aqui para adaptar a outra organização)

```yaml
# Radicais das seções dentro da pasta da disciplina (busca por "contains", não nome exato)
SECOES:
  - "Teoria Sistematizada"
  - "Caderno de Lei"

# Radical da pasta com os docs prontos (busca por "contains")
RADICAL_FINALIZADOS: "FINALIZADOS"

# Radical da pasta de destino (busca por "contains")
RADICAL_DESTINO: "VERSÃO FINAL"

# Prefixo do arquivo de capa (busca por "contains" dentro da raiz da seção)
PREFIXO_CAPA: "#CAPA"

# Tipo MIME dos documentos fonte (Google Docs nativos)
MIME_DOCUMENTO: "application/vnd.google-apps.document"
```

> Para adaptar a outra organização: edite apenas este bloco CONFIGURAÇÃO.
> Todas as buscas usam "contains" (não nome exato), então prefixos/sufixos nos nomes
> das pastas não afetam o funcionamento.

---

## Pré-requisitos

Todos os comandos rodam **diretamente via Bash** — o Claude Code tem acesso ao terminal do
usuário, então basta usar a ferramenta `Bash` normalmente.

Verificar antes de começar:

```bash
gws --version && gws auth status 2>&1
```

Se `token_valid` não for `true`, orientar o usuário:

```bash
# Instalação em máquina nova (client_secret.json vem do administrador):
npm install -g @googleworkspace/cli
pip3 install pypdf
cp client_secret.json ~/.config/gws/client_secret.json
gws auth login   # abre o navegador uma única vez
```

---

## Fluxo de execução

> Todos os comandos `gws` são chamados via `Bash` (bash puro, sem osascript).
>
> Sempre incluir nos params: `"supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives"`

### Passo 1 — Extrair o folder ID da URL

Da URL do Drive, extrair o ID após `/folders/`:
- `https://drive.google.com/drive/u/1/folders/ABC123` → ID = `ABC123`

### Passo 2 — Listar subpastas da disciplina

```bash
gws drive files list --params '{"q": "\"FOLDER_ID\" in parents and mimeType=\"application/vnd.google-apps.folder\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Filtrar os resultados pelo nome usando `contains` nos radicais configurados.
Por exemplo: manter apenas os que contêm "Teoria Sistematizada" **ou** "Caderno de Lei".
Se nenhuma seção for encontrada, informar o usuário e parar.

### Passos 3 e 4 — Loop por seção (repetir para cada seção encontrada)

> ⚠️ **Cada seção tem sua própria capa.** Os Passos 3 e 4 devem ser executados
> **uma vez para "Teoria Sistematizada" e uma vez para "Caderno de Lei"** (ou para
> quantas seções forem encontradas). Nunca misturar docs de seções diferentes num
> mesmo `batch_config.json` — a capa da Teoria Sistematizada é diferente da do
> Caderno de Lei.

#### Passo 3 — Coletar IDs da seção atual

**a) Subpastas internas** (busca pelo radical "FINALIZADOS" e "VERSÃO FINAL"):

```bash
gws drive files list --params '{"q": "\"SECAO_ID\" in parents and mimeType=\"application/vnd.google-apps.folder\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Do resultado, filtrar no código (não na query) usando comparação **case-insensitive** (`name.lower()`):
- FINALIZADOS_ID → item cujo `name.lower()` contém `"finalizados"`
- VERSAO_FINAL_ID → item cujo `name.lower()` contém `"versão final"` ou `"versao final"`

**b) Capa** — fica na raiz da seção (não dentro de FINALIZADOS):

```bash
gws drive files list --params '{"q": "\"SECAO_ID\" in parents and name contains \"#CAPA\" and mimeType=\"application/pdf\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

**c) Google Docs** dentro de FINALIZADOS:

```bash
gws drive files list --params '{"q": "\"FINALIZADOS_ID\" in parents and mimeType=\"application/vnd.google-apps.document\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

**d) Arquivos já na VERSÃO FINAL** (para verificar duplicatas):

```bash
gws drive files list --params '{"q": "\"VERSAO_FINAL_ID\" in parents", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

**Validações antes de prosseguir por seção:**
- Sem FINALIZADOS? → avisar e pular seção
- Sem VERSÃO FINAL? → avisar e pular seção
- Sem capa (#CAPA)? → avisar e pular seção
- Nenhum Google Doc em FINALIZADOS? → avisar e pular seção

#### Passo 4 — Executar o script para esta seção

Cada seção gera seu próprio `batch_config.json` com a capa e docs daquela seção.
Copiar o script desta skill para `/tmp` (só na primeira seção; reutilizar nas demais) e montar o config:

```bash
cp '<SKILL_DIR>/scripts/process_batch.py' /tmp/process_batch.py
```

Escrever `/tmp/batch_config.json` via Python inline (evita problemas de escaping com heredoc):

```bash
python3 -c "
import json
config = {
  'capa_id': 'ID_DA_CAPA',
  'versao_final_id': 'ID_DA_VERSAO_FINAL',
  'existing_files': ['arquivo1.pdf', 'arquivo2.pdf'],
  'docs': [
    {'id': 'DOC_ID_1', 'name': '1. Nome do documento'},
    {'id': 'DOC_ID_2', 'name': '2. Nome do documento'}
  ]
}
open('/tmp/batch_config.json', 'w').write(json.dumps(config, ensure_ascii=False, indent=2))
print('batch_config.json escrito com sucesso')
"
```

Executar o script para esta seção:

```bash
python3 /tmp/process_batch.py 2>&1
```

Guardar o resultado JSON desta seção e repetir os Passos 3 e 4 para a próxima seção.

> O `<SKILL_DIR>` é o diretório desta skill (onde está este SKILL.md).
> No Claude Code, o caminho pode ser obtido via `~/.claude/skills/pdf-capa-code` ou
> consultando o arquivo de configuração do plugin.
> O script `scripts/process_batch.py` já está bundled — não precisa ser reescrito a cada execução.

### Passo 5 — Apresentar o resultado consolidado de todas as seções

Após processar todas as seções, apresentar na conversa um resumo enxuto por seção:

```
Consumidor · 08/04/2026

📚 Teoria Sistematizada  (4 docs)
  ✓ 2 enviados · ○ 2 já existiam

📚 Caderno de Lei  (3 docs)
  ✓ 3 enviados
```

Legenda:
- ✓ `ok` → enviado com sucesso (N páginas)
- ○ `skipped` → já existia na VERSÃO FINAL, pulado
- ✗ `error` → falhou: [motivo]

Se houver erros, listá-los após o resumo e oferecer reprocessar apenas os que falharam.

---

## Custo estimado em chamadas Bash

| Etapa | Calls |
|---|---|
| Verificação de pré-requisitos (gws version + auth) | 1 |
| Listing inicial (subpastas da disciplina) | 1 |
| Listings por seção (×N seções): subpastas + capa + docs + versão final | 4 × N |
| Copiar script + escrever batch_config | 2 |
| Executar script (processa N docs internamente) | 1 |
| **Total (2 seções)** | **~13** |

---

## Referências

- `references/troubleshooting.md` — erros comuns e como resolver
