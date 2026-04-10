# Skills-Cristiano

Skills personalizadas para [Claude Code](https://claude.ai/code).

## Como usar

### Instalar uma skill

```bash
# Skill global (disponível em todos os projetos)
cp -r <nome-da-skill> ~/.claude/skills/<nome-da-skill>

# Skill por projeto (só no projeto atual)
cp -r <nome-da-skill> .claude/skills/<nome-da-skill>
```

Depois basta invocar com `/<nome-da-skill>` no Claude Code.

### Atualizar uma skill

```bash
cd ~/.claude/skills/<nome-da-skill>
git pull
```

---

## Skills disponíveis

| Skill | Descrição |
|-------|-----------|
| [pdf-capa-code](./pdf-capa-code/) | Monta PDFs finalizados com capa para o VDE Concursos via Claude Code (terminal) |
