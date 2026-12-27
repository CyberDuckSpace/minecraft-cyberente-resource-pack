# 🦆 CyberEnte-Resource-Pack - Server-Resource-Pack

[![Release](https://img.shields.io/github/v/release/keksgauner/minecraft-cyberente-resource-pack?label=Release&style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases)
[![License](https://img.shields.io/github/license/keksgauner/minecraft-cyberente-resource-pack?style=for-the-badge)](https://github.com/keksgauner/minecraft-cyberente-resource-pack/blob/master/LICENSE)

> 🛠️ Das **CyberEnte-Resource-Pack**!
> 🍞 Dieses Pack wurde für den privaten CyberEnte-Server entwickelt. Dieses Pack wurde exklusiv für den CyberEnte-Server entwickelt, um euer Spielerlebnis auf ein völlig neues Level zu heben.

---

## 📂 Ordnerstruktur

- 📁 **`bedrock/`** – Texturenpack für **Minecraft Bedrock Edition**
- 📁 **`geysermc/`** – Mappings und Anpassungen für **GeyserMC**
- 📁 **`images/`** – Sonstige Bilder und Vorschau-Screenshots
- 📁 **`java/`** – Texturenpack für **Minecraft Java Edition**
- 📁 **`scripts/`** – Generatoren (Auto, Cola, Kuhhelm, Laserkopf, UFO, Mondkristall, Flaggen, Glyphen, Hupen-Sounds) und Prüfungen

### 🚗 Automodelle

![Die sieben Automodelle](images/cars.png)

Sieben Modelle in je 12 Farben: klassisch, Sportwagen, Limousine, Kleinwagen, Bus, Raumauto und Kampfauto. Grundform und Sitze
stehen in `scripts/car_models.json`, einer Kopie von `src/main/resources/storage/car-models.json` aus CyberEnte-Space.
`pnpm run generate:car` macht daraus die Modelle für Java und Bedrock, Texturen, Icons und Geyser-Mappings:

- `scripts/car_design.py`: Bauteile pro Modell (Räder, Scheiben, Sitze, Spiegel …)
- `scripts/car_textures.py`: Texturen, eine pro Material
- `scripts/car_render.py`: Icons und Vorschau ohne Minecraft; `pnpm run preview:cars` malt `images/cars.png` neu,
  `python3 scripts/car_render.py bedrock <Datei>` zeichnet die Bedrock-Modelle

In der Welt heißen sie `cyberente:car_<farbe>` (klassisch) und `cyberente:car_<modell>_<farbe>`. Das Auto im Inventar ist
eine Lore (`minecraft:minecart`) mit diesem Namen in `custom_model_data`; ohne Pack sieht man die Lore. Beim Kampfauto
fährt auf Java die Ramme mit der Zahl in `custom_model_data` (0 bis 1) aus, auf Bedrock steht sie still.

### 🐄 Mondkuh-Helm

`pnpm run generate:cow-helmet` (`scripts/generate_cow_helmet.py`) erzeugt den Glashelm `cyberente:cow_helmet`. Ihn trägt
für Bedrock-Spieler ein unsichtbarer Rüstungsständer auf der Kuh; Java-Spieler sehen im Plugin einen Glasblock.

### 🔫 Laserkopf

`pnpm run generate:laser-head` (`scripts/generate_laser_head.py`) erzeugt den Kopf des Abwehr-Lasers gegen Meteoroiden,
`cyberente:laser_head`. Er schwebt und dreht sich über der Laserstation: für Java-Spieler als Item-Display, für
Bedrock-Spieler auf dem Kopf eines unsichtbaren Rüstungsständers.

### 🛸 UFO

`pnpm run generate:ufo` (`scripts/generate_ufo.py`) erzeugt die fliegende Untertasse mit Glaskuppel. Java-Spieler sehen
zwei Item-Displays im Maßstab der Autos: `cyberente:ufo` (Rumpf) und `cyberente:ufo_ring` (Ring an der Unterseite, den
das Plugin dreht). Für Bedrock-Spieler trägt ein unsichtbarer Rüstungsständer `cyberente:ufo`; darin sind Rumpf und Ring,
und der Ring dreht sich durch eine Animation.

### 💎 Mondkristall

`pnpm run generate:moon-crystal` (`scripts/generate_moon_crystal.py`) erzeugt das Item `cyberente:moon_crystal` und den
Erzblock. Der Erzblock ist ein Pilzstiel, der auf keiner Seite Rinde hat; alle anderen Pilzstiele sehen aus wie sonst. Für
Bedrock steht er in `geysermc/geyser_block_mappings.json`, weil Geyser Blöcke nur im Format 1 liest und Items im Format 2.

### 🔊 Hupen-Sounds

Die sechs Autohupen des Plugins (`cyberente:vehicle/horn.classic`, `.melody`, `.siren`, `.truck`, `.bell`, `.boat`) sind
synthetisch erzeugt, ohne Aufnahmen: `pnpm run generate:sounds` (`scripts/generate_sounds.py`, braucht `ffmpeg` mit
libvorbis) schreibt die Mono-Ogg-Dateien für Java (`java/assets/cyberente/sounds.json`) und Bedrock
(`bedrock/sounds/sound_definitions.json`, gleiche Namen, Geyser reicht sie durch).

---

### 📥 Download (Java Edition)

[CyberEnte-ResourcePack.zip herunterladen](https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip) \
`https://github.com/keksgauner/minecraft-cyberente-resource-pack/releases/latest/download/CyberEnte-ResourcePack-Java.zip`

### 📂 Installation (Java Edition)

1. Datei **nicht entpacken**
2. In den Resourcenpack-Ordner im Minecraft-Verzeichnis verschieben \
   Der Standardpfad ist `%appdata%\.minecraft\resourcepacks`
3. In Minecraft unter **Optionen → Ressourcenpakete** aktivieren ✅

---

## 🧹 Formatieren & Prüfen

Voraussetzung: Node >= 22.11 und pnpm (`pnpm install`).

- `pnpm run format` formatiert mit Prettier (4 Leerzeichen, LF), `pnpm run format:check` prüft nur.
- `pnpm test` führt alle Prüfungen aus:
    - `validate:json` – Items, Modelle und Geyser-Mappings gegen die Schemas in `schemas/` (`scripts/validate-json.mjs`)
    - `check:pack` – Version in `package.json` = `bedrock/manifest.json`, Texturen, Eltern-Modelle und Item-Modelle
      existieren (`scripts/check-pack.mjs`; Flaggen-Modelle erzeugt das Plugin zur Laufzeit)
    - `test:glyphs` – Glyphen Java/Bedrock (`scripts/test_glyphs.py`)

---

## 👥 Autoren

- 🐤 [@CyberEnte](https://www.github.com/cyberente)
- 🍪 [@KeksGauner](https://www.github.com/keksgauner)

---

### ⚠️ Hinweis

Dieses Resource-Pack wurde speziell für die Nutzung auf dem CyberEnte-Server entwickelt. Es könnte auf anderen Servern nicht ordnungsgemäß funktionieren. Bedrock-Spieler bekommen das Pack automatisch beim Betreten des Servers.
