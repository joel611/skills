## Joel Skills

Heavy inspire by [Matt Pocock skills](https://github.com/mattpocock/skills), fill gap for my preference.

## Install

### Skills

Via [skills.sh](https://skills.sh):

```bash
npx skills add joel611/skills

npx skills add https://github.com/joel611/skills

## Local install
git clone joel611/skills
npm run add-skills
```

### Claude Code plugins

The [`claude-code/`](/claude-code) folder is a Claude Code plugin marketplace (`joel-plugins`). Only plugins in that folder are installed this way; skills still use skills.sh above.

```
/plugin marketplace add joel611/skills
/plugin install env-redact@joel-plugins
```

## Plugin list

- [env-redact](/claude-code/env-redact/README.md) - redact `.env` secret values from every tool result the model reads

## Skill list

- [diagram-d2-style](/skills/diagram-d2-style/SKILL.md) - house style for D2 diagrams: straight, balanced and tight layouts
- [gh-accounts](/skills/gh-accounts/SKILL.md) - pick the right GitHub account (personal vs work) from the repo's SSH remote alias before using `gh`
- [sync-main](/skills/sync-main/SKILL.md) - rebase current changes onto the latest upstream and resolve conflicts, keeping both sides' intent
- [visual-evidence](/skills/visual-evidence/SKILL.md) - capture screenshots or video of UI changes and share as PR/issue evidence
