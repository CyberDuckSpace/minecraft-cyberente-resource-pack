# CyberEnte-Resource-Pack – Hinweise für KI-Agenten

Das Pack ist Submodul von [minecraft-cyberente](https://github.com/CyberDuckSpace/minecraft-cyberente). Es gelten dessen
Regeln: [rules.md](https://github.com/CyberDuckSpace/minecraft-cyberente/blob/master/docs/agents/rules.md) und [conventions.md](https://github.com/CyberDuckSpace/minecraft-cyberente/blob/master/docs/agents/conventions.md). Hier nur, was das
Pack betrifft.

- **Branch:** Arbeit direkt auf `master`. Ein Push mit einer Version ohne Tag erstellt Tag und Release; Bedrock lädt
  das Pack nur bei neuer Version neu.
- **Version gleich** in `package.json`, `bedrock/manifest.json` und `bedrock-forms/manifest.json` (`header` und alle `modules`).
- **Kopplung mit dem Plugin:** Item-Models, Glyphen, Sounds und Geyser-Mappings nutzt das Plugin; Namen nur ändern,
  wenn das Plugin mitzieht. `scripts/car_models.json` ist eine Kopie von `vehicle-models.json` aus Space.
- **Java und Bedrock** immer beide bedenken (`java/`, `bedrock/`, `geysermc/`).
- **Prüfen vor dem Commit:** `pnpm install`, `pnpm run format:check`, `pnpm test`.
