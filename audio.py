"""Звук и музыка: одно место для всей игры.

Использование из любого файла:
    from game import audio
    audio.play("jump")            # короткий эффект
    audio.play_music("game")      # музыка по кругу (переключает с предыдущей)

Если файла нет или он не загрузился, игра НЕ падает: звук просто пропускается
(в консоли будет подсказка). Имена файлов задаются в config.py БЕЗ расширения,
ищутся в game/sounds/ (или sounds/ в корне) как .wav, затем .mp3, затем .ogg.
Совет: эффекты делай .wav, музыку .wav или .mp3. Для .ogg на Windows нужен FFmpeg.
"""
import os
import time
import arcade
from game import config

_sfx = {}            # имя -> Sound
_music_cache = {}    # имя -> Sound (музыку грузим лениво и один раз)
_music_player = None
_music_name = None
_ready = False
_muted = not getattr(config, "SOUND_ENABLED", True)
_ducked = False      # «приглушить музыку» (например, после смерти)
_warned = set()


def _find(stem):
    base_game = os.path.dirname(os.path.abspath(__file__))
    base_root = os.path.dirname(base_game)
    for ext in (".wav", ".mp3", ".ogg"):
        for base in (base_root, base_game):
            p = os.path.join(base, config.SOUNDS_DIR, stem + ext)
            if os.path.exists(p):
                return p
    return None


def _load(stem):
    path = _find(stem)
    if path is None:
        if stem not in _warned:
            _warned.add(stem)
            print(f"[ЗВУК] файл «{stem}» не найден в папке {config.SOUNDS_DIR}/ - этот звук будет пропущен")
        return None
    try:
        t0 = time.perf_counter()
        snd = arcade.load_sound(path)        # не streaming: иначе нельзя зациклить
        dt = time.perf_counter() - t0
        if dt > 0.3:                         # долгая загрузка = подвисание окна, если она посреди игры
            print(f"[ЗВУК] {os.path.basename(path)} загружен за {dt:.1f} с")
        return snd
    except Exception as e:
        print(f"[ЗВУК] не удалось загрузить {os.path.basename(path)}: {e}")
        return None


def init():
    """Загружает все короткие эффекты (один раз)."""
    global _ready
    if _ready:
        return
    _ready = True
    for name, stem in config.SOUND_FILES.items():
        s = _load(stem)
        if s is not None:
            _sfx[name] = s


def preload():
    """Заранее загрузить ВСЕ эффекты и ВСЮ музыку (вызывается один раз при запуске).

    Зачем: декодирование большого mp3 занимает секунды и блокирует окно. Если оно
    происходит в момент перехода меню -> игра, звук в этот момент «заедает» и
    повторяет кусок (громкие зацикленные звуки). Теперь тяжёлая работа делается
    до появления меню, а при переходах музыка берётся уже готовой из памяти."""
    init()
    for name, stem in config.MUSIC_FILES.items():
        if name not in _music_cache:
            snd = _load(stem)
            if snd is not None:
                _music_cache[name] = snd


def has(name):
    init()
    return name in _sfx


def play(name, volume=1.0, speed=1.0, fallback=None):
    """Проиграть эффект. fallback - запасное имя, если такого звука нет."""
    if _muted:
        return
    init()
    snd = _sfx.get(name) or (_sfx.get(fallback) if fallback else None)
    if snd is None:
        return
    try:
        arcade.play_sound(snd, volume=volume * config.SFX_VOLUME, speed=speed)
    except Exception as e:
        print(f"[ЗВУК] ошибка воспроизведения «{name}»: {e}")


def _music_volume():
    if _muted:
        return 0.0
    return config.MUSIC_VOLUME * (0.3 if _ducked else 1.0)


def play_music(name):
    """Запустить музыку по кругу. Если уже играет эта же, ничего не делает."""
    global _music_player, _music_name, _ducked
    init()
    if name == _music_name and _music_player is not None:
        return
    prev = _music_name
    stop_music()
    _ducked = False                          # новый трек всегда начинается с нормальной громкости
    stem = config.MUSIC_FILES.get(name)
    if not stem:
        print(f"[ЗВУК] для музыки «{name}» не задан файл в config.MUSIC_FILES")
        return
    snd = _music_cache.get(name)
    if snd is None:
        snd = _load(stem)
        if snd is None:
            return
        _music_cache[name] = snd
    try:
        _music_player = arcade.play_sound(snd, volume=_music_volume(), loop=True)
        _music_name = name
        path = _find(stem)
        print(f"[ЗВУК] музыка: {prev} -> {name}  (файл {os.path.basename(path) if path else stem})")
    except Exception as e:
        print(f"[ЗВУК] ошибка запуска музыки «{name}»: {e}")


def stop_music():
    global _music_player, _music_name
    if _music_player is not None:
        try:
            arcade.stop_sound(_music_player)
        except Exception as e:
            print(f"[ЗВУК] не удалось остановить музыку: {e}")
    _music_player = None
    _music_name = None


def _apply_music_volume():
    if _music_player is not None:
        try:
            _music_player.volume = _music_volume()
        except Exception:
            pass


def set_ducked(flag):
    """True - приглушить музыку (после смерти), False - вернуть."""
    global _ducked
    _ducked = bool(flag)
    _apply_music_volume()


def toggle_mute():
    """Клавиша M: выключить/включить весь звук. Возвращает True, если теперь тихо."""
    global _muted
    _muted = not _muted
    _apply_music_volume()
    print("[ЗВУК] выключен" if _muted else "[ЗВУК] включён")
    return _muted
