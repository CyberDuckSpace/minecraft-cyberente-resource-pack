#!/usr/bin/env python3
"""
Erzeugt das eigene Aussehen für Formulare auf Bedrock (Versuch, eigenes Pack ``bedrock-forms/``).

Formulare mit dem Zeichen ``MARKER`` im Titel sehen dunkel mit Türkis aus, alle anderen wie immer. Das Zeichen besteht nur
aus Schriftarten ohne Text dahinter, man sieht es also nicht. Es muss zu dem von Core passen.

Erzeugt:

- bedrock-forms/ui/server_form.json                        ergänzt die Formulare von Minecraft, ersetzt sie nicht
- bedrock-forms/textures/ui/cyberente_form/*.png, *.json   Fenster und Knöpfe mit Rändern, die sich nicht verziehen

Aufruf aus dem Repo-Hauptordner: ``pnpm run generate:bedrock-forms && pnpm format``. ``--check`` prüft nur, ob die Dateien
dazu passen. Keine Abhängigkeiten außer der Standardbibliothek.
"""

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "bedrock-forms"
TEXTURES = "textures/ui/cyberente_form"

MARKER = "§o§l§k§l§o"

TURQUOISE = (0x19, 0xD3, 0xFF)
INK = (0x07, 0x11, 0x1F)
TOP = (0x16, 0x30, 0x4F)
BOTTOM = (0x0A, 0x15, 0x25)
ROW = (0x1B, 0x35, 0x53)
ROW_HOVERED = (0x24, 0x46, 0x68)
ROW_PRESSED = (0x14, 0x50, 0x6E)
KEY_LINE = (0x2F, 0x87, 0xA8)
CLEAR = (0, 0, 0, 0)

TITLE_COLOR = [0.1, 0.83, 1.0]
TEXT_COLOR = [0.95, 0.98, 1.0]


# region Textures
def mix(first, second, share):
    return tuple(round(a + (b - a) * share) for a, b in zip(first, second))


def edge_distance(x, y, width, height, cut):
    """How many pixels a point is inside a rectangle with cut corners; below 0 it is outside."""
    side_x = min(x, width - 1 - x)
    side_y = min(y, height - 1 - y)
    return min(side_x, side_y, side_x + side_y - cut)


def window():
    """The window: ink outside, a turquoise line, and a line below the title."""
    width, height, cut = 32, 80, 7
    rows = []
    for y in range(height):
        row = []
        for x in range(width):
            inside = edge_distance(x, y, width, height, cut)
            if inside < 0:
                row.append(CLEAR)
            elif inside < 2:
                row.append((*INK, 255))
            elif inside == 2:
                row.append((*TURQUOISE, 255))
            elif y == 20 and 7 <= x < width - 7:
                row.append((*KEY_LINE, 255))
            else:
                row.append((*mix(TOP, BOTTOM, y / (height - 1)), 245))
        rows.append(row)
    return rows, [10, 24, 10, 10]


def button(fill, line):
    width, height, cut = 16, 16, 2
    rows = []
    for y in range(height):
        row = []
        for x in range(width):
            inside = edge_distance(x, y, width, height, cut)
            row.append(CLEAR if inside < 0 else (*(line if inside == 0 else fill), 255))
        rows.append(row)
    return rows, [4, 4, 4, 4]


def png(rows):
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    raw = b"".join(b"\0" + bytes(value for pixel in row for value in pixel) for row in rows)
    header = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


# endregion


# region UI
def shown_if(marked, source=None):
    """Shows a control only if the marker is in the title, or only if it is not."""
    same = f"((#title_text - '{MARKER}') = #title_text)"
    binding = {"binding_type": "view"}
    if source:
        binding["source_control_name"] = source
    binding["source_property_name"] = f"(not {same})" if marked else same
    binding["target_property_name"] = "#visible"
    return binding


def only_without_marker():
    """Additions to a form of Minecraft: everything about it stays, it only hides for our forms."""
    value = [{"binding_name": "#title_text"}, shown_if(False)]
    return {"modifications": [{"array_name": "bindings", "operation": "insert_back", "value": value}]}


def form(name, content):
    """One of our forms. The outer panel knows the title, the inner one is seen or not."""
    return {
        f"cyberente_{name}": {
            "type": "panel",
            "bindings": [{"binding_name": "#title_text"}],
            "controls": [
                {
                    f"window@server_form.cyberente_{name}_window": {
                        "bindings": [shown_if(True, f"cyberente_{name}")],
                    }
                }
            ],
        },
        # Built from plain controls, so a change to the dialogs of Minecraft does not reach it
        f"cyberente_{name}_window": {
            "type": "panel",
            "size": [225, 200],
            "layer": 2,
            "controls": [
                {
                    "background": {
                        "type": "image",
                        "texture": f"{TEXTURES}/window",
                        "size": ["100%", "100%"],
                        "layer": 1,
                    }
                },
                {
                    "title": {
                        "type": "label",
                        "text": "#title_text",
                        "color": TITLE_COLOR,
                        "size": ["default", 10],
                        "max_size": ["100% - 24px", 10],
                        "offset": [0, 9],
                        "anchor_from": "top_middle",
                        "anchor_to": "top_middle",
                        "layer": 4,
                        "bindings": [{"binding_name": "#title_text"}],
                    }
                },
                {
                    "content_panel": {
                        "type": "panel",
                        "size": ["100% - 16px", "100% - 31px"],
                        "offset": [0, 23],
                        "anchor_from": "top_middle",
                        "anchor_to": "top_middle",
                        "layer": 2,
                        "controls": [{f"content@{content}": {}}],
                    }
                },
            ],
        },
    }


def scrolling(content):
    return {
        "anchor_from": "top_left",
        "anchor_to": "top_left",
        "$show_background": False,
        "size": ["100%", "100%"],
        "$scrolling_content": content,
        "$scroll_size": [5, "100% - 4px"],
        "$scrolling_pane_size": ["100% - 4px", "100% - 2px"],
        "$scrolling_pane_offset": [2, 0],
        "$scroll_bar_right_padding_size": [0, 0],
    }


def look():
    return {
        "$default_button_texture": f"{TEXTURES}/button",
        "$hover_button_texture": f"{TEXTURES}/button_hover",
        "$pressed_button_texture": f"{TEXTURES}/button_pressed",
        "$default_text_color": TEXT_COLOR,
        "$hover_text_color": TEXT_COLOR,
        "$pressed_text_color": TEXT_COLOR,
        "$border_visible": False,
    }


def ui():
    picture = [
        {
            "binding_name": f"#form_button_{name}",
            "binding_name_override": f"#{name}",
            "binding_type": "collection",
            "binding_collection_name": "form_buttons",
        }
        for name in ("texture", "texture_file_system")
    ]
    return {
        "namespace": "server_form",
        "long_form": only_without_marker(),
        "custom_form": only_without_marker(),
        "main_screen_content": {
            "modifications": [
                {
                    "array_name": "controls",
                    "operation": "insert_back",
                    "value": [
                        {
                            "cyberente_form_factory": {
                                "type": "panel",
                                "factory": {
                                    "name": "server_form_factory",
                                    "control_ids": {
                                        "long_form": "@server_form.cyberente_long_form",
                                        "custom_form": "@server_form.cyberente_custom_form",
                                    },
                                },
                            }
                        }
                    ],
                }
            ]
        },
        **form("long_form", "server_form.cyberente_long_form_panel"),
        "cyberente_long_form_panel@common.scrolling_panel": scrolling("server_form.cyberente_long_form_content"),
        "cyberente_long_form_content": {
            "type": "stack_panel",
            "size": ["100% - 4px", "100%c"],
            "orientation": "vertical",
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "controls": [
                {
                    "text_panel": {
                        "type": "panel",
                        "size": ["100%", "100%c"],
                        "controls": [
                            {
                                "text": {
                                    "type": "label",
                                    "offset": [2, 2],
                                    "color": TEXT_COLOR,
                                    "size": ["100%", "default"],
                                    "anchor_from": "top_left",
                                    "anchor_to": "top_left",
                                    "text": "#form_text",
                                    "bindings": [{"binding_name": "#form_text"}],
                                }
                            }
                        ],
                    }
                },
                {"padding": {"type": "panel", "size": ["100%", 4]}},
                {
                    "buttons_panel": {
                        "type": "panel",
                        "size": ["100%", "100%c"],
                        "controls": [{"buttons@server_form.cyberente_buttons": {}}],
                    }
                },
            ],
        },
        "cyberente_buttons": {
            "type": "stack_panel",
            "size": ["100% - 4px", "100%c"],
            "offset": [2, 0],
            "orientation": "vertical",
            "anchor_from": "top_middle",
            "anchor_to": "top_middle",
            "factory": {
                "name": "buttons",
                "control_ids": {
                    "button": "server_form.cyberente_button",
                    "label": "@server_form.dynamic_label",
                    "header": "@server_form.dynamic_header",
                    "divider": "@settings_common.option_group_section_divider",
                },
            },
            "collection_name": "form_buttons",
            "bindings": [
                {
                    "binding_name": "#form_button_contents",
                    "binding_name_override": "#collection_length",
                }
            ],
        },
        "cyberente_button": {
            "type": "stack_panel",
            "size": ["100%", 26],
            "orientation": "horizontal",
            "controls": [
                {
                    "picture_panel": {
                        "type": "panel",
                        "size": [26, "100%"],
                        "bindings": [
                            {
                                "binding_type": "view",
                                "source_control_name": "picture",
                                "resolve_sibling_scope": True,
                                "source_property_name": "(not (#texture = ''))",
                                "target_property_name": "#visible",
                            }
                        ],
                        "controls": [
                            {
                                "picture": {
                                    "type": "image",
                                    "layer": 2,
                                    "size": [22, 22],
                                    "bindings": [
                                        *picture,
                                        {
                                            "binding_type": "view",
                                            "source_property_name": "(not ((#texture = '') or (#texture = 'loading')))",
                                            "target_property_name": "#visible",
                                        },
                                    ],
                                }
                            }
                        ],
                    }
                },
                {
                    "form_button@common_buttons.light_text_button": {
                        **look(),
                        "$pressed_button_name": "button.form_button_click",
                        "anchor_from": "top_left",
                        "anchor_to": "top_left",
                        "size": ["fill", 26],
                        "$button_text": "#form_button_text",
                        "$button_text_binding_type": "collection",
                        "$button_text_grid_collection_name": "form_buttons",
                        "$button_text_max_size": ["100%", 20],
                        "bindings": [
                            {
                                "binding_type": "collection_details",
                                "binding_collection_name": "form_buttons",
                            }
                        ],
                    }
                },
            ],
        },
        **form("custom_form", "server_form.cyberente_custom_form_panel"),
        "cyberente_custom_form_panel@common.scrolling_panel": scrolling("server_form.cyberente_custom_form_content"),
        "cyberente_custom_form_content": {
            "type": "stack_panel",
            "size": ["100% - 4px", "100%c"],
            "offset": [2, 0],
            "orientation": "vertical",
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "controls": [
                # Fields and sliders stay as in Minecraft
                {"generated_form@server_form.generated_contents": {}},
                {
                    "submit_button@common_buttons.light_text_button": {
                        **look(),
                        "$pressed_button_name": "button.submit_custom_form",
                        "anchor_from": "top_left",
                        "anchor_to": "top_left",
                        "size": ["100%", 26],
                        "$button_text": "#submit_text",
                        "$button_text_binding_type": "global",
                        "$button_binding_condition": "once",
                        "bindings": [
                            {
                                "binding_name": "#submit_button_visible",
                                "binding_name_override": "#visible",
                            }
                        ],
                    }
                },
            ],
        },
    }


# endregion


def files():
    """All generated files with their content; JSON as data, because Prettier formats it."""
    result = {"ui/server_form.json": ui()}
    pictures = {
        "window": window(),
        "button": button(ROW, KEY_LINE),
        "button_hover": button(ROW_HOVERED, TURQUOISE),
        "button_pressed": button(ROW_PRESSED, TURQUOISE),
    }
    for name, (rows, borders) in pictures.items():
        result[f"{TEXTURES}/{name}.png"] = png(rows)
        result[f"{TEXTURES}/{name}.json"] = {"nineslice_size": borders, "base_size": [len(rows[0]), len(rows)]}
    return result


def is_same(path, content):
    if not path.exists():
        return False
    if isinstance(content, bytes):
        return path.read_bytes() == content
    return json.loads(path.read_text("utf-8")) == content


def main():
    parser = argparse.ArgumentParser(description="Formulare auf Bedrock im eigenen Aussehen")
    parser.add_argument("--check", action="store_true", help="nur prüfen, nichts schreiben")
    check = parser.parse_args().check
    wrong = [name for name, content in files().items() if not is_same(PACK / name, content)]
    if check:
        for name in wrong:
            print(f"bedrock-forms/{name}: differs from scripts/generate_bedrock_forms.py")
        sys.exit(1 if wrong else 0)
    for name in wrong:
        content = files()[name]
        path = PACK / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(json.dumps(content, indent=4, ensure_ascii=False) + "\n", "utf-8")
        print(f"bedrock-forms/{name}")


if __name__ == "__main__":
    main()
