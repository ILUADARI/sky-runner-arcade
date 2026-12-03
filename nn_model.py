"""Архитектура нейросети для преследователя."""
import torch.nn as nn


class MLPPathfinder(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(100, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
            nn.ReLU(),
            nn.Linear(128, 8)
        )

    def forward(self, x):
        return self.net(x)