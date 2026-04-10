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
license: MIT
compatibility:
  tools:
    - Bash
  requires:
    - gws CLI (npm install -g @googleworkspace/cli)
    - pypdf (pip3 install pypdf)
    - Python 3
metadata:
  version: "1.0.0"
  author: CristianoPonte
  organization: VDE Concursos
---

# Skill: Montagem de PDFs com Capa — VDE Concursos (Claude Code)

Recebe o link de uma pasta de disciplina no Google Drive, percorre as subpastas
configuradas, exporta os Google Docs finalizados como PDF, aplica a capa como
primeira página e faz upload do resultado na pasta de destino. Tudo via `gws` CLI
rodando diretamente no bash — sem osascript, sem abrir navegador.

> **Diferença em relação à versão Cowork:** esta skill usa a ferramenta `Bash` do
> Claude Code diretamente. Não há `mcp__Control_your_Mac__osascript` — todos os
> comandos `gws` e `python3` são chamados via `Bash`.

---

## Quando usar / não usar

**Usar quando:**
- O usuário fornecer um link de pasta do Google Drive de uma disciplina
- Frases como: "monta os PDFs", "processa a pasta de X", "gera os materiais finalizados", "coloca a capa nos docs", "exporta os PDFs"

**Não usar quando:**
- O usuário quiser apenas listar arquivos do Drive sem processar
- O usuário fornecer PDFs locais (sem envolvimento de Google Drive)
- Não há `gws` CLI disponível (orientar instalação antes de prosseguir)

---

## Inputs necessários

| Input | Formato | Exemplo |
|-------|---------|---------|
| Link da pasta da disciplina | URL do Google Drive | `https://drive.google.com/drive/u/1/folders/ABC123` |

---

## Configuração (adapte aqui para outra organização)

```yaml
SECOES:
  - "Teoria Sistematizada"
  - "Caderno de Lei"

RADICAL_FINALIZADOS: "FINALIZADO"
RADICAL_DESTINO: "VERSÃO FINAL"
PREFIXO_CAPA: "#CAPA"
MIME_GDOC:  "application/vnd.google-apps.document"
MIME_DOCX:  "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
```

> Todas as buscas usam "contains" (não nome exato). Prefixos/sufixos nos nomes
> das pastas não afetam o funcionamento.

---

## Pré-requisitos

Verificar antes de começar:

```bash
gws --version && gws auth status 2>&1
```

Se `token_valid` não for `true`, orientar o usuário:

```bash
npm install -g @googleworkspace/cli
pip3 install pypdf
cp client_secret.json ~/.config/gws/client_secret.json
gws auth login   # abre o navegador uma única vez
```

> Sempre incluir nos params do gws:
> `"supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives"`

---

## Passo a passo

### Passo 1 — Extrair o folder ID da URL

Da URL do Drive, extrair o ID após `/folders/`:

```
https://drive.google.com/drive/u/1/folders/ABC123 → ID = ABC123
```

### Passo 2 — Listar subpastas da disciplina

```bash
gws drive files list --params '{"q": "\"FOLDER_ID\" in parents and mimeType=\"application/vnd.google-apps.folder\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Filtrar pelo nome usando "contains" nos radicais configurados.
Se nenhuma seção for encontrada, informar o usuário e parar.

### Passos 3 e 4 — Loop por seção

> ⚠️ Cada seção tem sua própria capa. Execute os passos 3 e 4 uma vez por seção.
> Nunca misture docs de seções diferentes num mesmo `batch_config.json`.

#### Passo 3 — Coletar IDs da seção atual

**a) Subpastas internas** (busca pelo radical "FINALIZADO" e "VERSÃO FINAL"):

```bash
gws drive files list --params '{"q": "\"SECAO_ID\" in parents and mimeType=\"application/vnd.google-apps.folder\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Filtrar no código (não na query) com comparação case-insensitive (`name.lower()`):
- `FINALIZADO_ID` → item cujo `name.lower()` contém `"finalizado"` (sem 's')
- `VERSAO_FINAL_ID` → item cujo `name.lower()` contém `"versão final"` ou `"versao final"`

**b) Capa** — fica na raiz da seção (não dentro de FINALIZADOS):

```bash
gws drive files list --params '{"q": "\"SECAO_ID\" in parents and name contains \"#CAPA\" and mimeType=\"application/pdf\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

**c) Documentos** dentro de FINALIZADO (Google Docs nativos **e** arquivos .docx):

```bash
gws drive files list --params '{"q": "\"FINALIZADO_ID\" in parents and (mimeType=\"application/vnd.google-apps.document\" or mimeType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document\")", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name,mimeType)"}' 2>&1
```

> Incluir `mimeType` nos fields é obrigatório — o script usa essa informação para decidir
> se exporta diretamente (Google Docs) ou converte via Drive API (`.docx`).

**d) Arquivos já na VERSÃO FINAL** (para verificar duplicatas):

```bash
gws drive files list --params '{"q": "\"VERSAO_FINAL_ID\" in parents", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

#### Passo 4 — Executar o script para esta seção

Copiar o script para `/tmp` (só na primeira seção; reutilizar nas demais):

```bash
cp '<SKILL_DIR>/scripts/process_batch.py' /tmp/process_batch.py
```

Escrever `/tmp/batch_config.json` via Python inline:

```bash
python3 -c "
import json
config = {
  'capa_id': 'ID_DA_CAPA',                  # null para busca automática em FINALIZADO
  'capa_fallback_folder_id': 'FINALIZADO_ID', # usado somente se capa_id for null
  'versao_final_id': 'ID_DA_VERSAO_FINAL',
  'existing_files': ['arquivo1.pdf', 'arquivo2.pdf'],
  'docs': [
    {'id': 'DOC_ID_1', 'name': '1. Nome do documento', 'mimeType': 'application/vnd.google-apps.document'},
    {'id': 'DOC_ID_2', 'name': '2. Nome do documento', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
  ]
}
open('/tmp/batch_config.json', 'w').write(json.dumps(config, ensure_ascii=False, indent=2))
print('batch_config.json escrito com sucesso')
"
```

> **Comportamentos automáticos do script:**
> - Se `capa_id` for `null`, o script busca automaticamente `#CAPA` dentro de `capa_fallback_folder_id`.
> - Nomes de arquivo com `.docx` no meio (ex.: `"doc. docx (rev)"`) são limpos automaticamente.
> - Duplicatas na lista `docs` (mesmo nome resultante) geram aviso e são ignoradas.
> - Docs temporários `_vde_temp_*` criados no Drive são apagados mesmo em caso de crash (Ctrl+C).
> - Até 3 documentos são processados em paralelo; progresso é exibido em tempo real.

Executar o script:

```bash
python3 /tmp/process_batch.py 2>&1
```

Guardar o resultado JSON e repetir os Passos 3 e 4 para a próxima seção.

### Passo 5 — Apresentar resultado consolidado

```
Consumidor · 08/04/2026

📚 Teoria Sistematizada  (4 docs)
  ✓ 2 enviados · ○ 2 já existiam

📚 Caderno de Lei  (3 docs)
  ✓ 3 enviados
```

Legenda:
- ✓ `ok` → enviado com sucesso
- ○ `skipped` → já existia na VERSÃO FINAL, pulado
- ✗ `error` → falhou: [motivo]

Se houver erros, listá-los e oferecer reprocessar apenas os que falharam.

---

## Critérios de conclusão

- [ ] Todas as seções encontradas foram processadas
- [ ] Cada PDF enviado contém a capa como primeira página
- [ ] Nenhum arquivo foi duplicado na VERSÃO FINAL
- [ ] Resumo consolidado apresentado ao usuário
- [ ] Erros (se houver) listados com causa e sugestão de correção

---

## Falhas comuns

Consulte `references/troubleshooting.md` para a lista completa. Resumo:

| Sintoma | Causa provável | Ação |
|---------|---------------|------|
| `gws: command not found` | gws não instalado | `npm install -g @googleworkspace/cli` |
| `token_valid: false` | Token expirado | `gws auth login` |
| `ModuleNotFoundError: pypdf` | pypdf não instalado | `pip3 install pypdf` |
| Capa não encontrada | Nome não começa com `#CAPA` ou não é PDF nativo | Verificar no Drive |
| `insufficientFilePermissions` | Sem acesso de Editor na pasta | Verificar permissões |
| Duplicata gerada | Doc renomeado entre execuções | Limpar manualmente a VERSÃO FINAL |

---

## Custo estimado em chamadas Bash

| Etapa | Calls |
|-------|-------|
| Verificação de pré-requisitos | 1 |
| Listing inicial (subpastas da disciplina) | 1 |
| Listings por seção (×N): subpastas + capa + docs + versão final | 4×N |
| Copiar script + escrever batch_config | 2 |
| Executar script | 1 |
| **Total (2 seções)** | **~13** |
