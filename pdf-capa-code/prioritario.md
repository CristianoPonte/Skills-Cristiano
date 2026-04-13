# prioritario.md — Guia Operacional: Pastas Desformatadas VDE Concursos

> Sobrepõe as convenções padrão da skill. Não alterar o skill base.
> Pasta raiz: https://drive.google.com/drive/u/1/folders/1sqv26tH-THzVTe0LsfC_qRw2852KoRIj

---

## 1. Regras Globais (aplicar sempre)

### Capas
- Usar **arquivos locais** em `~/.claude/skills/pdf-capa-code/capas/`
  - TS: `capas/ts/{Disciplina}.pdf` — CL: `capas/cl/{Disciplina}.pdf`
- IDs Drive também disponíveis em `reference_capas_centrais.md` (memória)
- Se a disciplina não tiver capa local, usar `capa_id` do Drive (ver memória)

### Nomes de seção (case-insensitive, busca parcial)
| Seção | Variações encontradas |
|-------|----------------------|
| Caderno de Leis | `"Caderno de Leis"` · `"1. Caderno de Leis"` · `"Cadernos Legislativos"` · `"Caderno Legislativo"` |
| Teoria Sistematizada | `"Teoria Sistematizada"` · `"2. Teoria Sistematizada"` |

### O que IGNORAR sempre
- Pasta `Backup/` (qualquer nível)
- Docs com prefixo `(Fazendo)` — pular silenciosamente (a menos que usuário diga "processar todos")
- Arquivos de controle interno: `"Andamento da legislação"`, `"TESTE DE MARGEM"`, `"Documento sem título"`

### Deduplicação entre subpastas
- Quando o mesmo conteúdo aparece em mais de uma pasta, perguntar ao usuário qual priorizar
- Padrão confirmado: "Finalizados" > raiz; "Subir na plataforma" > subpastas temáticas
- No config, listar primeiro os de maior prioridade (script mantém o primeiro)

### Renomeação obrigatória (pós-execução)
- Após cada ciclo: checar Versão Final por arquivos com `2025.2` no nome
- Renomear para `2026.1` automaticamente, sem perguntar
- Usar: `gws drive files update --file-id ID --params '{"name": "novo nome"}'`

---

## 2. Mecânica do Script

```bash
# Sempre copiar script antes de cada disciplina nova
cp ~/.claude/skills/pdf-capa-code/scripts/process_batch.py /tmp/process_batch.py

# Passar o path do config como argumento (fallback: /tmp/batch_config.json)
python3 /tmp/process_batch.py /tmp/batch_config_SECAO_ID.json
```

### Config mínima
```python
config = {
  'capa_id': 'ID_DRIVE_OU_NULL',          # null → usa capa_fallback_folder_id
  'capa_fallback_folder_id': None,
  'versao_final_id': 'ID_DA_VERSAO_FINAL',
  'existing_files': ['nome.pdf'],           # PDFs já presentes → script pula
  'docs': [
    {'id': 'ID', 'name': 'Nome limpo', 'mimeType': 'application/vnd.google-apps.document'},
    # .docx:
    {'id': 'ID', 'name': 'Nome.docx', 'mimeType': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'},
  ]
}
```

### Erros comuns
| Erro | Causa | Fix |
|------|-------|-----|
| Docs de disciplina errada sendo enviados | `/tmp/batch_config.json` com conteúdo antigo | Sempre sobrescrever antes de rodar |
| `Bad Request` ou `File not found` | ID com typo (letra errada, faltando segmento) | Re-listar a pasta para pegar ID fresco |
| `SyntaxError` f-string emoji | `print(f'{"✓"...}')` | Usar strings ASCII `'OK'`/`'ERRO'` |
| `ModuleNotFoundError: pypdf` | pypdf não instalado | `pip3 install pypdf` |

---

## 3. Status por Disciplina

| Disciplina | TS | CL | Rename | Data |
|------------|----|----|--------|------|
| Administrativo | ✓ 24 docs | ✓ ~38 docs | ✓ 27 renomeados | 12/04/2026 |
| Civil | ✓ | ✓ | ✓ | 12/04/2026 |
| Constitucional | ✓ 30 docs | ✓ 35 docs | ✓ 0 (já 2026.1) | 12/04/2026 |
| Penal | ✓ 29 docs (3 gdoc + 26 docx) | ✓ 25 docs | ✓ 41 renomeados | 12/04/2026 |
| Processo Civil | ✓ 17 docs (docx) | ✓ 18 docs (17 gdoc + 1 docx) | ✓ 0 (já 2026.1) | 12/04/2026 |
| Processo Penal | ✓ 24 docs (10 gdoc + 14 docx) | ✓ 20 docs (gdoc) | ✓ 35 renomeados | 12/04/2026 |
| Tributário | ✓ 18 docs (docx; inclui 2 splits de Impostos Federais) | ✓ 17 docs (15 gdoc "Subir na plataforma" + LEF + Leg. STN) | ✓ 25 renomeados | 13/04/2026 |

---

## 4. Administrativo — IDs de Referência

**Pasta raiz:** `1sqv26tH-THzVTe0LsfC_qRw2852KoRIj`

| Papel | ID |
|-------|----|
| TS seção | `1u3jE-YPRFPlSOSSYar_rjr9wlkYBap35` |
| TS Versão Final | `1y29oJrasWZ7TdVmiSCcF7nEy7nc0nuWo` |
| CL seção | `18ykWrFp-DbnZYqQJ0jrGexC4OwZLry1D` |
| CL "Legislação Completa" | `1u1ztMTYhAYXn1iilRBdjxZ3XyHZwufYy` |
| CL Versão Final | `1fCF80L5DgBhkFWZ434FoEfkZOOLIu2Ai` |

**Particularidades:**
- TS: docs são **.docx** na raiz da seção (não Google Docs, não há "Finalizados")
- CL: docs em 4 origens — raiz de "Legislação Completa" + 3 subpastas temáticas
- Docs `(Fazendo)`: 1 em TS (`1HbYbpPmHU-NV0K4OoQGrW9PtFMFkI3-q`) e 1 em CL (`1GnQUufFFpgn_vBYzN-WR4uNW7Wng_BzNg6G9h1Oa_TA`) — **pulados**

---

## 5. Civil — IDs de Referência

*(Executado — manter para referência em re-runs)*

| Papel | ID |
|-------|----|
| TS Versão Final | *(verificar Drive se necessário re-run)* |
| CL Versão Final | *(verificar Drive se necessário re-run)* |

**Particularidades:**
- TS: Google Docs na pasta "Finalizados" + alguns na raiz — prioridade: "Finalizados"
- CL: Google Docs em seção "Cadernos Legislativos"
- LINDB tinha ID com segmento faltando — re-listar se houver erro

---

## 6. Constitucional — IDs de Referência

**Pasta raiz:** `1G3vQexq2igy8rSOmagmHZxxMJOAIGqeV`

| Papel | ID |
|-------|----|
| TS seção ("Finalizados") | *(dentro da seção TS)* |
| TS Versão Final | `1ytpCOU4Tq9m0j8Em2cnycYcfjJhuCx9i` |
| CL seção | `1FTTqLFiF8PiuM13__WQpWQYyJg559sSQ` |
| CL Versão Final | `1vkYEKEnboAFDPZdxFn7889qDsNoaML5Q` |

**Particularidades:**
- TS: 30 Google Docs em pasta "Finalizados"
- CL: 28 Google Docs na raiz + 6 em subpastas de leis + 1 .docx (CRFB/88)
  - Subpastas: ADPF (`1KeKx-ODK5LTV_cA0h00Hrg-mZREmarTb`), ADI/ADC (`1REdVbF4tgmIH7fFRN3fhZnYaTpBRpFO9`), Ação Popular (`1xuQ0vU1OioGhI8nSaXfdr17KdF0leEPT`), Habeas Data (`1RLxI2jLV2eKckj8qduUbB_lAb5_QE4cl`), Mandado de Injunção (`1wDgk8ZU5QN5mkk2a66XvjYZCUb9Ecut3`), Mandado de Segurança (`1FinRwxbtRHG9WnSXGnH7ABpuyqpUI0sF`)
- Skipped: "TESTE DE MARGEM.docx" e "Documento sem título" (na subpasta CRFB/88)
- Há também pasta "Controle de Constitucionalidade" com mesmo nome de um doc — ambos vazios/ignorados como pasta

---

## 7. Penal — IDs de Referência

**Pasta raiz:** `1kNMVeyOtm_rY4y01DOjSYatkhGDxinbc`

| Papel | ID |
|-------|----|
| TS seção | `1ZD7r05nMc6dw8rLg7wF7rNWmbo4hVLhM` |
| TS Versão Final | `1YzuWAGs9IEcjRZmAXSIPe45dE5qAhr5N` |
| CL seção | `1XKNbwYHi20YL0XgIfqhuCGJMI23aZT8T` |
| CL "Código Penal" (subfolder) | `1bBA6YaAaxQlAXRH74aGMUK9FAgvOFh7x` |
| CL Versão Final | `1z4k6b-edpRz-mV49JNMgrFLddk4t_MIn` |

**Particularidades:**
- TS: 3 Google Docs + 26 .docx na raiz da seção (sem pasta Finalizados)
- CL: todos os 25 docs dentro da subpasta "Código Penal" — "Documento sem título" **pulado**
- Bug fix aplicado: `add_toc_dots()` usa `tobytes()` em vez de `doc.save()` (necessário para .docx-derived PDFs)

---

## 8. Processo Civil — IDs de Referência

**Pasta raiz:** `11ClcHDWVUK5vYXwP_kCcnzm-qT2EiU2F`

| Papel | ID |
|-------|----|
| TS seção ("2. Teoria Sistematizada") | `15b6kGsKoNnNQREdrdidtywPIJFP07QAz` |
| TS Versão Final | `1XJm3llT54ST5hw6aJUXXg8O_Alavldo3` |
| CL seção ("1. Caderno Legislativo") | `1wxZHP7e4cVncJVig1kshbPrV3zlqdQFt` |
| CL "Código de Processo Civil" (subfolder) | `1ZbFA84PskO13D8bvCe-Fi-GJ8rkVBocm` |
| CL Versão Final | `1aMQkK1nEBbWq38B5dhSwgK8E0piW8vew` |

**Particularidades:**
- TS: 17 .docx na raiz (sem extensão no nome) — todos já 2026.1
- CL: 17 gdocs na raiz + 1 .docx (CPC Legislação Comentada) na subpasta — todos já 2026.1
- Sem rename necessário após execução

---

## 9. Processo Penal — IDs de Referência

**Pasta raiz:** `1lQa7BMO0aLXioAgSmxnBwMjLP2VEcsA5`

| Papel | ID |
|-------|----|
| TS seção ("2. Teoria Sistematizada") | `1bPypbb-MIeYD2kzXDt_RoiXzmSSTVlSg` |
| TS Versão Final | `1vSKkXxTzx1acNDcqCChFXd3ArdueTgsL` |
| CL seção ("1. Caderno Legislativo") | `1ZqgdgfJS5WJMDy3UZU6uug7e_DbDrw5D` |
| CL Versão Final | `1M8HuUX9R3fgMLzEQB-AsEzquqijOFDaT` |

**Particularidades:**
- TS: 10 gdocs + 14 docx na raiz; 2 duplicatas resolvidas por data de modificação:
  - "Questões e Processos Incidentes .docx" (06/04/2026) > "...Teoria VDE Concursos (2026.1).docx" (17/02/2026)
  - "Prisões em Espécie e Liberdade Provisória.docx" (08/02/2026) > "11 e 12. Processo Penal - Prisões..." (27/01/2026)
- CL: 20 gdocs na raiz (inclui Código de Processo Penal)
- 20 TS + 15 CL com 2025.2 → renomeados para 2026.1

---

## 10. Dot Leaders no Sumário

Todos os PDFs gerados devem ter pontinhos conectando tópico ↔ número de página no sumário.

**Como funciona:** `process_batch.py` já integra `add_toc_dots()` automaticamente após o merge — nenhuma ação extra necessária nos novos ciclos.

**Para reprocessar PDFs já gerados sem pontinhos:**
```bash
python3 /tmp/add_toc_dots.py input.pdf output.pdf
```

**Dependência:** `pymupdf` — `pip3 install pymupdf`

### Proteções automáticas no process_batch.py (a partir de 13/04/2026)

**Separador N:** Google Docs com múltiplas abas exportam uma página "Separador 1" antes do conteúdo. `remove_separador_pages()` é chamada automaticamente após cada export; detecta com regex `^Separador\s*\d+$` e remove com `doc.delete_pages()`.

**Double-dotting:** `_get_toc_entries()` verifica se já existem spans de pontos entre o tópico e o número de página — se sim, pula a linha (não re-adiciona). Evita pontos duplos em re-runs ou reprocessamentos.

### Retrofix em PDFs já enviados ao Drive

```python
# Estratégia: white rect cobre dots antigos + re-insert uma vez
# Ver: /tmp/fix_double_dots.py (baixa, limpa, reaplica, reenvia)
# Ver: /tmp/fix_separador.py (remove Separador + aplica dots)
```

Para retrofix em lote de uma pasta:
1. Listar PDFs com `gws drive files list`
2. Para cada ID: `gws drive files get --params '{"fileId":"ID","alt":"media","supportsAllDrives":true}'` → salva como `download.pdf` no cwd
3. Processar com fitz (remove Separador + white rect + dots)
4. `gws drive files update --params '{"fileId":"ID","supportsAllDrives":true}' --upload arquivo.pdf --upload-content-type application/pdf`

---

## 10. Tributário — IDs de Referência

**Pasta raiz:** `1kqiceknabpxuz_4rBY0GGyjZfDbp3_gT`

| Papel | ID |
|-------|----|
| TS seção ("2. Teoria Sistematizada") | `1wjE9ctt7fhF1UobAQClurbGBXKuYETOm` |
| TS "Impostos Federais dividido" | `13-Xpg0Xmie3JAsekDApQvaQWPzxHeFRc` |
| TS Versão Final | `1OANHxw_7nLnvaf7FuKo7LRgV8wQVPTJa` |
| CL seção ("1. Caderno Legislativo") | `1PbjO3kphIfvpt6ggVxaRkdqBSXLo00TK` |
| CL "Subir na plataforma" | `1je8rZ5XY6wkRhzBxcHp5uSiWR5RpRsfA` |
| CL Versão Final | `10uiHnsZ1y8i0hVpaPV9Qybrb6T9zGuwC` |

**Particularidades:**
- TS: 16 docx raiz + 2 docx de "Impostos Federais dividido" (Parte 1 e 2) → todos enviados (versão unificada + dividida coexistem para o usuário decidir)
- TS: Backup ignorado
- CL: docs de "Subir na plataforma" (15 válidos; "(em construção) CF/88..." pulado) + "Legislação VDE - Constituição STN" e "LEF" da raiz
- CL raiz: "Andamento da legislação" e "(CONSTRUÇÃO) Código Tributário Nacional" pulados

---

## 11. Checklist para nova disciplina

```
[ ] 1. Extrair ID da URL da pasta raiz
[ ] 2. Listar subpastas → identificar seção TS e seção CL (busca parcial por nome)
[ ] 3. Para cada seção:
       a. Listar subpastas internas → identificar "Finalizados/FINALIZADO" e "Versão Final"
       b. Listar docs (em todas as subpastas relevantes, excluindo Backup)
       c. Identificar se são Google Docs, .docx ou mistos
       d. Verificar duplicatas entre pastas → decidir prioridade (perguntar se necessário)
       e. Verificar capa local em capas/ts/ ou capas/cl/
[ ] 4. Escrever /tmp/batch_config.json e rodar python3 /tmp/process_batch.py
[ ] 5. Checar erros → re-listar IDs se houver "Bad Request" ou "File not found"
[ ] 6. Checar 2025.2 no Versão Final → renomear para 2026.1
```
