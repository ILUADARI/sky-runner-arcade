"""Модуль сохранения и загрузки данных."""
import os

def _get_path(filename):
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

def load_highscore():
    try:
        with open(_get_path("highscore.txt"), "r") as f: return int(f.read().strip())
    except: return 0

def save_highscore(score):
    with open(_get_path("highscore.txt"), "w") as f: f.write(str(score))

def load_coins():
    try:
        with open(_get_path("coins.txt"), "r") as f: return int(f.read().strip())
    except: return 0

def save_coins(coins):
    with open(_get_path("coins.txt"), "w") as f: f.write(str(coins))

def load_shields():
    try:
        with open(_get_path("shields.txt"), "r") as f: return int(f.read().strip())
    except: return 0

def save_shields(shields):
    with open(_get_path("shields.txt"), "w") as f: f.write(str(shields))