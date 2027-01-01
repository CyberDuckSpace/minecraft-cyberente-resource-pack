#!/usr/bin/env python3
"""
What a Bedrock client shows of a vehicle in a state that the plugin tells it: evaluates the Molang of the finished pack and
draws the lights over the vehicle. ``test_lights.py`` checks with it.

Run from the repo root: ``python3 -I scripts/bedrock_preview.py <file>``. Only the standard library.
"""

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_ships as ships  # noqa: E402
from bedrock_lights import BRAKES, DARK, DRIVEN, STEP  # noqa: E402
from car_render import cuboid, fill, read_png, render, rotate, subtract, write_png  # noqa: E402

LIGHTS = "Texture.light"
NIGHT, DAY = 0.3, 1.0
SKY = {NIGHT: (0x10, 0x15, 0x22), DAY: (0x8F, 0xB4, 0xD8)}
GROUND = (0x5C, 0x7A, 0x48)

# ---------------------------------------------------------------- Molang

TOKEN = re.compile(r"\s*(\d+(?:\.\d+)?|'[^']*'|[A-Za-z_][\w.]*(?:->[\w.]+)?|\?\?|&&|\|\||[<>=!]=|[-+*/()<>?:!,])")
FUNCTIONS = {
    "math.mod": math.fmod,
    "math.floor": math.floor,
    "math.ceil": math.ceil,
    "math.min": min,
    "math.max": max,
    "math.clamp": lambda value, low, high: min(max(value, low), high),
    "math.sin": lambda degrees: math.sin(math.radians(degrees)),
    "math.cos": lambda degrees: math.cos(math.radians(degrees)),
    "math.round": lambda value: math.floor(value + 0.5),
    "math.lerp": lambda start, end, part: start + (end - start) * part,
}
LEVELS = (
    {"||": lambda a, b: float(bool(a) or bool(b))},
    {"&&": lambda a, b: float(bool(a) and bool(b))},
    {"==": lambda a, b: float(a == b), "!=": lambda a, b: float(a != b)},
    {"<": lambda a, b: float(a < b), ">": lambda a, b: float(a > b), "<=": lambda a, b: float(a <= b), ">=": lambda a, b: float(a >= b)},
    {"+": lambda a, b: a + b, "-": lambda a, b: a - b},
    {"*": lambda a, b: a * b, "/": lambda a, b: a / b},
)


class Molang:
    """The part of Molang that this pack uses. A name that nobody has set is an error."""

    def __init__(self, text, names: dict) -> None:
        self.tokens = TOKEN.findall(str(text))
        self.names = names

    @staticmethod
    def value(text, names: dict):
        if isinstance(text, (int, float)):
            return float(text)
        parser = Molang(text, names)
        result = parser.choice()
        if parser.tokens:
            raise ValueError(f"Not understood: {text}, from {parser.tokens}")
        return result

    def take(self, *expected) -> str:
        if self.tokens and (not expected or self.tokens[0] in expected):
            return self.tokens.pop(0)
        return ""

    def choice(self):
        condition = self.binary(0)
        if not self.take("?"):
            return condition
        first = self.choice()
        self.take(":")
        second = self.choice()
        return first if condition else second

    def binary(self, level: int):
        if level == len(LEVELS):
            return self.single()
        left = self.binary(level + 1)
        while operator := self.take(*LEVELS[level]):
            left = LEVELS[level][operator](left, self.binary(level + 1))
        return left

    def single(self):
        token = self.take()
        if token == "!":
            return float(not self.single())
        if token == "-":
            return -self.single()
        if token == "(":
            inner = self.choice()
            self.take(")")
            return inner
        if token[0].isdigit():
            return float(token)
        if token[0] == "'":
            return token
        if self.take("??"):
            other = self.single()
            return self.names.get(token, other)
        if self.tokens and self.tokens[0] == "(":
            function = FUNCTIONS.get(token) or self.names[token]
            self.take("(")
            values = [self.choice()]
            while self.take(","):
                values.append(self.choice())
            self.take(")")
            return float(function(*values))
        return self.names[token]


# ---------------------------------------------------------------- Client


class Look:
    """One vehicle on the head of its armor stand."""

    def __init__(self, name: str, state: int = 0, speed: float = 0, time: float = 0.4, skin_id: float = None) -> None:
        """
        :param state: sum of DRIVEN, DARK and BRAKES
        :param speed: blocks per second
        :param skin_id: the raw number from Geyser instead of the state
        """
        self.name = name
        self.description = ships.read(f"bedrock/attachables/cyberente.{name}.json")["minecraft:attachable"]["description"]
        self.names = {
            "c.item_slot": "'head'",
            "c.is_first_person": 0.0,
            "q.skin_id": (state * STEP + STEP // 2 if state else 0) if skin_id is None else skin_id,
            "q.ground_speed": speed,
            "q.vertical_speed": 0.0,
            "q.anim_time": time,
        }
        for line in self.description["scripts"]["pre_animation"]:
            variable, expression = line.removesuffix(";").split(" = ", 1)
            self.names[variable] = Molang.value(expression, self.names)

    def value(self, text):
        return Molang.value(text, self.names)

    def visible(self, texture: str = LIGHTS) -> set:
        """The bones that are drawn with this texture."""
        controllers = {}
        for path in (ROOT / "bedrock/render_controllers").glob("*.json"):
            controllers.update(json.loads(path.read_text(encoding="utf-8"))["render_controllers"])
        everything = {bone["name"] for bone in self.bones()}
        result = set()
        for controller in (controllers[name] for name in self.description["render_controllers"]):
            if controller["textures"] != [texture]:
                continue
            shown = set()
            for rule in controller["part_visibility"]:
                for bone, condition in rule.items():
                    names = everything if bone == "*" else {bone}
                    shown = shown | names if condition is True or condition and self.value(condition) else shown - names
            result |= shown
        return result

    def bones(self) -> list:
        model = self.description["geometry"]["default"].removeprefix("geometry.")
        return ships.read(f"bedrock/models/entity/geometry.{model}.geo.json")["minecraft:geometry"][0]["bones"]

    def animated(self, bone: str) -> dict:
        """Position and scale of a bone in the animations that run."""
        result = {"position": [0, 0, 0], "scale": [1, 1, 1]}
        everything = {}
        for path in (ROOT / "bedrock/animations").glob("*.json"):
            everything.update(json.loads(path.read_text(encoding="utf-8"))["animations"])
        for entry in self.description["scripts"]["animate"]:
            for short, condition in entry.items():
                if self.value(condition):
                    result.update(everything[self.description["animations"][short]]["bones"].get(bone, {}))
        scale = result["scale"]
        return {
            "position": [self.value(value) for value in result["position"]],
            "scale": [self.value(value) for value in (scale if isinstance(scale, list) else [scale] * 3)],
        }

    def light_quads(self) -> list:
        """(corners, UVs, texture) of all visible lights in the space of the preview."""
        image = read_png(ROOT / f"bedrock/{self.description['textures']['light']}.png")
        shown, quads = self.visible(), []
        for bone in self.bones():
            if bone["name"] not in shown:
                continue
            motion, pivot = self.animated(bone["name"]), bone["pivot"]
            turn = bone.get("rotation", [0, 0, 0])[0]
            geometry = ships.read(f"bedrock/models/entity/{self.geometry_file()}")["minecraft:geometry"][0]["description"]
            for cube in bone["cubes"]:
                for corners, uvs, texture in self.cube_quads(cube, image, len(image[0]) / geometry["texture_width"], len(image) / geometry["texture_height"]):
                    moved = []
                    for corner in corners:
                        # Back to the space of the file, where x is mirrored
                        point = [-corner[0] * 16, corner[1] * 16, corner[2] * 16]
                        point = [pivot[i] + (point[i] - pivot[i]) * motion["scale"][i] for i in range(3)]
                        point = rotate(point, pivot, 0, -turn)
                        point = [point[i] + motion["position"][i] for i in range(3)]
                        moved.append((-point[0] / 16, point[1] / 16, point[2] / 16))
                    quads.append((moved, uvs, texture))
        return quads

    def geometry_file(self) -> str:
        return f"{self.description['geometry']['default']}.geo.json"

    @staticmethod
    def cube_quads(cube: dict, image: list, across: float, along: float) -> list:
        (x, y, z), size = cube["origin"], cube["size"]
        faces = {}
        for side, uv in cube["uv"].items():
            (u, v), (du, dv) = uv["uv"], uv["uv_size"]
            # Lying pictures count from the other end than in Java
            corners = (u + du, v + dv, u, v) if side in ("up", "down") else (u, v, u + du, v + dv)
            faces[side] = ships.cut(image, *(value * (across, along)[i % 2] for i, value in enumerate(corners)))
        pivot, turns = cube.get("pivot", [0, 0, 0]), [-c if axis < 2 else c for axis, c in enumerate(cube.get("rotation", [0, 0, 0]))]
        axis = next((i for i, turn in enumerate(turns) if turn), 0)
        low = (-(x + size[0]) / 16, y / 16, z / 16)
        high = tuple(low[i] + size[i] / 16 for i in range(3))
        return cuboid(low, high, faces, (-pivot[0] / 16, pivot[1] / 16, pivot[2] / 16), axis, turns[axis])


# ---------------------------------------------------------------- Drawing


def solid_quads(look: Look) -> list:
    if "geometry.cyberente.car" not in look.description["geometry"]["default"]:
        return ships.bedrock_quads(look.name)
    from car_render import bedrock_quads

    color = look.description["textures"]["default"].rsplit("/car_", 1)[1]
    return bedrock_quads(look.description["geometry"]["default"].removeprefix("geometry.cyberente."), color)


def draw(look: Look, brightness: float, yaw: float, pitch: float, scale: float, center: tuple, width: int, height: int) -> list:
    """The vehicle on a meadow, darker at night. The lights are added, clouds are drawn over it."""

    def on_screen(corners) -> list:
        view = [rotate(rotate(subtract(p, center), (0, 0, 0), 1, yaw), (0, 0, 0), 0, pitch) for p in corners]
        return [(width / 2 + p[0] * scale, height / 2 - p[1] * scale, p[2]) for p in view]

    def layer() -> list:
        return [[(0, 0, 0, 0)] * width for _ in range(height)]

    ground = [[(*GROUND, 255)] * 2] * 2
    meadow = [(((-9, 0, z), (9, 0, z), (9, 0, z + 1), (-9, 0, z + 1)), ((0, 0), (1, 0), (1, 1), (0, 1)), ground) for z in range(-16, 7)]
    solid = meadow + solid_quads(look)
    depth, unused = [[-1e9] * width for _ in range(height)], layer()
    for corners, uvs, texture in solid:
        if texture[0][0][3] in (0, 255):
            fill((on_screen(corners), uvs, texture, 1.0), unused, depth, width, height, True)
    picture = render(solid, width, height, scale, yaw, pitch, center)
    rows = [[tuple(c * brightness for c in px[:3]) if px[3] else SKY[brightness] for px in row] for row in picture]
    for corners, uvs, texture in look.light_quads():
        light = layer()
        fill((on_screen(corners), uvs, texture, 1.0), light, depth, width, height, False)
        # Clouds are gray and as dark as the world, lights have a color
        is_cloud = max(texture[0][0][:3]) == min(texture[0][0][:3])
        for row, line in zip(rows, light):
            for x, (*color, opacity) in enumerate(line):
                if opacity:
                    # ``fill`` has already multiplied the color with the opacity
                    under, own = (1 - opacity / 255, brightness) if is_cloud else (1, 1)
                    row[x] = tuple(min(255, old * under + new * own) for old, new in zip(row[x], color))
    return [[(*px, 255) for px in row] for row in rows]


FRONT, REAR = (130, 20), (-40, 18)


def sheet(rows: list) -> list:
    result = []
    for row in rows:
        images = [draw(*picture) for picture in row]
        result += [[px for image in images for px in image[y]] for y in range(len(images[0]))]
    return result


def main(target: Path) -> None:
    size = (420, 300)

    def car(name: str, state: int, brightness: float, view: tuple) -> tuple:
        center = (0, 0.6, -2.5) if view is FRONT else (0, 0.7, 0.6)
        return (Look(name, state), brightness, *view, 34 if view is FRONT else 70, center, *size)

    def states(name: str) -> list:
        return [
            car(name, 0, NIGHT, FRONT),
            car(name, DRIVEN | DARK, NIGHT, FRONT),
            car(name, DRIVEN | DARK, NIGHT, REAR),
            car(name, DRIVEN | DARK | BRAKES, NIGHT, REAR),
            car(name, DRIVEN | BRAKES, DAY, REAR),
        ]

    def ship(name: str, state: int, speed: float) -> tuple:
        return (Look(name, state, speed), NIGHT, -40, 18, 40, (0, 1.2, 1.5), *size)

    ship_states = [ship("ship_scout_blue", *of) for of in ((0, 0), (DRIVEN, 0), (DRIVEN, 30))]
    ship_states += [ship("ship_freighter_orange", *of) for of in ((0, 0), (DRIVEN, 0))]
    cars = ("car_red", "car_sports_yellow", "car_rover_white", "car_battle_gray", "car_motorboat_blue")
    write_png(target, sheet([*(states(name) for name in cars), ship_states]))
    print(f"{target}: parked, driven in the dark from the front and behind, braking at night and by day; ships parked, hovering, flying")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
