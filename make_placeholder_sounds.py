"""Создаёт ВРЕМЕННЫЕ звуки и музыку в game/sounds/, чтобы проверить, что всё подключено.
Запуск из корня проекта:  python make_placeholder_sounds.py
Потом замени файлы своими с теми же именами (скрипт больше не запускай: он перезапишет).
Нужен numpy (он у тебя уже стоит для нейросетей)."""
import os
import wave
import numpy as np

OUT = os.path.join("game", "sounds")
os.makedirs(OUT, exist_ok=True)
SR = 44100


def save(name, data, peak=0.8):
    data = np.asarray(data, dtype=np.float64)
    m = np.max(np.abs(data)) or 1.0
    data = data / m
    f = min(len(data), int(SR * 0.008))          # короткое затухание в конце: без щелчка
    data[-f:] *= np.linspace(1, 0, f)
    pcm = (data * peak * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def t_(sec):
    return np.arange(int(SR * sec)) / SR


def env(n, attack=0.005, decay=6.0):
    t = np.arange(n) / SR
    return np.minimum(1.0, t / attack) * np.exp(-decay * t)


def sine(f, t): return np.sin(2 * np.pi * f * t)
def square(f, t): return np.sign(np.sin(2 * np.pi * f * t))
def tri(f, t): return 2 * np.abs(2 * ((f * t) % 1) - 1) - 1
def saw(f, t): return 2 * ((f * t) % 1) - 1


def chirp(f0, f1, sec, wave_fn=sine, decay=8.0):
    t = t_(sec)
    f = f0 + (f1 - f0) * t / sec
    phase = 2 * np.pi * np.cumsum(f) / SR
    base = {sine: np.sin, square: lambda p: np.sign(np.sin(p)), saw: lambda p: 2 * ((p / (2 * np.pi)) % 1) - 1}[wave_fn](phase)
    return base * env(len(t), decay=decay)


def midi(n): return 440.0 * 2 ** ((n - 69) / 12)


def note(m, sec, wave_fn=square, decay=5.0):
    t = t_(sec)
    return wave_fn(midi(m), t) * env(len(t), decay=decay)


def seq(notes, step, wave_fn=square, decay=7.0):
    out = np.zeros(int(SR * step * len(notes)) + SR // 2)
    for i, m in enumerate(notes):
        s = note(m, step * 1.4, wave_fn, decay)
        a = int(SR * step * i)
        out[a:a + len(s)] += s[:len(out) - a]
    return out[:int(SR * (step * len(notes) + 0.25))]


# ---------- эффекты ----------
save("jump", chirp(280, 720, 0.16, square, 9))
rng = np.random.RandomState(0)
n = rng.uniform(-1, 1, int(SR * 0.20))
k = np.convolve(n, np.ones(8) / 8, mode="same")
save("dash", k * env(len(k), 0.01, 14))
save("rope", note(78, 0.07, square, 30) + note(86, 0.07, square, 30) * 0.7)
save("shoot", chirp(1000, 180, 0.2, square, 10))
save("death", chirp(420, 55, 0.7, saw, 4))
save("shield", seq([72, 76, 79, 84], 0.09, tri, 5))
save("alert", np.concatenate([note(69, 0.14, square, 6), note(62, 0.20, square, 6)]))
save("move", note(81, 0.05, square, 40))
save("select", chirp(600, 1000, 0.1, square, 12))
save("buy", np.concatenate([note(83, 0.07, square, 12), note(88, 0.22, square, 6)]))
save("record", seq([72, 76, 79, 84, 79, 84, 88], 0.1, square, 5))
save("error", chirp(160, 110, 0.22, saw, 8))

# ---------- музыка (зацикливается без щелчка: длина = целое число тактов) ----------
CHORDS = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]   # Am F C G


def music(bpm, bars_per_chord, lead_octave, hard):
    beat = 60.0 / bpm
    step = beat / 2                      # восьмые
    steps_per_chord = int(4 * bars_per_chord * 2)
    total = len(CHORDS) * steps_per_chord
    out = np.zeros(int(SR * step * total) + SR)
    for ci, ch in enumerate(CHORDS):
        for s in range(steps_per_chord):
            idx = ci * steps_per_chord + s
            a = int(SR * step * idx)
            bass = ch[0] - 12
            if hard or s % 2 == 0:
                x = note(bass, step * 0.95, square if hard else tri, 4) * (0.55 if hard else 0.8)
                out[a:a + len(x)] += x
            arp = ch[(s * (2 if hard else 1)) % 3] + 12 * lead_octave
            x = note(arp, step * 1.5, tri if not hard else square, 5 if hard else 3) * (0.22 if hard else 0.35)
            out[a:a + len(x)] += x
    out = out[:int(SR * step * total)]
    fade = int(SR * 0.01)                # микро-затухание на стыке петли
    out[-fade:] *= np.linspace(1, 0, fade)
    out[:fade] *= np.linspace(0, 1, fade)
    return out


save("music_menu", music(84, 1, 1, False), 0.6)
save("music_game", music(150, 2, 1, True), 0.5)
print("Готово: звуки и музыка созданы в", OUT)
