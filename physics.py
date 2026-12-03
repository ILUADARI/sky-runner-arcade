"""AABB-физика."""
from game import config


class Body:
    def __init__(self, x, y, w, h):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = False

    @property
    def left(self):   return self.x - self.w / 2
    @property
    def right(self):  return self.x + self.w / 2
    @property
    def bottom(self): return self.y - self.h / 2
    @property
    def top(self):    return self.y + self.h / 2


def solids_in_rect(world, left, bottom, right, top):
    T = config.TILE
    col_min = int(left // T) - 1
    col_max = int(right // T) + 1
    row_min = int(bottom // T) - 1
    row_max = int(top // T) + 1

    result = []
    for row in range(row_min, row_max + 1):
        for col in range(col_min, col_max + 1):
            if world.is_solid(col, row):
                result.append((col * T, row * T,
                               (col + 1) * T, (row + 1) * T))
    return result


def overlaps(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2]
                or a[3] <= b[1] or a[1] >= b[3])


def wall_ahead(world, left, bottom, right, top):
    T = config.TILE
    mid_y = (bottom + top) / 2
    row = int(mid_y // T)

    col = int((left - 3) // T)
    if world.is_solid(col, row):
        return "left"

    col = int((right + 3) // T)
    if world.is_solid(col, row):
        return "right"

    return None