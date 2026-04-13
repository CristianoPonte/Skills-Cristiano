# pdf-capa-code — Referência Completa

Versão detalhada da skill. Consulte este arquivo quando precisar de contexto completo,
decisões de design, casos extremos ou troubleshooting avançado.

---

## O que a skill faz

Recebe o link de uma pasta de disciplina no Google Drive, percorre as subpastas
configuradas, exporta os Google Docs finalizados como PDF, aplica a capa como
primeira página e faz upload do resultado na pasta de destino. Tudo via `gws` CLI
rodando diretamente via Bash — sem osascript, sem abrir navegador.

> **Diferença em relação à versão Cowork:** esta skill usa a ferramenta `Bash` do
> Claude Code diretamente. Não há `mcp__Control_your_Mac__osascript`.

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

O usuário também pode informar onde está a capa (ex.: "as capas estão no finalizado").
Se não informar, buscar primeiro na raiz da seção; se não encontrar, tentar em FINALIZADO.

---

## Configuração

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

- Todas as buscas usam `contains` (não nome exato). Prefixos/sufixos nos nomes das pastas não afetam.
- O matching de pastas é case-insensitive via `name.lower()`.
- `RADICAL_FINALIZADOS` deve ser singular ("finalizado", sem 's') para evitar falsos negativos.

---

## Pré-requisitos

```bash
gws --version && gws auth status 2>&1
```

Checar `token_valid: true`. Se não estiver:

```bash
npm install -g @googleworkspace/cli
pip3 install pypdf
cp client_secret.json ~/.config/gws/client_secret.json
gws auth login   # abre o navegador uma única vez
```

> **Sempre incluir** nos params do gws:
> `"supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives"`
> Os arquivos ficam em Shared Drives (Drive corporativo), não em "My Drive".

---

## Passo a passo detalhado

### Passo 1 — Extrair o folder ID da URL

```
https://drive.google.com/drive/u/1/folders/ABC123 → ID = ABC123
```

### Passo 2 — Listar subpastas da disciplina

```bash
gws drive files list --params '{"q": "\"FOLDER_ID\" in parents and mimeType=\"application/vnd.google-apps.folder\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Filtrar pelo nome usando contains nos radicais configurados (`"teoria sistematizada"`, `"caderno de lei"`).
Se nenhuma seção for encontrada, informar o usuário e parar.

### Passos 3 e 4 — Loop por seção

> ⚠️ Cada seção tem sua própria capa. Execute os passos 3 e 4 uma vez por seção.
> Nunca misture docs de seções diferentes num mesmo `batch_config.json`.

#### Passo 3a — Subpastas internas da seção

```bash
gws drive files list --params '{"q": "\"SECAO_ID\" in parents and mimeType=\"application/vnd.google-apps.folder\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Filtrar no código (não na query) com comparação case-insensitive:
- `FINALIZADO_ID` → `name.lower()` contém `"finalizado"` (sem 's')
- `VERSAO_FINAL_ID` → `name.lower()` contém `"versão final"` ou `"versao final"`

#### Passo 3b — Capa

Se o usuário indicou que a capa está no FINALIZADO, usar `capa_id: null` + `capa_fallback_folder_id: FINALIZADO_ID`
e o script buscará automaticamente. Caso contrário, buscar na raiz da seção:

```bash
gws drive files list --params '{"q": "\"SECAO_ID\" in parents and name contains \"#CAPA\" and mimeType=\"application/pdf\"", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

Se não encontrar na raiz, tentar em FINALIZADO antes de reportar erro.

#### Passo 3c — Documentos dentro de FINALIZADO

```bash
gws drive files list --params '{"q": "\"FINALIZADO_ID\" in parents and (mimeType=\"application/vnd.google-apps.document\" or mimeType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document\")", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name,mimeType)"}' 2>&1
```

> `mimeType` nos fields é obrigatório — o script usa para decidir o método de exportação.

#### Passo 3d — Arquivos já na VERSÃO FINAL (verificação de duplicatas)

```bash
gws drive files list --params '{"q": "\"VERSAO_FINAL_ID\" in parents", "supportsAllDrives": true, "includeItemsFromAllDrives": true, "corpora": "allDrives", "fields": "files(id,name)"}' 2>&1
```

#### Passo 4 — Executar o script para esta seção

Copiar o script para `/tmp` (só na primeira seção; reutilizar nas demais):

```bash
cp '<SKILL_DIR>/scripts/process_batch.py' /tmp/process_batch.py
```

Escrever o config (use o ID real da seção como sufixo no nome do arquivo):

```bash
python3 -c "
import json
config = {
  'capa_id': 'ID_DA_CAPA',                   # null para busca automática em FINALIZADO
  'capa_fallback_folder_id': 'FINALIZADO_ID', # usado somente se capa_id for null
  'versao_final_id': 'ID_DA_VERSAO_FINAL',
  'existing_files': ['arquivo1.pdf', 'arquivo2.pdf'],
  'docs': [
    {'id': 'DOC_ID_1', 'name': '1. Nome do documento', 'mimeType': 'application/vnd.google-apps.document'},
    {'id': 'DOC_ID_2', 'name': '2. Nome do documento', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
  ]
}
open('/tmp/batch_config_SECAO_ID.json', 'w').write(json.dumps(config, ensure_ascii=False, indent=2))
print('batch_config_SECAO_ID.json escrito com sucesso')
"
```

Executar:

```bash
python3 /tmp/process_batch.py /tmp/batch_config_SECAO_ID.json 2>&1
```

Guardar o resultado JSON e repetir os Passos 3 e 4 para a próxima seção.

**Comportamentos automáticos do script:**
- Se `capa_id` for `null`, busca `#CAPA` dentro de `capa_fallback_folder_id`.
- Nomes de arquivo com `.docx` no meio são limpos automaticamente.
- Duplicatas na lista `docs` (mesmo nome resultante) geram aviso e são ignoradas.
- Docs temporários `_vde_temp_*` criados no Drive são apagados mesmo em caso de crash (Ctrl+C).
- Até 3 documentos são processados em paralelo; progresso é exibido em tempo real.

**Isolamento entre sessões paralelas:** o config usa `SECAO_ID` como sufixo
(`/tmp/batch_config_SECAO_ID.json`). IDs de seção do Drive são únicos — sem conflito.

### Passo 5 — Resultado consolidado

```
Disciplina · DD/MM/AAAA

📚 Teoria Sistematizada  (4 docs)
  ✓ 2 enviados · ○ 2 já existiam

📚 Caderno de Lei  (3 docs)
  ✓ 3 enviados
```

Legenda: `✓ ok` · `○ skipped` (já existia) · `✗ error` (falhou: motivo)

Se houver erros, listá-los e oferecer reprocessar apenas os que falharam.

---

## Critérios de conclusão

- [ ] Todas as seções encontradas foram processadas
- [ ] Cada PDF enviado contém a capa como primeira página
- [ ] Nenhum arquivo foi duplicado na VERSÃO FINAL
- [ ] Resumo consolidado apresentado ao usuário
- [ ] Erros (se houver) listados com causa e sugestão de correção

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

---

## DOCX vs Google Docs nativo — limitações de formatação

Quando o documento-fonte é um `.docx`, o pipeline passa por duas traduções:
```
DOCX (Word) → GDoc (conversão) → PDF (export)
```
O Google Docs **reimplementa a spec OOXML parcialmente**. Atributos de estilo são ignorados quando não estão explícitos nos runs e parágrafos — apenas a herança implícita é perdida.

**Estruturas afetadas:** headings dentro de tabelas (`w:sdt → w:tbl → w:tc → w:p`), típicas de documentos com headings em células coloridas.

**Sintomas típicos:**
- Texto preto em fundo colorido (ex.: `color=ffffff` só no estilo, não no run)
- Fonte substituída (ex.: Poppins 11pt vira Arial 20pt por definição duplicada em `styles.xml`)
- Caixa de heading com altura excessiva (espaçamento `before/after` da definição errada)
- Texto alinhado ao topo em vez de centralizado (`vAlign=top` na célula)

**Solução sem alterar o arquivo-fonte:** usar `python-docx` para injetar atributos explícitos antes do upload:
- Cada `w:run`: `color`, `sz`, `szCs`, `rFonts`, `b`, `bCs` direto no `rPr`
- Cada `w:p` pPr: `spacing before=0 after=0`, `jc=center`
- Cada `w:tc` tcPr: `vAlign=center`, `tcMar top/bottom=40 twips`
- Remover definições duplicadas de `Heading1` em `styles.xml`

**Alternativa definitiva:** converter o documento-fonte para Google Docs nativo. O export de um GDoc nativo para PDF não tem essa limitação — o que se vê no GDocs é exatamente o que vai para o PDF.

---

## Troubleshooting

Ver `troubleshooting.md` para a lista completa. Resumo dos casos mais frequentes:

| Sintoma | Causa provável | Ação |
|---------|---------------|------|
| `gws: command not found` | gws não instalado | `npm install -g @googleworkspace/cli` |
| `token_valid: false` | Token expirado | `gws auth login` |
| `ModuleNotFoundError: pypdf` | pypdf não instalado | `pip3 install pypdf` |
| Capa não encontrada | Nome não começa com `#CAPA` ou não é PDF nativo | Verificar no Drive |
| `insufficientFilePermissions` | Sem acesso de Editor na pasta | Verificar permissões |
| Duplicata gerada | Doc renomeado entre execuções | Limpar manualmente a VERSÃO FINAL |
| Pasta não encontrada mesmo existindo | Radical errado ou acento faltando | Checar `name.lower()` vs radical configurado |
| Heading com cor errada / fonte errada / caixa muito alta | DOCX com formatação implícita no estilo — GDocs não propaga herança para runs em tabelas | Ver seção "DOCX vs Google Docs nativo" acima; injetar atributos explícitos com python-docx |
