"""A* — простой поиск пути."""
import heapq
from game import config


def _heuristic(a, b):
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    # Octile — точная нижняя граница для 8-связного грида с диагональю 1.4142
    return (dx + dy) + (1.4142 - 2.0) * min(dx, dy)


def _is_walkable(world, col, row):
    if row < config.LAVA_ROW + 1:
        return False
    return not world.is_solid(col, row)


def find_path(world, start, goal, max_nodes=8000):
    if start == goal:
        return [start]
    if not _is_walkable(world, goal[0], goal[1]):
        goal = _find_nearest(world, goal)
        if goal is None:
            return None
    open_heap = []
    heapq.heappush(open_heap, (0, start))
    came_from = {}
    g_score = {start: 0}
    visited = 0
    while open_heap and visited < max_nodes:
        _, current = heapq.heappop(open_heap)
        visited += 1
        if current == goal:
            return _reconstruct(came_from, current)
        cx, cy = current
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                       (1, 1), (-1, 1), (1, -1), (-1, -1)):
            nx, ny = cx + dx, cy + dy
            if not _is_walkable(world, nx, ny):
                continue
            if dx != 0 and dy != 0:
                if (not _is_walkable(world, cx + dx, cy)
                        or not _is_walkable(world, cx, cy + dy)):
                    continue
            step = 1.4 if (dx != 0 and dy != 0) else 1.0
            tent = g_score[current] + step
            nb = (nx, ny)
            if nb not in g_score or tent < g_score[nb]:
                g_score[nb] = tent
                f = tent + _heuristic(nb, goal)
                heapq.heappush(open_heap, (f, nb))
                came_from[nb] = current
    return None


def _reconstruct(came_from, current):
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


def _find_nearest(world, cell, radius=8):
    cx, cy = cell
    for r in range(1, radius + 1):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if abs(dx) != r and abs(dy) != r:
                    continue
                nx, ny = cx + dx, cy + dy
                if _is_walkable(world, nx, ny):
                    return (nx, ny)
    return None