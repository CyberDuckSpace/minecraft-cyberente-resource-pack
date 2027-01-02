"""
Guns are held like a loaded crossbow: both arms to the front, the gun points where the player looks. Java only does that for a
crossbow with an arrow in it, so CyberEnte-Space gives the guns in a hand that body (``minecraft:charge_type`` = ``arrow``).

The game then also turns the arm and, in the own view, moves the item to the middle. Here this is undone, so the gun itself is
where it was before: in the own view exactly, in third person in the hand of the lifted arm and straight to the front.
"""

import math

# AnimationUtils.animateCrossbowHold and the arm of somebody who holds any other item (degrees)
ARM = (-90 + math.degrees(0.1), math.degrees(-0.3), 0)
USUAL_ARM = (-18, 0, 0)
# ItemInHandLayer: from the arm to the item
TO_ITEM = ((0, -90), (1, 180))

# FirstPersonHandsAndItemsRenderer: what it does to a loaded crossbow (pixels, degrees)
ASIDE = -0.641864 * 16
TURNED = 10

# So the grip lies in the fist of the lifted arm (pixels, as in the display of a model)
FIST = (0, -0.6, -1.2)


def turn(axis: int, degrees: float) -> list:
    a, b = [(1, 2), (2, 0), (0, 1)][axis]
    matrix = [[float(row == column) for column in range(3)] for row in range(3)]
    matrix[a][a] = matrix[b][b] = math.cos(math.radians(degrees))
    matrix[b][a] = math.sin(math.radians(degrees))
    matrix[a][b] = -matrix[b][a]
    return matrix


def times(*matrices) -> list:
    result, *rest = matrices
    for other in rest:
        result = [[sum(result[i][k] * other[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return result


def back(matrix: list) -> list:
    """The opposite of a turn."""
    return [list(row) for row in zip(*matrix)]


def at(matrix: list, point) -> list:
    return [sum(matrix[i][k] * point[k] for k in range(3)) for i in range(3)]


def of_display(rotation) -> list:
    """The turn of a model with these angles: around X, then Y, then Z."""
    return times(*(turn(axis, rotation[axis]) for axis in range(3)))


def angles(matrix: list) -> list:
    """The other way round."""
    y = math.asin(max(-1, min(1, matrix[0][2])))
    x = math.atan2(-matrix[1][2], matrix[2][2])
    z = math.atan2(-matrix[0][1], matrix[0][0])
    return [math.degrees(angle) for angle in (x, y, z)]


def arm(rotation) -> list:
    """From the shoulder to the item in the hand: a part of a model turns around Z, Y and X."""
    turned = times(*(turn(axis, rotation[axis]) for axis in (2, 1, 0)))
    return times(turned, *(turn(axis, degrees) for axis, degrees in TO_ITEM))


def held(view: str, display: dict) -> dict:
    """
    :param view: of the right hand, the game mirrors it for the left one
    :param display: how any other item would be held
    """
    if view.startswith("first"):
        undo = back(turn(1, TURNED))
        place = at(undo, [display["translation"][0] - ASIDE, *display["translation"][1:]])
    else:
        undo = times(back(arm(ARM)), arm(USUAL_ARM))
        place = [value + more for value, more in zip(at(undo, display["translation"]), FIST)]
    rotation = angles(times(undo, of_display(display["rotation"])))
    return {
        **display,
        "rotation": [round(value, 3) + 0.0 for value in rotation],
        "translation": [round(value, 4) + 0.0 for value in place],
    }
