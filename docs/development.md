# Entwickeln

## Ordner

- 📁 **`bedrock/`** – Texturenpack für **Minecraft Bedrock Edition**
- 📁 **`bedrock-forms/`** – eigenes kleines Bedrock-Pack für das Aussehen der Formulare ([aus, bis man es einschaltet](#-formulare-auf-bedrock-versuch))
- 📁 **`geysermc/`** – Mappings und Anpassungen für **GeyserMC**
- 📁 **`images/`** – Sonstige Bilder und Vorschau-Screenshots
- 📁 **`java/`** – Texturenpack für **Minecraft Java Edition**
- 📁 **`scripts/`** – Generatoren (Auto, Cola, Kuhhelm, Anzug und Helme der Mond- und Marsbewohner, Tiere von Verdania, Enten, Sachen und Erfindungen von Quakenburg, Laserkopf, UFO, Raumschiffe, schwere Objekte, Rakete, Raumanzug mit Modulen, NPCs, Mondkristall, Flaggen, Glyphen, Logo, Hupen und Motoren) und Prüfungen

## Prüfen

Voraussetzung: Node >= 22.11 und pnpm (`pnpm install`).

- `pnpm run format` formatiert mit Prettier (4 Leerzeichen, LF), `pnpm run format:check` prüft nur.
- `pnpm test` führt alle Prüfungen aus:
    - `validate:json` – Items, Modelle und Geyser-Mappings gegen die Schemas in `schemas/` (`scripts/validate-json.mjs`)
    - `check:pack` – Version in `package.json` = Manifeste der beiden Bedrock-Packs, Texturen, Eltern-Modelle, Item-Modelle und Rüstung
      existieren, ebenso alles, was Bedrock-Attachables und eigene Bedrock-Entities nennen (`scripts/check-pack.mjs`; Flaggen-Modelle erzeugt das Plugin zur Laufzeit)
    - `test:glyphs` – Glyphen Java/Bedrock (`scripts/test_glyphs.py`)
    - `test:logo` – die Dateien des Logos passen zu `images/cyberente.png`
    - `test:space-coin` – das Zeichen der Münze passt zum Item
    - `test:lights` – welche Lichter Bedrock-Spieler in welchem Zustand sehen (`scripts/test_lights.py`)
    - `test:ducks` – Namen und Frames der Enten von Quakenburg, kein Modell flackert (`scripts/test_ducks.py`)
    - `test:devices` – die Bewegungen der Geräte in der Hand, freie Sicht aufs Ziel und nichts flackert (`scripts/test_devices.py`)
    - `test:bedrock-devices` – die Geräte liegen und bewegen sich auf Bedrock wie auf Java, und Geschosse fliegen ihren ganzen Weg
      (`scripts/test_bedrock_devices.py`)
    - `test:bedrock-turret` – der Turm des Panzerwagens steht auf Bedrock wie auf Java und dreht sich gleichmäßig (`scripts/test_bedrock_turret.py`)
    - `test:bedrock-ducks` – jede Ente von Quakenburg sieht auf Bedrock in jedem Frame aus wie auf Java (`scripts/test_bedrock_ducks.py`)
    - `test:guards` – Teile, Gelenke und Bedrock-Knochen der Wächter (`scripts/test_guards.py`)
    - `test:inventions` – Namen und Frames der Erfindungen, jede Bank ist ein eigener Zustand des Pilzblocks (`scripts/test_inventions.py`)
    - `test:lucky` – Zustand und Namen des Lucky Blocks auf Java und Bedrock, alle anderen roten Pilzblöcke bleiben, wie sie sind, und die Skins von Felix, Tilda und Turbo (`scripts/test_lucky.py`)
    - `test:forms` – `bedrock-forms/` passt zu `scripts/generate_bedrock_forms.py`

## Generatoren

### 🦆 Logo

Das Logo im Pack kommt aus einem einzigen Bild, `images/cyberente.png` (gezeichnet in `images/cyberente.svg`). Für ein neues Logo das Bild ersetzen und
`pnpm run generate:logo` (`scripts/generate_logo.py`) ausführen. Am besten ein PNG mit durchsichtigem Hintergrund; ein
einfarbiger Hintergrund wird vom Rand aus entfernt. Daraus entstehen:

- die Schriftart `cyberente:logo` für die Tabliste (`\uE000`, hängt unter der Zeile) und die Seitenleiste (`\uE001`,
  wächst nach oben). Nur Java, Bedrock-Spieler sehen Text.
- der Text `cyberente.logo` in `lang/en_us.json`. Das Plugin schickt Logo und Ersatztext zusammen, der Client zeigt das
  Logo nur, wenn er diesen Text kennt. Mit altem oder ohne Pack erscheint der Ersatztext statt eines leeren Kästchens.
- die Bilder des Packs, `java/pack.png` und `bedrock/pack_icon.png`

`images/banner.png` ist von Hand gemacht und ändert sich nicht mit.

### 🚗 Autos und Boote

Zwölf Modelle in je 16 Farben, eine je Farbstoff: klassisch, Sportwagen, Limousine, Kleinwagen, Bus, Raumauto, Kampfauto, Panzerwagen, Rennboot, Motorboot,
Fischerboot und Entenboot. Grundform und Sitze stehen in `scripts/car_models.json`, einer Kopie von `src/main/resources/storage/vehicle-models.json` aus CyberEnte-Space.
`pnpm run generate:car` macht daraus die Modelle für Java und Bedrock, Texturen, Icons und Geyser-Mappings:

- `scripts/car_design.py`: Bauteile pro Modell (Räder, Scheiben, Sitze, Spiegel …)
- `scripts/car_textures.py`: Texturen, eine pro Material
- `scripts/car_render.py`: Icons und Vorschau ohne Minecraft; `pnpm run preview:cars` malt `images/cars.png` neu,
  `python3 scripts/car_render.py bedrock <Datei>` zeichnet die Bedrock-Modelle

In der Welt heißen alle, auch die Boote, `cyberente:car_<farbe>` (klassisch) und `cyberente:car_<modell>_<farbe>`. Das Auto im Inventar ist
eine Lore (`minecraft:minecart`) mit diesem Namen in `custom_model_data`; ohne Pack sieht man die Lore.

Das Kampfauto hat vorne ein Maul. Auf Java beißt es mit der Zahl in `custom_model_data` (`MOUTH_STAGES` in
`scripts/generate_car.py`):

| Zahl           | Maul                                                       |
| -------------- | ---------------------------------------------------------- |
| 0              | zu, am Auto                                                |
| über 0 bis 0,2 | reißt auf und schießt vor                                  |
| über 0,2 bis 1 | zu; die Zahl ist, wie weit es draußen ist (1 = 0,7 Blöcke) |
| 0,95           | draußen und halb offen (kaut)                              |

Auf Bedrock bleibt es zu: Das Modell erfährt nicht, wann der Server zubeißt.

Der Panzerwagen hat einen Turm, der sich auf Java dreht. Er liegt in eigenen Modellen (`car_armored_turret_<farbe>` und die Kanone `car_armored_gun`), an derselben Stelle
wie am Auto. Das Plugin zeichnet sie als eigene Item-Displays: `minecraft:air` mit diesem Namen in `custom_model_data` (`items/air.json`). Dazu schickt es am Auto die
Zahl 1, dann lässt das Auto seinen festen Turm weg. So passt jede Mischung:

| Pack | Plugin | Turm                                             |
| ---- | ------ | ------------------------------------------------ |
| neu  | neu    | dreht sich                                       |
| alt  | neu    | fest am Auto; die eigenen Displays zeigen nichts |
| neu  | alt    | fest am Auto, wie im Inventar                    |

`python3 scripts/car_render.py turret <Datei> [Farbe]` zeichnet ihn in mehreren Winkeln.

#### Turm auf Bedrock

![Der Turm auf Bedrock und Java, beim Drehen, mit drehendem Auto und aus der Sicht des Fahrers](../images/turret-bedrock.png)

Dort sind Turm und Kanone eigene Bones im Modell des Autos, `car_turret` und daran `car_gun` (`scripts/bedrock_turret.py`). Die Richtung sagt CyberEnte-Space mit dem
linken Bein des Rüstungsständers, wie bei den [Lichtern](#-lichter-für-bedrock), deren Zustand um Z bleibt:

| Winkel um | Inhalt                                                                                   |
| --------- | ---------------------------------------------------------------------------------------- |
| X         | Drehung nach rechts ÷ 2, 0 bis 179. Ab 100 zählt Geyser 4 000 000 zur `q.skin_id` dazu   |
| Y         | Neigung nach unten + 46, also 1 bis 66. 0 heißt: keine Angabe, der Turm zeigt nach vorne |

- Das Plugin sagt höchstens alle zwei Ticks eine neue Richtung. Dazwischen dreht der Client den Turm weiter, in 0,12 s und auf dem kürzeren Weg. Wer das Auto neu
  sieht, sieht ihn sofort richtig.
- Mit einem alten Plugin oder Pack zeigt der Turm nach vorne, wie vorher.
- `pnpm run preview:bedrock-turret` zeichnet das Bild neu. Das ist kein Bedrock-Client.

### 💡 Lichter für Bedrock

> **Zurzeit aus.** Bedrock setzt nur auf den Kopf des Rüstungsständers, was der **erste** Render-Controller eines Attachables zeichnet. Alles aus
> einem zweiten liegt 1,5 Blöcke zu tief: Mit eigenen Controllern für Lampen und Licht steckten alle Fahrzeuge im Boden (gesehen im Spiel, 2026-12-28).
> Jedes Fahrzeug hat deshalb genau einen, `test_lights.py` prüft das. Außerdem beachtet das Material `entity_beam_additive` keine Texturen.
> Die Teile für das Licht sind in den Modellen, aber ausgeblendet, bis es einen Weg mit einem Controller gibt.

`scripts/bedrock_lights.py` macht die Lichter für die Generatoren von Autos, UFO und Raumschiffen, `scripts/bedrock_car_lights.py`
Scheinwerfer und Auspuff. Java-Spieler bekommen sie von der Mod.

| Licht                                                                      | wann                              |
| -------------------------------------------------------------------------- | --------------------------------- |
| Lampen an allen Fahrzeugen, Schein am UFO und grünes Licht darunter        | immer; am Tag fällt das nicht auf |
| Lichtkegel, Schein auf der Straße (nicht bei Booten), schwache Rücklichter | mit Fahrer im Dunkeln             |
| Bremslichter                                                               | mit Fahrer beim Bremsen           |
| Wolken aus dem Auspuff (nicht beim Raumauto und bei Booten)                | mit Fahrer                        |
| Kleine Flamme hinter den Düsen der Schiffe                                 | mit Pilot                         |
| Feuer hinter den Düsen, je schneller, desto länger                         | ab 35 % der Höchstgeschwindigkeit |

Die Höchstgeschwindigkeit steht in `ENGINES` (`scripts/ship_design.py`) und muss zu `ShipKind` im Plugin passen.

Das Modell hängt an einem unsichtbaren Rüstungsständer. Es kennt dessen Geschwindigkeit, aber nicht Fahrer, Bremse und Dunkelheit. Die
sagt ihm CyberEnte-Space mit dem linken Bein des Ständers (`BedrockSignal`), das niemand sieht: Zustand × 10 + 5 Grad um Z,
Zustand = Summe aus 1 (Fahrer), 2 (dunkel) und 4 (bremst). Geyser macht daraus `q.skin_id`, `state_variables` liest sie. Ein Plugin, das
nichts sagt, lässt alles aus, was einen Fahrer braucht; ein altes Pack beachtet das Bein nicht.

`pnpm run preview:bedrock <Datei>` zeichnet die Zustände aus den fertigen Dateien. Es rechnet deren Molang selbst aus, ist aber kein Bedrock-Client.

### 🧪 Kampfauto als eigene Entity (Versuch)

Die Dateien `cyberente_server.*` und `textures/cyberente/server_car/` in `bedrock/` erzeugt `scripts/server_car.py` im
[Bedrock-Addon](https://github.com/CyberDuckSpace/minecraft-cyberente-bedrock-addon), nicht von Hand ändern. Zu sehen sind sie nur mit der
Geyser-Erweiterung von CyberEnte-Space und eingeschaltetem `bedrock_cars`; ohne beides bleibt das Modell am Rüstungsständer.

### 🧪 Formulare auf Bedrock (Versuch)

`pnpm run generate:bedrock-forms` (`scripts/generate_bedrock_forms.py`) erzeugt `bedrock-forms/`: Formulare dunkel mit Türkis. Es ist ein
eigenes Pack im Release, `CyberEnte-ResourcePack-BedrockForms.mcpack`. So ändert sich nichts, solange es niemand einschaltet, auch falls ein
Bedrock-Update es unbrauchbar macht.

- **Erkennen:** Nur Formulare mit `§o§l§k§l§o` am Ende des Titels sehen so aus. Das Zeichen ist unsichtbar. Alle anderen (andere Plugins,
  das Spiel selbst) zeigt das Pack wie immer: Es ergänzt `server_form.json` mit `modifications` und ersetzt nichts.
- **Ein- und ausschalten:** [Anleitung in Core](https://github.com/CyberDuckSpace/minecraft-cyberente-core/blob/master/docs/bedrock.md). Core installiert das Pack
  in den eigenen Ordner, gibt es Geyser nur bei eingeschaltetem `bedrock_forms` und hängt nur dann das Zeichen an.
- **Name, UUID und Zeichen** kennt auch Core (`BedrockPacks`, `BedrockForms`, `ResourcePackTarget`), nur zusammen ändern.
- **Eingabefelder** und Schieber behalten das Aussehen von Minecraft, nur Fenster, Titel und Absenden sind neu.
- **Haltbarkeit:** Microsoft [beschreibt JSON UI](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/jsonuireference/examples/jsonuilist)
  weiter und nennt kein Ende. Das [Bedrock Wiki](https://wiki.bedrock.dev/json-ui/json-ui-intro) rechnet damit, dass Ore UI es in den nächsten Jahren ablöst und
  solche Packs dann nicht mehr gehen. Nach jedem großen Bedrock-Update also kurz nachsehen; im Zweifel das Pack herausnehmen.
- **Geprüft** (2026-12-29): Verweise gegen Mojangs `bedrock-samples` 1.26.70, das Zeichen in den Paketen von Geyser 2.12.2. **Nicht geprüft:** das Aussehen
  auf einem echten Gerät.

### 🐄 Mondkuh-Helm und Anzug

`pnpm run generate:cow-helmet` (`scripts/generate_cow_helmet.py`) erzeugt den Glashelm `cyberente:cow_helmet`. Ihn trägt
für Bedrock-Spieler ein unsichtbarer Rüstungsständer auf der Kuh; Java-Spieler sehen im Plugin einen Glasblock.
Zum Modell für Bedrock gehört auch der Raumanzug, vereinfacht.

### 👾 Leben auf Mond und Mars

`pnpm run generate:space-life` (`scripts/generate_space_life.py`) erzeugt für Java den Anzug der Mondkühe, die Helme der Plünderer und
den Kopf des Felsbrockens. Das Plugin gibt ihnen Blöcke des Spiels (weißer Beton, rotes und schwarzes Glas, gemeißelter roter Sandstein)
mit einem Namen in `custom_model_data`; nur die mit Namen sehen anders aus. Ohne Pack bleibt der Block, es fehlt nie eine Textur.
`python3 -I scripts/generate_space_life.py --preview <Datei>` zeichnet sie.

### 🐼 Seltene Tiere von Verdania

![Leuchtpanda, Kristallhirsch, Glühpapagei und Nebelkatze von vorne und hinten](../images/verdania-animals.png)

`pnpm run generate:verdania-animals` (`scripts/generate_verdania_animals.py`) erzeugt, was an den Tieren leuchtet: Pilze und Streifen
(`glow_panda`), Geweih und Rücken (`crystal_antlers`, `crystal_back`), Federn (`glow_parrot`) und Nebel (`fog_cat`). Die Körper sind Tiere des
Spiels: Panda, Lama, Papagei und Katze.

- Java: Das Plugin lässt Displays mitreiten, mit Blöcken und Pflanzen des Spiels und einem Namen in `custom_model_data`. Ohne Pack sieht man
  Pilzlicht, Amethyst, Fackellilie und hellblaues Glas.
- Bedrock: Ein unsichtbarer Rüstungsständer reitet mit und trägt alles als ein Item, `cyberente:glow_panda`, `cyberente:crystal_deer`,
  `cyberente:glow_parrot` oder `cyberente:fog_cat`. Das Geweih dreht sich dort nicht mit dem Kopf. Sitzt etwas zu hoch oder zu tief, nur die
  Höhe in `ANIMALS` ändern.
- Größe und Mitte jedes Teils stehen in `PARTS` und müssen zu `VerdaniaAnimal` in CyberEnte-Space passen.
- Vorschau: `python3 -I scripts/generate_verdania_animals.py --preview images/verdania-animals.png`, mit groben Körpern.

Ihre Rufe `cyberente:animal.<tier>` macht `generate:sounds`.

### 🦆 Quakenburg

`pnpm run generate:guards` (`scripts/generate_guards.py`, Formen in `scripts/guard_design.py`) erzeugt die Wächter von CyberEnte-Space:

![Wächter der Stationen und der Missionen auf dem Mars, mit Gewehr oder mit Schlagstock und Schild](../images/guards.png)

- **Java:** je Teil ein Item `cyberente:guard/<station|mars>_<body|head|leg|rifle|baton>`, das Gelenk ist die Mitte des Modells. Das Plugin (`guards/GuardModel`) setzt sie mit Item-Displays
  zusammen und bewegt sie.
- **Bedrock:** An Stationen trägt ein unsichtbarer Rüstungsständer `cyberente:guard_station`. In Missionen trägt der Zombie oder das Skelett `cyberente:guard_mars` als Helm. Die Knochen
  heißen wie seine und bewegen sich mit.
- Zu hoch oder zu tief auf Bedrock: nur `STAND_OFFSET` ändern.
- Vorschau: `python3 -I scripts/generate_guards.py --preview images/guards.png`.

`pnpm run generate:ducks` und `pnpm run generate:town-items` erzeugen die Enten, die Markierungen, die Werkstatt und die Waren der
Entenstadt, `pnpm run generate:inventions` die Erfindungen. Namen, Frames und Farben, die das Plugin braucht: [quakenburg.md](quakenburg.md).

### 🔫 Laserkopf

`pnpm run generate:laser-head` (`scripts/generate_laser_head.py`) erzeugt den Kopf des Abwehr-Lasers gegen Meteoroiden,
`cyberente:laser_head`. Er schwebt und dreht sich über der Laserstation: für Java-Spieler als Item-Display, für
Bedrock-Spieler auf dem Kopf eines unsichtbaren Rüstungsständers.

### 🛸 UFO

`pnpm run generate:ufo` (`scripts/generate_ufo.py`) erzeugt die fliegende Untertasse mit Glaskuppel. Java-Spieler sehen
zwei Item-Displays im Maßstab der Autos: `cyberente:ufo` (Rumpf) und `cyberente:ufo_ring` (Ring an der Unterseite, den
das Plugin dreht). Für Bedrock-Spieler trägt ein unsichtbarer Rüstungsständer `cyberente:ufo`; darin sind Rumpf und Ring,
und der Ring dreht sich durch eine Animation.

Im Inventar ist das UFO ein Netherstern mit `cyberente:ufo` in `custom_model_data`: `java/assets/minecraft/items/nether_star.json`
zeigt dafür das eigene Icon, alle anderen Nethersterne bleiben, wie sie sind. Für Bedrock steht es als `cyberente:held_ufo`
in den Geyser-Mappings. Ohne Pack sieht man den Netherstern.

Die blaue Linie im Cockpit (`front_line`) zeigt dem Piloten, wo vorne ist: flach auf dem Boden vom Sitz bis zum Fuß der Kuppel, mit hellem Rand.
Sie hat eine eigene Textur, weil der Boden die Farbe des UFOs annimmt. In Java leuchtet sie.

Vorschau von vorn, oben und unten: `python3 -I scripts/generate_ufo.py vorschau.png` (danach `pnpm format`).

### 🚀 Raumschiffe

`pnpm run generate:ships` (`scripts/generate_ships.py`) erzeugt Späher, Rettungsschiff, Frachter und Jäger in den 16
Farben der Autos, dazu die Farben des UFOs (danach `pnpm format`; nach `generate:ufo` immer auch `generate:ships`):

![Die vier Raumschiffe von vorne, hinten und der Seite](../images/ships.png)

- `scripts/ship_design.py`: die Bauteile. Form, Sitze und Größe gehören zu `ship-models.json` im Plugin, das die Schiffe
  ohne Pack aus Block-Displays baut: beides zusammen ändern.
- Je Schiff gibt es ein Modell und eine Textur. Lackierte Teile sind darin grau, Java färbt sie mit `tints` in
  `items/ship_<art>_<farbe>.json`, für Bedrock gibt es je Farbe eine Textur und ein Attachable.
- Im Inventar ist jedes Schiff ein Netherstern mit seinem Namen in `custom_model_data`, wie das UFO.
- Vorschau: `python3 -I scripts/generate_ships.py --preview <Datei>`, mit `--preview-bedrock` aus den Bedrock-Dateien.
- Danach `generate_rocket.py` und `generate_menu_pictures.py` laufen lassen: das Skript räumt auch die Rakete `ship_rocket` weg.

#### Flugzeuge

Dasselbe Skript macht die vier Flugzeuge `plane_sport`, `plane_travel`, `plane_cargo` und `plane_combat`, genauso in 16 Farben und auch
als Netherstern. Ihre Bauteile stehen in `scripts/plane_design.py`, die einfachen Blöcke ebenfalls in `ship-models.json`.

![Sport-, Reise-, Fracht- und Kampfflugzeug von vorne, hinten und der Seite](../images/planes.png)

`--preview=planes` und `--preview-bedrock=planes` zeichnen sie statt der Schiffe.

### 📦 Gravitationslaser und schwere Objekte

`pnpm run generate:gravity` (`scripts/generate_gravity.py`) erzeugt den Laser und was er bewegt: `cyberente:heavy_container`,
`cyberente:heavy_engine` und `cyberente:heavy_satellite`. Größe und Form passen zu `HeavyKind` in CyberEnte-Space, dessen einfache Blöcke
Spieler ohne Pack sehen. Java-Spieler sehen die Objekte als Item-Display (16 Pixel = 1 Block, der Boden ist Pixel 0), für
Bedrock-Spieler trägt sie ein unsichtbarer Rüstungsständer. Texturen und Bauteile kommen zum Teil aus `generate_ships.py`.

![Container, Triebwerk und Satellit von vorne, hinten und der Seite, darunter die Geräte in der Hand](../images/gravity.png)

`python3 -I scripts/generate_gravity.py --preview images/gravity.png` zeichnet das Bild neu, `--preview-bedrock <Datei>` dasselbe aus den
Dateien für Bedrock.

Gravitationslaser, Laser Gun, Laser-SMG, Lasergewehr, Bohrer und Mining-Laser sind Böenruten (`minecraft:breeze_rod`) mit `cyberente:gravity_laser`, `cyberente:laser_gun`, `cyberente:laser_smg`, `cyberente:laser_rifle`,
`cyberente:mining_drill` oder `cyberente:mining_laser` in `custom_model_data`; ohne Pack sieht man die Rute. Nur der Bohrer hat das Item-Modell der Eisenspitzhacke
und sieht ohne Pack so aus, darum überschreibt das Pack auch `items/iron_pickaxe.json`. Ein neues Gerät ist ein Eintrag in `TOOLS`.
In der Hand sind sie 3D-Modelle (Formen in `scripts/device_design.py`), auf Java (`<gerät>_held`, Haltung in `DEVICE_DISPLAY`) auch am Boden und im Rahmen. Im Inventar sind sie Bilder.
Die Bilder von Gewehr und SMG haben 32×32 Pixel. Den Schuss des Gewehrs `cyberente:gun.laser_rifle` macht `generate:sounds`.

#### Haltung der Waffen

![Spieler halten die Waffen mit beiden Armen nach vorne, von allen Seiten und aus der eigenen Sicht](../images/weapons-held.png)

Waffen hält man ab 7.2.0 wie eine geladene Armbrust, die anderen Geräte wie bisher.

- **Java** hebt die Arme nur bei einer Armbrust mit Pfeil. CyberEnte-Space macht darum aus der Waffe in der Hand `minecraft:crossbow` mit `charged_projectiles` und
  dem Item-Modell der Böenrute. Das Pack erkennt das an `minecraft:charge_type` = `arrow` und nimmt die Modelle `…_aimed`: dieselben, nur anders gehalten.
- **Eigene Sicht:** Das Spiel rückt eine geladene Armbrust in die Mitte, `scripts/two_hands.py` rechnet das heraus. `swap_animation_scale: 0` hält die Hand beim Schießen oben.
- **Bedrock:** `animation.player.holding` im Pack ersetzt die Haltung des Spiels. Mit einer Waffe ist es die der Armbrust, sonst die bekannte. Die Waffen von Java-Spielern
  sind für Geyser eigene Items (`…_aimed`, `GUN_ITEMS`).
- **Vorschau:** `pnpm run preview:weapons-held`.

#### Bewegung der Geräte

![Die sechs Geräte in Ruhe, beim Schießen oder Arbeiten und beim Aufladen](../images/weapon-animations.gif)

Für Java in `scripts/device_motion.py`; die Dateien liegen in `models/item/device/` und `textures/item/device/`.

| Was                               | Woran der Client es erkennt                       | Wie                                                                                  |
| --------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------ |
| Ruhe                              | immer                                             | animierte Textur der Lichter, beim Gravitationslaser läuft ein Licht um den Ring     |
| Rückstoß, Mündungsblitz, Aufladen | `minecraft:cooldown`: was von der Pause übrig ist | für jeden Abschnitt ein Modell; Lichtleisten sind Bauteile mit `_meter` in der Rolle |
| Bohrer dreht sich                 | Angriffstaste gedrückt (`keybind_down`)           | der Bohrkopf steckt in allen Stellungen im Modell, die Textur zeigt immer nur eine   |
| Mining-Laser glüht                | Benutzen-Taste gedrückt                           | hellere Lichter, dazu Licht zwischen den Klauen                                      |

- **Andere Spieler:** Ihr Client kennt weder Pause noch Tasten. Dafür schickt CyberEnte-Space ihnen in `custom_model_data` hinter dem Namen eine Zahl (`floats[0]`):
  bei Waffen den Rest der Pause (1 = gerade geschossen, 0 = bereit), bei Bohrer und Mining-Laser 1, solange sie arbeiten. Ohne die Zahl sehen andere nur die Ruhe.
- **Leerer Akku** (Balken unter dem Item bei 99 %): Bohrer und Mining-Laser bleiben aus.
- **SMG:** Ihre Lichter werden beim Schießen kaum dunkler, sonst würden sie flackern (`dark` in `GUNS`).
- **Tempo:** Die Abschnitte gelten für die Pause ohne Stufen (`GUNS`); schießt eine Waffe schneller, läuft alles schneller ab.
- **Vorschau:** `pnpm run preview:devices` zeichnet das Bild und `images/weapon-animations.png` aus den fertigen Dateien neu, nur die Vorschauen brauchen Pillow und NumPy.

#### Geräte auf Bedrock

![Die Geräte auf Bedrock: Ruhe, Schuss und Arbeit, von außen, in der linken Hand und die Geschosse](../images/weapons-bedrock.png)

`scripts/device_bedrock.py` macht aus denselben Formen, Farben und Zahlen Attachables. Alles steckt in einem Modell: für jeden Zustand der Lichter eine Textur,
Blitz, Bohrkopf und Licht zwischen den Klauen sind eigene Bones. Das Modell macht die Bewegung des Arms rückgängig und liegt dann genau da, wo Java es hält.

| Was                               | Woran Bedrock es erkennt                                                                                              |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Ruhe                              | Zeit                                                                                                                  |
| Rückstoß, Mündungsblitz, Aufladen | eigene Pause `cyberente:<waffe>` (Geyser reicht sie weiter), dazu `cyberente:<waffe>_charge`, die doppelt so lang ist |
| Bohrer, Mining-Laser an           | Pause `cyberente:works`, solange sie läuft; der Bohrer dreht sich auch, wenn der Arm ausholt                          |
| dasselbe bei anderen Spielern     | eigene Items `<waffe>_shot` und `<werkzeug>_on`, wenn `floats[0]` in `custom_model_data` groß genug ist (`SHOWN`)     |

- **`…_charge` und `cyberente:works`** startet CyberEnte-Space nur bei Bedrock-Spielern. Kein Item gehört dazu, sie sperren also nichts. Fehlen sie, gilt die Pause
  ohne Stufen, und der Mining-Laser bleibt dunkel.
- **Nicht zu erkennen:** wie weit die Waffe eines anderen geladen ist, und die Tasten. Andere sehen nur Blitz und Rückstoß für einen Moment.
- Bedrock blendet Bilder nicht ineinander: Die Lichter wechseln in kleinen Stufen.
- `pnpm run preview:bedrock-devices` zeichnet das Bild neu (`scripts/bedrock_hand.py` rechnet das Molang aus). Das ist kein Bedrock-Client.

#### Geschosse auf Bedrock

`pnpm run generate:bolts` (`scripts/generate_bolts.py`) erzeugt `cyberente:laser_bolt`, `_rifle`, `_enemy` und `_vehicle`. Java zeigt fliegende Blöcke, das kennt Bedrock nicht: Dort
trägt **ein** unsichtbarer Rüstungsständer in der Mitte des Wegs das Item, und das Geschoss fliegt per Molang von Anfang bis Ende. Steigung und Länge sagt das linke Bein
des Ständers, wie bei der Rakete; die Zahlen stehen oben im Skript und in `BedrockBolt` im Plugin.

### 🧰 Frachtboxen

`pnpm run generate:cargo-boxes` (`scripts/generate_cargo_boxes.py`) erzeugt die kleine und die große Frachtbox der Spieler: in der Welt
`cyberente:heavy_cargo_box_small` und `cyberente:heavy_cargo_box_large`, gebaut wie die schweren Objekte oben, dazu das Bild im Inventar.

![Kleine und große Frachtbox von vorne, hinten und der Seite, daneben das Icon](../images/cargo_boxes.png)

`python3 -I scripts/generate_cargo_boxes.py --preview images/cargo_boxes.png` zeichnet das Bild neu, `--preview-bedrock <Datei>` dasselbe
aus den Dateien für Bedrock.

Das Item ist Papier mit dem Aussehen `minecraft:barrel` und `cyberente:cargo_box_small` oder `cyberente:cargo_box_large` in
`custom_model_data`; ohne Pack sieht man ein Fass.

### 🚀 Rakete von Jäger und Panzerwagen

`pnpm run generate:rocket` (`scripts/generate_rocket.py`) erzeugt `cyberente:ship_rocket`: die Munition im Inventar und die Rakete im
Flug. Java-Spieler sehen sie als Item-Display (16 Pixel = 1 Block, die Mitte der Rakete ist die Mitte des Items), für Bedrock-Spieler
trägt sie ein unsichtbarer Rüstungsständer. Wie steil sie fliegt, sagt das Plugin Bedrock über dessen linkes Bein, wie bei den Lichtern
der Fahrzeuge.

![Rakete von vorne, hinten und der Seite, daneben das Icon](../images/rocket.png)

`python3 -I scripts/generate_rocket.py --preview images/rocket.png` zeichnet das Bild neu, `--preview-bedrock <Datei>` dasselbe aus den
Dateien für Bedrock.

Die Munition ist Papier mit dem Aussehen `minecraft:firework_rocket` und `cyberente:ship_rocket` in `custom_model_data`; ohne Pack sieht
man eine Feuerwerksrakete.

### ⚔️ Kampf-Sachen

`pnpm run generate:combat` (`scripts/generate_combat.py`) erzeugt Energieklinge, Energieschild, Weltraum-Ration und Med-Kit. Es sind normale
Items mit `cyberente:<name>` in `custom_model_data`, ohne Pack sieht man diese:

| Name            | Item                     |
| --------------- | ------------------------ |
| `energy_blade`  | `minecraft:iron_sword`   |
| `energy_shield` | `minecraft:shield`       |
| `space_ration`  | `minecraft:cooked_beef`  |
| `med_kit`       | `minecraft:golden_apple` |

Den Schild zeichnet Java in 3D, er bewegt sich beim Blocken wie der normale. Bedrock zeigt alle vier als flaches Bild. Alle anderen
Schwerter, Schilde, Steaks und goldenen Äpfel sehen aus wie immer.

![Die vier Bilder, darunter der Schild von vorne und hinten](../images/combat.png)

`python3 -I scripts/generate_combat.py --preview images/combat.png` zeichnet das Bild neu.

### 🖼️ Bilder für die Menüs

`pnpm run generate:menu-pictures` kopiert die flachen Bilder unserer Items aus dem Bedrock-Pack nach
`java/assets/cyberente/textures/item/menu/`: Java zeichnet Schiffe und Autos in 3D, auf Knöpfen geht das nicht. Nach neuen Items neu
ausführen; `python3 -I scripts/generate_menu_pictures.py --names` ergibt die Liste `own-menu-icons.txt` in Core.

**Symbole:** `SYMBOLS` in `scripts/generate_town_items.py` sind flache Bilder (14 × 14, der dunkle Rand kommt von selbst), die für eine Art von Sachen stehen, zum
Beispiel `cyberente:symbol/tools` vor einer Gruppe im Shop. Die Zeichen aus `MARKERS` (`cyberente:town/marker/…`) schweben über NPCs, Kisten und
Bänken und stehen in deren Fenstern; auf Bedrock dort als flaches Bild.

### 🧑‍🚀 Raumanzug

![Die Anzüge aus Leder, Eisen, Diamant und Netherit, ohne und mit Rucksack](../images/suit.png)

`pnpm run generate:suit` (`scripts/generate_suit.py`) erzeugt die Anzüge aus Leder, Eisen, Diamant und Netherit: Icons und
Texturen am Körper. Streifen und Visier haben je Material eine andere Farbe.

- Namen: `suit_<material>_<teil>`, bei Netherit nur `suit_<teil>`. Das Oberteil gibt es auch mit `_backpack` am Ende.
- Für Java steht die Rüstung in `equipment/`, für Bedrock gibt es je Teil ein Attachable.
- Der Rucksack ist auf Java auf den Rücken gemalt, weil Rüstung dort keine eigene Form haben kann. Auf Bedrock ist er ein
  Kasten in `geometry.cyberente.suit_backpack`.
- Vorschau: `python3 -I scripts/generate_suit.py --preview images/suit.png`.

![Die Module und die Upgrade-Bank](../images/suit-modules.png)

`pnpm run generate:suit-modules` (`scripts/generate_suit_modules.py`) erzeugt die Module als Items und die Upgrade-Bank. Module
sind Echosplitter mit `cyberente:suit_module_<modul>` in `custom_model_data`, normale Echosplitter ändern sich nicht. Die
Bank ist ein brauner Pilzblock ohne Rinde, wie die Erze. `--preview <datei>` schreibt nur ein großes Bild.

![Die Upgrade-Bänke von Mond, Erde, Mars, Nether, End, Verdania und Quakenburg](../images/suit-benches.png)

Jede Hauptstation hat ihre eigene Bank (`scripts/suit_bench_design.py`): derselbe Aufbau, aber aus den Blöcken der Station. In der Welt
ist sie ein brauner Pilzblock mit Rinde auf genau einer Seite: Norden Erde, Osten Mars, Süden Nether, Westen End, unten Verdania
(`LOOKS`, im Plugin `BenchLook`). Die Bank der Werkstatt in Quakenburg hat Rinde im Norden und Süden (ab 6.4.0). Ein älteres Pack zeigt dort einen Pilz, deshalb setzt CyberEnte-Space sie erst, wenn Core dieses
Pack verteilt (`BenchPack.SINCE`, ab 6.3.0). Vorschau: `python3 -I scripts/generate_suit_modules.py --preview-benches images/suit-benches.png`.

### 🔋 Ladepad und Energiezelle

![Ladepad und Energiezelle](../images/charging.png)

`pnpm run generate:charging` (`scripts/generate_charging.py`) erzeugt beide. Die Zelle ist ein Echosplitter mit
`cyberente:energy_cell`, das Pad ein roter Pilzblock mit `cyberente:charging_pad` in `custom_model_data`. In der Welt ist das Pad ein
roter Pilzblock, der nur oben und unten Rinde hat; ohne Rinde ist er das Marserz, einer ist der [Lucky Block](#-lucky-block), alle anderen sehen aus wie sonst.
Immer nach `generate:ores` und `generate:suit-modules` ausführen: Es ergänzt deren Dateien. Die Oberseite leuchtet im Dunkeln,
der Block selbst gibt kein Licht. Vorschau: `python3 -I scripts/generate_charging.py --preview images/charging.png`.

### 🍀 Lucky Block

![Der Lucky Block von zwei Seiten, seine Seite und Oberseite und das Symbol auf Bedrock](../images/lucky-block.png)

`pnpm run generate:lucky` (`scripts/generate_lucky.py`) erzeugt den Block der Lucky-Block-Inseln. Immer nach `generate:charging` ausführen: Es ergänzt dessen Dateien.

- **Block:** ein roter Pilzblock mit Haut überall außer unten und im Osten. So wächst er nie, und gebaut entsteht er nur, wo ein Balken nach Osten auf einer einzelnen Säule liegt. Alle anderen sehen aus wie sonst.
- **Item:** derselbe Block mit `cyberente:lucky_block` in `custom_model_data`, auf Bedrock als flaches Symbol.
- **Licht:** Das Modell leuchtet im Dunkeln. Auf Bedrock gibt der Block selbst Licht, auf Java stellt CyberEnte-Space einen unsichtbaren Lichtblock darüber.
- Space benutzt Block, Felix, Tilda und Turbo erst, wenn Core ein Pack ab 7.0.0 verteilt. Ein älteres zeigt dort einen Pilz. Den Zustand nur zusammen mit dem Plugin (`LuckyLook`) ändern.
- Vorschau: `python3 -I scripts/generate_lucky.py --preview images/lucky-block.png`.

### 🛡️ Kampfanzug

![Die Kampfanzüge aus Leder, Kette, Kupfer, Eisen, Diamant und Netherit, mit Rucksack und in anderen Farben](../images/combat-suit.png)

`pnpm run generate:combat-suit` (`scripts/generate_combat_suit.py`, gezeichnet in `scripts/combat_suit_design.py`) erzeugt die Anzüge
aus sechs Materialien mit wuchtigen Platten und schmalem Visier. Immer nach `generate:suit` und `generate:suit-modules` ausführen.

- Namen: `combat_<material>_<teil>`, das Oberteil auch mit `_backpack` am Ende.
- **Farbe:** Akzente und Visierglas. Java färbt die graue Ebene `…_accent` mit `dyed_color`. Bedrock kann das bei eigenen Items nicht,
  deshalb gibt es dort je Farbe ein Attachable und eine Textur; `custom_model_data` nennt den Farbstoff. Ohne Farbe ist er orange.
- `empty_suit_<teil>` und `empty_suit_module_<modul>` sind blasse Bilder für leere Plätze der Upgrade-Bank (nur Java).
- Vorschau: `python3 -I scripts/generate_combat_suit.py --preview images/combat-suit.png`.

### 🧑 NPCs

![Luna, Ares, Gaia, Silva, Orion, Nova, Vega, Iris, Felix, Tilda, Turbo und der Gefangene von vorne und hinten](../images/npcs.png)

`pnpm run generate:npcs` (`scripts/generate_npcs.py`) zeichnet die Skins der Figuren in den Stationen: `luna` (Mond), `ares`
(Mars), `gaia` (Erde), `silva` (Verdania), `orion` (Pilot in der Hauptstation), `nova` (Shop), `vega` (Ankauf), `iris` (Flaggen), `felix` (Lucky-Block-Inseln), `tilda` (Zufallsrezepte), `turbo` (Autorennen) und `prisoner` (Gefangener). Es sind eigene Skins mit 64×64 Pixeln für das
breite Modell in `java/assets/cyberente/textures/entity/npc/`. Das Plugin zeigt sie als `cyberente:entity/npc/<id>`, aber nur
Java-Spielern mit diesem Pack; alle anderen sehen eine Figur aus dem Spiel in farbiger Kleidung.
`python3 -I scripts/generate_npcs.py --preview images/npcs.png` zeichnet das Bild oben neu.

### 💎 Erze der Planeten und Datenspeicher

`pnpm run generate:ores` (`scripts/generate_ores.py`) erzeugt die Items `cyberente:moon_crystal`, `cyberente:mars_ore`, `cyberente:glow_resin` (Verdania) und
`cyberente:probe_data` (Datenspeicher der Sonden) und die Erzblöcke. Ein Erzblock ist ein Pilzblock, der auf keiner
Seite Rinde hat: der Pilzstiel für den Mondkristall, der rote Pilzblock für das Marserz. Das Leuchtharz ist ein brauner Pilzblock, der nur oben
Rinde hat, denn ohne Rinde oder mit Rinde auf einer anderen Seite ist er eine Upgrade-Bank; alle schreibt `generate:suit-modules`. Alle anderen Pilzblöcke sehen aus wie sonst. Für Bedrock stehen sie in `geysermc/geyser_block_mappings.json`, weil Geyser Blöcke nur im Format 1 liest und
Items im Format 2.

### 🪙 Geld als Item

`pnpm run generate:space-coin` (`scripts/generate_space_coin.py`) zeichnet die Münze. Das Item im Plugin ist ein Goldklumpen mit
`cyberente:space_coin` in `custom_model_data`: Ohne Pack bleibt er ein Goldklumpen, normale Goldklumpen ändern sich nicht.
`--preview <datei>` schreibt nur ein großes Bild.

Dieselbe Münze steht als Zeichen hinter Geldbeträgen statt „Space Coins“. Danach `pnpm run generate:glyphs` für Bedrock und `pnpm run format`.

- **Zeichen:** `\uE201` in `java/assets/minecraft/font/default.json` und mit demselben Code in `bedrock/font/glyph_E2.png`. 14 Pixel hoch bei
  Höhe 7, also so hoch wie ein großer Buchstabe und bei GUI-Größe 2 und 4 ohne Verzerrung. Auf Bedrock füllt sie gut 60 % der Zelle
  (`FONT_PIXEL` in `generate_glyph_e2.py`), sonst wirkt sie neben der Schrift zu groß.
- **Java:** der Text `cyberente.coin` in `lang/en_us.json`, wie beim Logo. Core schickt den Namen der Währung als Ersatz mit.
- **Bedrock:** Core schickt das Zeichen nur, wenn Geyser dem Spieler dieses Pack ab 7.1.0 gegeben hat.
- **Nicht umbenennen:** Zeichen und Text stehen auch in `messages/CoinSymbol` von Core.

### 🔊 Hupen und Motoren

Die sechs Autohupen des Plugins (`cyberente:vehicle/horn.classic`, `.melody`, `.siren`, `.truck`, `.bell`, `.boat`) sind
synthetisch erzeugt, ohne Aufnahmen: `pnpm run generate:sounds` (`scripts/generate_sounds.py`, braucht `ffmpeg` mit
libvorbis) schreibt die Mono-Ogg-Dateien für Java (`java/assets/cyberente/sounds.json`) und Bedrock
(`bedrock/sounds/sound_definitions.json`, gleiche Namen, Geyser reicht sie durch).

Dasselbe Skript macht die Motoren `cyberente:vehicle/engine.car`, `.boat`, `.plane` und `.ship`: je 1,5 Sekunden, leise und tief. Das Plugin
startet nach 1,1 Sekunden den nächsten Ton (`EngineKind` in Space), die 0,4 Sekunden Blende gleichen sich dabei aus. Länge und Blende also nur
zusammen mit dem Plugin ändern. `pnpm run test:sounds` rechnet nach, dass am Übergang nichts knackt oder lauter wird, dass nichts pfeift und
dass jeder Motor leiser als jede Hupe ist.
