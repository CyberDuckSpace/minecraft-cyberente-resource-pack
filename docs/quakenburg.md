# Quakenburg

Enten und Sachen der Entenstadt für CyberEnte-Space. Die Namen hier nutzt das Plugin, `pnpm run test:ducks` prüft sie. Alles ist eigenes
Design, nichts ist bekannten Enten nachempfunden.

## Enten

![Bewohner, Händlerin, Fridolin, Professor Zahnrad, Mathilde, Hafen, Bank, Strohhut, Strickmütze, Mutter mit Schal und drei Küken](../images/ducks.png)

Zeilen: Bewohner mit Halstuch, Händlerin, Fridolin, Professor Zahnrad, Bürgermeisterin Mathilde, Hafen, Bank, Strohhut, Strickmütze,
Mutter mit Schal und die Küken in ihren drei Farben, 2,2-mal so groß gezeichnet. Spalten: vorn, Seite, hinten, dann die Frames 0 bis 9.

| Item-Modell                       | Was                                    | Farben (`colors`)                          |
| --------------------------------- | -------------------------------------- | ------------------------------------------ |
| `cyberente:duck/body`             | Ente ohne Kleidung                     | 0 Gefieder, 1 Bauch (fehlt sie: fast weiß) |
| `cyberente:duck/outfit/market`    | Strohhut mit rotem Band, grüne Schürze | –                                          |
| `cyberente:duck/outfit/harbour`   | Regenhut, Schwimmweste                 | –                                          |
| `cyberente:duck/outfit/mayor`     | Seerosenhut, Umhang, Amtskette         | –                                          |
| `cyberente:duck/outfit/banker`    | Augenschirm, Weste, Fliege, Stift      | –                                          |
| `cyberente:duck/outfit/straw_hat` | nur Strohhut, grünes Band              | –                                          |
| `cyberente:duck/outfit/kerchief`  | Halstuch                               | 0 Stoff (fehlt sie: gelb)                  |
| `cyberente:duck/outfit/knit_cap`  | Strickmütze                            | 0 Wolle (fehlt sie: rot)                   |
| `cyberente:duck/outfit/shawl`     | Strickschal der Mütter, Beerenzweig    | 0 Wolle (fehlt sie: himbeerrot)            |
| `cyberente:duck/chick`            | Küken, ganze Figur                     | 0 Flaum, 1 Bauch (fehlen sie: gelb)        |
| `cyberente:duck/fridolin`         | ganze Figur                            | –                                          |
| `cyberente:duck/zahnrad`          | ganze Figur                            | –                                          |

`body` und ein `outfit` sind zwei Displays an derselben Stelle und bekommen immer denselben Frame.

**Frame:** `custom_model_data`, `floats[0]` = Frame / 16. Ohne Zahl steht die Ente.

| Frame | Bewegung                                                                                      |
| ----- | --------------------------------------------------------------------------------------------- |
| 0     | steht                                                                                         |
| 1–4   | watschelt: rechter Fuß vorn, linker Fuß geht vorbei, linker Fuß vorn, rechter Fuß geht vorbei |
| 5–6   | schwimmt: der Bauch ist auf Höhe 0, die Füße paddeln abwechselnd bis 1,4 Pixel darunter       |
| 7–8   | quakt: Schnabel halb offen, dann weit offen mit erhobenen Flügeln                             |
| 9     | sitzt: Bauch am Boden, Füße nach vorn, Augen halb zu                                          |

Drehen, Wippen und Neigen des ganzen Körpers macht das Plugin mit der Transformation des Displays.

**Größe:** 16 Pixel sind ein Block, ohne Hut ist eine Ente 1,5 Blöcke hoch, mit Schnabel und Schwanz 1,2 lang. Die Sohlen sind an der Unterkante des
Modells, also einen halben Block (mal Größe) unter der Mitte des Displays. Vorne ist dort, wohin das Display schaut.

**Gefieder** (Farbe 0 und 1), in `PLUMAGE` in `scripts/duck_design.py`:

| Gefieder                        | Farbe 0   | Farbe 1   |
| ------------------------------- | --------- | --------- |
| schieferblau (Standard)         | `#87B3E0` | `#E8F4FF` |
| rostrot                         | `#DD7A49` | `#FFDFBB` |
| braun                           | `#B38E6E` | `#FFEACA` |
| creme                           | `#FFE2A7` | `#FFF3D5` |
| oliv (Fridolin)                 | `#ABAE68` | `#FFFBDD` |
| fliedergrau (Professor Zahnrad) | `#BCAEDD` | `#F6EFFF` |

**Küken:** 0,53 Blöcke lang, 0,58 hoch, sonst wie die Enten: dieselben Knochen und Frames, nur so weit bewegt, wie die Beine lang sind (`little` in
`scripts/duck_design.py`). Körper, Kopf, Füße und Schopf sind dieselben Formen wie beim [Aufzieh-Entchen](#erfindungen) (`LITTLE_…` in
`scripts/invention_design.py`), in Größe 0,62. Flaum und Bauch stehen in `DOWN`:

| Küken              | Farbe 0   | Farbe 1   |
| ------------------ | --------- | --------- |
| `lemon` (Standard) | `#FFD94A` | `#FFF1B0` |
| `cocoa`            | `#B08A5E` | `#F7E0A8` |
| `apricot`          | `#FFBC70` | `#FFE8C8` |

## Enten auf Bedrock

![Alle Bewohner mit Markierung, darunter die Bewegungen auf Bedrock und auf Java](../images/ducks-bedrock.png)

`scripts/bedrock_ducks.py` macht sie aus denselben Formen, Farben und Frames, `generate:ducks` schreibt sie mit. Ein unsichtbarer Rüstungsständer
an den Füßen der Ente trägt die ganze Ente als ein Item (Papier), ein zweiter an derselben Stelle die Markierung. Ab Pack 6.7.0.

| Item-Modell                            | Was                                                                                                                     |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `cyberente:duck/bedrock/<aussehen>`    | ganze Ente: `fridolin`, `zahnrad` oder `<kleidung>_<gefieder>`, mit anderem Stoff dahinter `_<farbe>` (`rrggbb`, klein) |
| `cyberente:duck/bedrock/chick_<farbe>` | Küken: `lemon`, `cocoa`, `apricot`                                                                                      |
| `cyberente:town/marker/<zeichen>`      | dieselben wie auf Java                                                                                                  |

- **Gefieder:** `slate`, `rust`, `brown`, `cream`, `olive`, `lilac`, wie `Plumage` im Plugin.
- **Farben:** Geyser gibt die Farben eines Items nicht weiter. Darum gibt es je Aussehen ein Item mit eigener kleiner Textur; Enten mit gleicher
  Kleidung teilen sich das Modell. Zieht jemand etwas Neues an, kommt eine Zeile in `DRESSED` dazu, sonst ist die Ente auf Bedrock unsichtbar.
- **Bewegung:** Das Plugin sagt nur, was die Ente tut, mit dem linken Bein des Ständers: Tätigkeit × 10 + 5 Grad um Z, beim Stehen 0.
  1 läuft, 2 schwimmt, 3 quakt, 4 sitzt. Frames, Wippen und Neigen laufen im Pack von selbst, im Takt von `DuckAnimation`. Ohne diese Angabe steht sie.
- **Küken:** Ständer und Angabe wie bei den Enten, eigene Animationen (`animation.cyberente.chick.*`), da ihre Gelenke woanders sind.
- **Markierung:** dreht sich langsam, statt immer zum Spieler zu schauen: Wo der ist, weiß ein Attachable nicht.
- Sitzt alles zu hoch oder zu tief, nur `BEDROCK_Y_OFFSET` ändern.
- `pnpm run test:bedrock-ducks` vergleicht jede Fläche mit Java, `pnpm run preview:bedrock-ducks` zeichnet das Bild. Das ist kein Bedrock-Client.

## Markierungen, Werkstatt und Waren

![Markierungen, Werkstatt von vorn und hinten, Waren](../images/town-items.png)

| Item-Modell                                                                | Was                                                         |
| -------------------------------------------------------------------------- | ----------------------------------------------------------- |
| `cyberente:town/marker/shop`, `missions`, `workshop`                       | Stand, Aushang, Schraubenschlüssel                          |
| `cyberente:town/marker/bank`, `harbour`, `guide`                           | Münze, Anker, Wimpel                                        |
| `cyberente:town/marker/sell`, `flags` (ab 7.1.0)                           | Geldsack, zwei gekreuzte Flaggen                            |
| `cyberente:town/marker/lucky`, `recipes`, `races` (ab 7.1.0)               | Lucky Block, bunte Werkbank, Zielflagge                     |
| `cyberente:town/marker/auction` (ab 7.1.0)                                 | Hammer des Auktionators                                     |
| `cyberente:town/gear_small`, `gear_large`                                  | Zahnräder mit 1 und 2,5 Blöcken Durchmesser, 8 und 16 Zähne |
| `cyberente:town/apparatus_boiler`, `apparatus_telescope`, `apparatus_coil` | Kessel, Fernrohr, Spulen, knapp 2 Blöcke hoch               |
| `cyberente:town/pillow`, `reed_basket`, `water_lily_tea`, `pond_biscuits`  | Kissen, Schilfkorb, Seerosentee, Teichkekse                 |
| `cyberente:town/brass_gear`, `copper_spring`, `clockwork`                  | Messingzahnrad, Kupferfeder, Uhrwerk                        |

- Markierungen schweben über den Enten, den NPCs der Stationen, der Bank und dem Auktionator. Eine neue ist ein Bild in `MARKERS` (`scripts/generate_town_items.py`), danach `generate:town-items`
  und `generate:ducks` (für Bedrock). Dazu kommt ihr Name in `test_ducks.py`, `test_bedrock_ducks.py` und `NpcMarker` im Plugin, dort mit der ersten Version des Packs.
- Markierungen und Zahnräder haben ihre Mitte in der Mitte des Displays und drehen sich dort, die Zahnräder um Z. Die Apparate stehen wie die Enten.
- Die Waren sind flache Bilder auf Papier (`minecraft:paper` mit dem Item-Modell). Bedrock kennt sie als `cyberente:town_<ware>`.
- Den Quak-Laut `cyberente:duck.quack` macht `generate:sounds`.
- Auf Bedrock gibt es [Enten und Markierungen](#enten-auf-bedrock), aber noch keine Zahnräder und Apparate.

## Erfindungen

![Schirm, Stiefel, Entchen, Quakophon und die Upgrade-Bank der Werkstatt von vorn, von hinten und als Bild](../images/inventions.png)

Normale Items mit `cyberente:<name>` in `custom_model_data`, ohne Pack sieht man das Item. Ab Pack 6.4.0.

| Name               | Erfindung           | Item                         | In der Welt                                         |
| ------------------ | ------------------- | ---------------------------- | --------------------------------------------------- |
| `feather_umbrella` | Federleicht-Schirm  | `minecraft:phantom_membrane` | 3D in der Hand, über dem Kopf                       |
| `pond_boots`       | Teichtreter-Stiefel | `minecraft:leather_boots`    | getragen Lederstiefel (Java) oder eigenes (Bedrock) |
| `wind_up_duckling` | Aufzieh-Entchen     | `minecraft:feather`          | 3D mit 9 Frames, `floats[0]` = Frame / 16           |
| `quackophone`      | Quakophon           | `minecraft:goat_horn`        | 3D in der Hand                                      |

- **Frames des Entchens:** 0 steht, 1–8 läuft; dabei dreht sich der Schlüssel halb herum. Vorne ist dort, wohin das Display schaut, die Sohlen sind an der
  Unterkante, 15 Pixel hoch.
- Im Inventar und auf Bedrock sind alle vier flache Bilder.
- Formen und Bilder: `scripts/invention_design.py`, Vorschau: `python3 -I scripts/generate_inventions.py --preview images/inventions.png`.
- Die Bank der Werkstatt ist `suit_bench_town`, sie kommt aus `generate:suit-modules`.

## Ändern

- `scripts/duck_design.py`: Formen, Farben, Kleidung und Frames, `scripts/generate_ducks.py` schreibt die Dateien. Gleiche Frames teilen sich ein Modell.
- `scripts/generate_town_items.py`: alles andere. `scripts/box_models.py`: was beide brauchen.
- Winkel nur in Schritten von 22,5 bis 45 Grad: Minecraft 26.3 kann mehr, ältere Versionen, die das Pack auch lesen, zeigen dann gar kein Modell.
- Bilder neu zeichnen: `python3 -I scripts/generate_ducks.py --preview images/ducks.png` und
  `python3 -I scripts/generate_town_items.py --preview images/town-items.png`.
