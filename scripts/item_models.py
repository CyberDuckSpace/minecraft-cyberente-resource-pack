"""Reads item definitions and models of the pack as a Java client does: which models does it take at this moment?"""

import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "java/assets"


@dataclass(frozen=True)
class Moment:
    """
    What a client knows about a device in a hand.

    :param cooldown: what is left of it, 1 to 0; only known of the own ones
    :param keys: buttons that are down
    :param is_own: in the hand of who plays on this client
    :param number: the first one in ``custom_model_data``
    :param damage: 0 to 1, the bar below the item
    :param is_aimed: held in both hands, see two_hands.py
    """

    tick: int = 0
    cooldown: float = 0
    keys: frozenset = field(default_factory=frozenset)
    is_own: bool = True
    number: float = 0
    damage: float = 0
    is_aimed: bool = False


@cache
def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def path_of(identifier: str, folder: str, ending: str) -> Path:
    namespace, path = identifier.split(":")
    return ASSETS / namespace / folder / f"{path}{ending}"


@cache
def model(identifier: str) -> dict:
    """With what it takes from its parent."""
    own = read(path_of(identifier, "models", ".json"))
    if own.get("parent", "minecraft:").startswith("minecraft:"):
        return own
    parent = model(own["parent"])
    return {**parent, **own, **{key: {**parent.get(key, {}), **own.get(key, {})} for key in ("textures", "display")}}


def shown(item: str, name: str, view: str, moment: Moment) -> list:
    """
    The names of the models.

    :param item: of the game, like ``breeze_rod``
    :param name: the first text in ``custom_model_data``
    :param view: display context, like ``firstperson_righthand``
    """
    return taken(read(ASSETS / f"minecraft/items/{item}.json")["model"], name, view, moment)


def taken(node: dict, name: str, view: str, moment: Moment) -> list:
    kind, of = node["type"].removeprefix("minecraft:"), node.get("property", "").removeprefix("minecraft:")
    if kind == "model":
        return [node["model"]]
    if kind == "composite":
        return [found for child in node["models"] for found in taken(child, name, view, moment)]
    if kind == "select":
        charge = "arrow" if moment.is_aimed else "none"
        value = {"custom_model_data": name, "display_context": view, "charge_type": charge}[of]
        found = [case["model"] for case in node["cases"] if case["when"] == value]
        return taken(found[0] if found else node["fallback"], name, view, moment)
    if kind == "condition":
        is_met = moment.is_own if of == "view_entity" else node["keybind"] in moment.keys
        return taken(node["on_true" if is_met else "on_false"], name, view, moment)
    if kind == "range_dispatch":
        value = {"cooldown": moment.cooldown, "custom_model_data": moment.number, "damage": moment.damage}[of]
        reached = [entry for entry in node["entries"] if entry["threshold"] <= value]
        found = max(reached, key=lambda entry: entry["threshold"])["model"] if reached else node["fallback"]
        return taken(found, name, view, moment)
    raise ValueError(f"Not known here: {kind}")
