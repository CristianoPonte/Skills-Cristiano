# Skills-Cristiano

Skills personalizadas para [Claude Code](https://claude.ai/code), seguindo o padrão de skills da Vercel.

## Instalação

### Via npx (recomendado)

```bash
# Instalar uma skill específica
npx skills add CristianoPonte/Skills-Cristiano/pdf-capa-code

# Instalar todas as skills do repositório
npx skills add CristianoPonte/Skills-Cristiano
```

### Manual

```bash
# Clonar e copiar para o diretório de skills global
git clone git@github.com:CristianoPonte/Skills-Cristiano.git
cp -r Skills-Cristiano/pdf-capa-code ~/.claude/skills/pdf-capa-code

# Ou instalar por projeto (só no projeto atual)
cp -r Skills-Cristiano/pdf-capa-code .claude/skills/pdf-capa-code
```

Depois invoque com `/pdf-capa-code` no Claude Code.

### Atualizar

```bash
npx skills add CristianoPonte/Skills-Cristiano/pdf-capa-code
# ou manualmente:
cd ~/.claude/skills/pdf-capa-code && git pull
```

---

## Skills disponíveis

| Skill | Descrição | Requer |
|-------|-----------|--------|
| [pdf-capa-code](./pdf-capa-code/) | Monta PDFs finalizados com capa para o VDE Concursos via Claude Code | `gws` CLI, `pypdf`, Python 3 |

---

## Estrutura de uma skill

```
minha-skill/
├── SKILL.md          # Instruções para o agente (obrigatório)
├── scripts/          # Scripts auxiliares executáveis (opcional)
├── references/       # Documentação estendida, checklists (opcional)
└── assets/           # Templates, configs de exemplo (opcional)
```

Padrão baseado em [Vercel Agent Skills](https://vercel.com/kb/guide/agent-skills-creating-installing-and-sharing-reusable-agent-context).
