# Troubleshooting — pdf-assembly-vde

## Erros comuns do `gws` e como resolver

### `gws: command not found`
**Causa:** gws CLI não está instalado.  
**Solução:**
```bash
npm install -g @googleworkspace/cli
```

---

### `"token_valid": false` no `gws auth status`
**Causa:** Token expirado ou autenticação não realizada.  
**Solução:**
```bash
gws auth login   # abre o navegador uma vez
```
Após o login, o refresh token é salvo em `~/.config/gws/credentials.enc` e não precisa repetir.

---

### `client_secret.json: file not found` ou `invalid_client`
**Causa:** O `client_secret.json` não está no local correto, ou foi gerado para o projeto errado.  
**Solução:** Pedir o arquivo ao administrador e copiá-lo:
```bash
cp ~/Downloads/client_secret.json ~/.config/gws/client_secret.json
```

---

### `ModuleNotFoundError: No module named 'pypdf'`
**Causa:** pypdf não instalado.  
**Solução:**
```bash
pip3 install pypdf
```

---

### Arquivo `gws` não retorna JSON / `ValueError: gws não retornou JSON`
**Causa:** gws imprime linhas de log antes do JSON (comportamento normal em algumas versões).  
**Solução:** O script `process_batch.py` já ignora essas linhas automaticamente. Se persistir,
verificar a versão do gws: `gws --version`. Versões muito antigas podem ter formato diferente.

---

### Upload falha com `insufficientFilePermissions`
**Causa:** A conta autenticada não tem permissão de escrita na pasta VERSÃO FINAL.  
**Solução:** Verificar no Google Drive se a conta tem acesso de Editor na pasta da disciplina.

---

### `supportsAllDrives: true` necessário
Todas as queries incluem `supportsAllDrives: true` e `includeItemsFromAllDrives: true` porque
os arquivos estão em Shared Drives (Google Drive corporativo), não em "My Drive".
Se a organização usar "My Drive" convencional, esses parâmetros podem ser removidos, mas não causam problemas se mantidos.

---

### Capa não encontrada (`#CAPA`)
**Causa:** O arquivo de capa não começa exatamente com `#CAPA` (case-sensitive), não é um PDF nativo
do Drive (é um Google Doc ou outro tipo), ou está numa subpasta em vez de na raiz da seção.  
**Solução:** Verificar no Drive:
- Nome começa com `#CAPA`?
- É um arquivo PDF? (ícone vermelho do Drive)
- Está na raiz de "Teoria Sistematizada" ou "Caderno de Lei", **não** dentro de FINALIZADOS?

---

### Documentos na pasta errada
**Causa:** Google Docs colocados em FINALIZADOS mas não são do tipo `application/vnd.google-apps.document`
(ex.: são PDFs carregados manualmente ou arquivos de outro tipo).  
**Solução:** A skill só processa Google Docs nativos. Arquivos PDF carregados não são processados
(nem deveriam ser, pois já são PDFs).

---

### Formatação quebrada ao exportar DOCX para PDF

**Sintomas:** texto de heading com cor errada (preto em vez de branco), fonte errada (Arial 20pt em vez de Poppins 11pt), caixa de heading muito alta, texto não centralizado — mesmo que o DOCX pareça correto no Word.

**Causa raiz:** o Google Docs reimplementa a spec OOXML parcialmente. Ao converter DOCX → GDoc, ele **não propaga atributos herdados do estilo** para runs dentro de estruturas aninhadas (`w:sdt → w:tbl → w:tc → w:p`). Apenas atributos **explícitos** nos runs e parágrafos são honrados.

Causas específicas encontradas:
| Sintoma | Causa técnica |
|---------|--------------|
| Texto preto em fundo colorido | `color=ffffff` estava só no estilo — GDocs não propagou para runs na célula |
| Fonte errada (Arial 20pt) | Duas definições de `Heading1` em `styles.xml`; GDocs usa a segunda (`sz=40`) em vez da correta |
| Caixa muito alta | Segunda definição tinha `spacing before=400 after=120`; GDocs somava o espaçamento |
| Texto no topo da caixa | `vAlign=top` na célula da tabela + margens de célula excessivas |

**Solução:** injetar atributos explícitos no DOCX com `python-docx` antes do upload:
```python
# Em cada run de heading:
# color, sz, szCs, rFonts, b, bCs

# Em cada parágrafo pPr:
# spacing before=0 after=0 line=240, jc=center

# Em cada célula tcPr:
# vAlign=center, tcMar top/bottom=40 twips

# Em styles.xml:
# Remover definições duplicadas de Heading1 com sz=40 e spacing excessivo
```

**Alternativa:** converter o documento-fonte para Google Docs nativo. Um GDoc exportado diretamente para PDF não passa pela camada de tradução OOXML — o que se vê no GDocs é exatamente o que vai para o PDF.

---

### Documento processado aparece duplicado na VERSÃO FINAL
**Causa:** O arquivo foi renomeado entre execuções, fazendo a verificação de duplicatas falhar.  
**Solução:** A verificação compara por nome (`nome_do_doc.pdf`). Se o Google Doc foi renomeado,
o arquivo antigo fica na VERSÃO FINAL com o nome antigo e um novo é gerado. Limpar manualmente
se necessário.

---

### Pasta FINALIZADO ou VERSÃO FINAL não encontrada (case-insensitive)
**Causa:** O código faz matching case-insensitive usando `name.lower()`. Variações como
`finalizado`, `Finalizado`, `FINALIZADO` são todas reconhecidas (radical sem 's'). O mesmo vale para
`versão final`, `VERSÃO FINAL`, `Versao Final` (com ou sem acento).  
**Observação:** Se nenhuma pasta for encontrada mesmo assim, verificar se o nome da pasta
contém exatamente os radicais configurados (`FINALIZADO` / `VERSÃO FINAL`).
