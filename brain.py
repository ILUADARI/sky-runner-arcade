"""Мозг преследователя (поиск пути и нейросеть)."""
import math
import os
import time
import torch
import numpy as np
from game import config
from game.astar import find_path
from game.nn_model import MLPPathfinder

DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]


class ChaserBrain:
    def __init__(self, use_nn=False):
        self.use_nn = use_nn
        self.nn_model = None

        self.stats_time = 0.0
        self.stats_calls = 0
        self.stats_path_len = 0

        self.nn_debug_patch = None
        self.nn_predicted_action = None

        if self.use_nn:
            self._load_nn()

    def _load_nn(self):
        try:
            self.nn_model = MLPPathfinder()
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            path = os.path.join(base, "models", "mlp_pathfinder.pth")
            self.nn_model.load_state_dict(torch.load(path, map_location="cpu"))
            self.nn_model.eval()
        except Exception as e:
            print(f"[Ошибка] Нейросеть не загружена: {e}")
            self.use_nn = False

    def think(self, chaser_x, chaser_y, target_x, target_y, world):
        """Возвращает новый список пути для робота."""
        T = config.TILE
        cx, cy = int(chaser_x // T), int(chaser_y // T)
        target_cell = (int(target_x // T), int(target_y // T))

        if self.use_nn and self.nn_model is not None:
            return self._repath_nn(world, cx, cy, target_cell)
        else:
            return self._repath(world, cx, cy, target_cell)

    def _repath_nn(self, world, cx, cy, target_cell):
        t0 = time.perf_counter()
        patch = np.zeros((2, 7, 7), dtype=np.float32)

        for dy in range(-3, 4):
            for dx in range(-3, 4):
                x, y = cx + dx, cy + dy
                if world.is_solid(x, y) or y < config.LAVA_ROW: patch[0, dy + 3, dx + 3] = 1.0
                if (x, y) == target_cell: patch[1, dy + 3, dx + 3] = 1.0

        dx_goal = max(-10, min(10, target_cell[0] - cx)) / 10.0
        dy_goal = max(-10, min(10, target_cell[1] - cy)) / 10.0
        inp = np.concatenate([patch.flatten(), [dx_goal, dy_goal]])
        tensor_in = torch.tensor(inp, dtype=torch.float32).unsqueeze(0)

        with torch.no_grad():
            logits = self.nn_model(tensor_in)
            action_idx = torch.argmax(logits, dim=1).item()

        self.nn_debug_patch = patch
        self.nn_predicted_action = action_idx

        dx, dy = DIRS[action_idx]
        next_cell = (cx + dx, cy + dy)

        if world.is_solid(next_cell[0], next_cell[1]):
            return self._repath(world, cx, cy, target_cell)
        else:
            t1 = time.perf_counter()
            self.stats_time += (t1 - t0)
            self.stats_calls += 1
            self.stats_path_len += 2
            return [(cx, cy), next_cell]

    def _repath(self, world, cx, cy, target_cell):
        t0 = time.perf_counter()
        T = config.TILE
        path = find_path(world, (cx, cy), target_cell, max_nodes=8000)
        t1 = time.perf_counter()

        if path and len(path) > 1:
            self.stats_time += (t1 - t0)
            self.stats_calls += 1
            self.stats_path_len += len(path)

            smoothed = [path[0]]
            curr = 0
            while curr < len(path) - 1:
                furthest = curr + 1
                for i in range(curr + 2, len(path)):
                    x0, y0 = path[curr][0] * T + T / 2, path[curr][1] * T + T / 2
                    x1, y1 = path[i][0] * T + T / 2, path[i][1] * T + T / 2
                    steps = int(math.hypot(x1 - x0, y1 - y0) / (T / 4))
                    clear = True
                    for s in range(1, max(1, steps)):
                        t = s / steps
                        if world.is_solid(int((x0 + (x1 - x0) * t) // T), int((y0 + (y1 - y0) * t) // T)):
                            clear = False
                            break
                    if clear:
                        furthest = i
                    else:
                        break
                smoothed.append(path[furthest])
                curr = furthest
            return smoothed
        return []