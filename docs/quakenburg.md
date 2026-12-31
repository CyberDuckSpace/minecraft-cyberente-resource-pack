# Quakenburg

Enten und Sachen der Entenstadt für CyberEnte-Space. Die Namen hier nutzt das Plugin, `pnpm run test:ducks` prüft sie. Alles ist eigenes
Design, nichts ist bekannten Enten nachempfunden.

## Enten

![Bewohner, Händlerin, Fridolin, Professor Zahnrad, Mathilde, Hafen, Bank, Strohhut und Strickmütze](../images/ducks.png)

Zeilen: Bewohner mit Halstuch, Händlerin, Fridolin, Professor Zahnrad, Bürgermeisterin Mathilde, Hafen, Bank, Strohhut, Strickmütze. Spalten: vorn,
Seite, hinten, dann die Frames 0 bis 9.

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

## Markierungen, Werkstatt und Waren

![Markierungen, Werkstatt von vorn und hinten, Waren](../images/town-items.png)

| Item-Modell                                                                | Was                                                         |
| -------------------------------------------------------------------------- | ----------------------------------------------------------- |
| `cyberente:town/marker/shop`, `missions`, `workshop`                       | Stand, Aushang, Schraubenschlüssel                          |
| `cyberente:town/marker/bank`, `harbour`, `guide`                           | Münze, Anker, Wimpel                                        |
| `cyberente:town/gear_small`, `gear_large`                                  | Zahnräder mit 1 und 2,5 Blöcken Durchmesser, 8 und 16 Zähne |
| `cyberente:town/apparatus_boiler`, `apparatus_telescope`, `apparatus_coil` | Kessel, Fernrohr, Spulen, knapp 2 Blöcke hoch               |
| `cyberente:town/pillow`, `reed_basket`, `water_lily_tea`, `pond_biscuits`  | Kissen, Schilfkorb, Seerosentee, Teichkekse                 |
| `cyberente:town/brass_gear`, `copper_spring`, `clockwork`                  | Messingzahnrad, Kupferfeder, Uhrwerk                        |

- Markierungen und Zahnräder haben ihre Mitte in der Mitte des Displays und drehen sich dort, die Zahnräder um Z. Die Apparate stehen wie die Enten.
- Die Waren sind flache Bilder auf Papier (`minecraft:paper` mit dem Item-Modell). Bedrock kennt sie als `cyberente:town_<ware>`.
- Den Quak-Laut `cyberente:duck.quack` macht `generate:sounds`.
- Auf Bedrock gibt es noch keine Ente, keine Markierungen und keine Werkstatt.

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
