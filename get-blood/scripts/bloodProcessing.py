# Обработка записей давления (п5.5).
# Для записей rest и fitness скрипт находит 5 чисел:
#   1) систолическое давление, 2) диастолическое давление, 3) пульс,
#   4) индекс жёсткости сосудов S_i, 5) индекс отражения пульсовой волны R_i
# и строит графики в папке ../plots.
#
# Перед запуском:
#   - выполнить bloodCalibration.py (он создаёт ../data/calibration.txt);
#   - вписать рост испытуемого HEIGHT ниже.
#
# Запуск из папки scripts:
#   python3 bloodProcessing.py
import os
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
from bloodFunctions import read

HEIGHT = 1.80        # рост испытуемого, м  <-- ВПИШИТЕ СВОЙ
DATA = "../data/"
PLOTS = "../plots/"

os.makedirs(PLOTS, exist_ok=True)

# коэффициенты калибровки P = k*N + b из bloodCalibration.py
with open(DATA + "calibration.txt") as f:
    k, b = [float(x) for x in f.read().split()]


def smooth(x, window):
    # скользящее среднее: каждая точка = среднее по окну из window отсчётов
    return np.convolve(x, np.ones(window) / window, mode="same")


def median7(x):
    # медиана по 7 соседним точкам: убирает одиночные выбросы
    result = []
    for i in range(len(x)):
        result.append(np.median(x[max(0, i - 3):i + 4]))
    return np.array(result)


def process(name):
    print("\n=====", name, "=====")

    # ---------- 1. Давление в манжете ----------
    samples, duration, count = read(DATA + name + ".txt")
    p = k * samples + b                          # давление, мм рт. ст.
    time = np.linspace(0, duration, count)       # время, с
    rate = count / duration                      # отсчётов в секунду
    print("Частота дискретизации: {:.0f} Гц".format(rate))

    p = smooth(p, int(rate * 0.05))              # убираем шум квантования (окно 50 мс)

    # ---------- 2. Пульсации = давление - медленный тренд ----------
    trend = smooth(p, int(rate * 1.5))           # тренд: окно 1,5 с, длиннее периода пульса
    osc = p - trend                              # пульсации

    # ---------- 3. Пульс на участке 10-30 с ----------
    peaks, _ = find_peaks(osc, distance=0.4 * rate, prominence=0.3)
    inside = peaks[(time[peaks] > 10) & (time[peaks] < 30)]
    N = len(inside)
    pulse = (N - 1) * 60 / (time[inside[-1]] - time[inside[0]])
    print("Пиков на 10-30 с: {}, пульс {:.0f} уд/мин".format(N, pulse))

    # ---------- 4. Участок спуска ----------
    iMax = np.argmax(p)                          # момент наибольшего давления
    # спуск начался, когда давление упало на 5 мм рт. ст. ниже наибольшего
    iStart = iMax + np.argmax(p[iMax:] < p[iMax] - 5)
    # спуск закончился, когда давление опустилось ниже 40 мм рт. ст.
    if np.any(p[iMax:] < 40):
        iEnd = iMax + np.argmax(p[iMax:] < 40)
    else:
        iEnd = count - 1
    print("Спуск: от {:.1f} с ({:.0f} мм рт. ст.) до {:.1f} с ({:.0f} мм рт. ст.)".format(
        time[iStart], p[iStart], time[iEnd], p[iEnd]))
    speed = (p[iStart] - p[iEnd]) / (time[iEnd] - time[iStart])
    print("Скорость спуска: {:.1f} мм рт. ст./с (нужно 2-3)".format(speed))

    # ---------- 5. Амплитуда каждой пульсовой волны ----------
    troughs, _ = find_peaks(-osc, distance=0.4 * rate, prominence=0.3)   # впадины
    troughs = troughs[(troughs > iStart) & (troughs < iEnd)]
    amp, tAmp, pAmp = [], [], []
    for a, c in zip(troughs[:-1], troughs[1:]):
        top = a + np.argmax(osc[a:c])            # вершина волны между двумя впадинами
        amp.append(osc[top] - osc[a])            # амплитуда = вершина - впадина перед ней
        tAmp.append(time[top])
        pAmp.append(p[top])                      # давление в манжете в этот момент
    amp, tAmp, pAmp = np.array(amp), np.array(tAmp), np.array(pAmp)

    # Систолическое давление: 5-я волна после начала спуска
    tSys, pSys = tAmp[4], pAmp[4]

    # Диастолическое давление: сглаженная амплитуда после максимума
    # падает ниже 0,8 от наибольшей
    good = amp < 1.5 * median7(amp)              # убираем волны от движения руки
    tG, pG, ampG = tAmp[good], pAmp[good], amp[good]
    ampSmooth = median7(ampG)
    iTop = np.argmax(ampSmooth)
    below = np.where(ampSmooth[iTop:] < 0.8 * ampSmooth[iTop])[0]
    if len(below) > 0:
        iDia = iTop + below[0]
    else:
        iDia = len(ampG) - 1
        print("ВНИМАНИЕ: амплитуда не упала ниже 0,8 - диастола не найдена, проверьте график")
    tDia, pDia = tG[iDia], pG[iDia]
    print("Систолическое: {:.0f} мм рт. ст. (на {:.1f} с)".format(pSys, tSys))
    print("Диастолическое: {:.0f} мм рт. ст. (на {:.1f} с)".format(pDia, tDia))

    # ---------- 6. Одиночная пульсовая волна, S_i и R_i ----------
    # Берём волны в середине спуска (±5 с от наибольшей амплитуды),
    # совмещаем их по вершине и усредняем: так шум меньше мешает найти второй максимум.
    tCenter = tG[iTop]
    sel = peaks[(time[peaks] > tCenter - 5) & (time[peaks] < tCenter + 5)]
    before = int(0.2 * rate)                     # 0,2 с до вершины
    after = int(0.4 * rate)                      # 0,4 с после вершины
    waves = []
    for i in sel:
        w = osc[i - before:i + after]
        waves.append(w - w[:before].min())       # давление отсчитываем от минимума перед волной
    # убираем волны от движения руки: они в 1,5 раза выше обычных
    heights = [w.max() for w in waves]
    waves = [w for w in waves if w.max() < 1.5 * np.median(heights)]
    wave = np.mean(waves, axis=0)
    tWave = (np.arange(len(wave)) - before) / rate   # время от вершины волны, с

    i1 = before                                  # первый максимум - вершина (t = 0)
    A1 = wave[i1]
    # второй максимум ищем от 0,1 до 0,35 с после первого
    a = i1 + int(0.10 * rate)
    c = i1 + int(0.35 * rate)
    second, _ = find_peaks(wave[a:c], prominence=0.01)
    if len(second) > 0:
        i2 = a + second[0]                       # есть отдельный второй максимум
        kind = "второй максимум"
    else:
        # нет второго пика - берём плечо: место, где спад самый пологий
        slope = smooth(np.gradient(wave) * rate, int(0.05 * rate))
        i2 = a + np.argmax(slope[a:c])
        kind = "плечо на спаде"
    A2 = wave[i2]
    T = tWave[i2] - tWave[i1]

    Si = HEIGHT / T
    Ri = (A1 - A2) / A1 * 100
    print("Одиночная волна (среднее {} волн): A1 = {:.2f}, A2 = {:.2f} мм рт. ст., T = {:.3f} с ({})".format(
        len(waves), A1, A2, T, kind))
    print("Индекс жёсткости S_i = {:.1f} м/с (норма 5,6-7)".format(Si))
    print("Индекс отражения R_i = {:.0f} % (норма 40-55)".format(Ri))

    # ---------- Графики ----------
    # 1) давление с систолой и диастолой
    plt.figure(figsize=(10, 5))
    plt.plot(time, p, label="давление в манжете")
    plt.plot([tSys, tDia], [pSys, pDia], "r*", markersize=14,
             label="давление {:.0f}/{:.0f} мм рт. ст.".format(pSys, pDia))
    plt.text(tSys + 1, pSys + 4, "Систола")
    plt.text(tDia + 1, pDia + 4, "Диастола")
    plt.xlabel("Время, с")
    plt.ylabel("Давление, мм рт. ст.")
    plt.title("Давление в манжете: " + name)
    plt.grid()
    plt.legend()
    plt.savefig(PLOTS + name + "-pressure.png", dpi=150)
    plt.close()

    # 2) амплитуда волн: как нашли систолу и диастолу
    plt.figure(figsize=(10, 5))
    plt.plot(tAmp, amp, ".", color="lightblue", markersize=10, label="амплитуда волны")
    plt.plot(tG, ampSmooth, "b-", label="сглаженная амплитуда (медиана по 7)")
    plt.plot(tAmp[:5], amp[:5], "ro", fillstyle="none", markersize=10, label="первые 5 волн")
    plt.axhline(0.8 * ampSmooth[iTop], color="green", label="0,8 от наибольшей")
    plt.axvline(tSys, color="red", linestyle="--")
    plt.axvline(tDia, color="green", linestyle="--")
    plt.xlabel("Время, с")
    plt.ylabel("Амплитуда, мм рт. ст.")
    plt.title("Амплитуда пульсовых волн: " + name)
    plt.grid()
    plt.legend()
    plt.savefig(PLOTS + name + "-amplitude.png", dpi=150)
    plt.close()

    # 3) пульсации и найденные пики на 10-30 с
    plt.figure(figsize=(10, 5))
    part = (time > 10) & (time < 30)
    plt.plot(time[part], osc[part])
    plt.plot(time[inside], osc[inside], "r.", markersize=10, label="пики, пульс {:.0f} уд/мин".format(pulse))
    plt.xlabel("Время, с")
    plt.ylabel("Пульсации, мм рт. ст.")
    plt.title("Пульсовые волны: " + name)
    plt.grid()
    plt.legend()
    plt.savefig(PLOTS + name + "-pulse.png", dpi=150)
    plt.close()

    # 4) одиночная волна с A1, A2 и T
    plt.figure(figsize=(8, 5))
    for w in waves:
        plt.plot(tWave, w, color="lightgray", linewidth=0.7)
    plt.plot(tWave, wave, "b", linewidth=2, label="средняя волна")
    plt.plot(tWave[i1], A1, "ro", markersize=8, label="A1 = {:.2f} мм рт. ст.".format(A1))
    plt.plot(tWave[i2], A2, "go", markersize=8, label="A2 = {:.2f} мм рт. ст.".format(A2))
    plt.annotate("", xy=(tWave[i2], A1 * 1.05), xytext=(tWave[i1], A1 * 1.05),
                 arrowprops=dict(arrowstyle="<->"))
    plt.text((tWave[i1] + tWave[i2]) / 2, A1 * 1.08, "T = {:.3f} с".format(T), ha="center")
    plt.xlabel("Время от вершины волны, с")
    plt.ylabel("Давление от минимума, мм рт. ст.")
    plt.title("Одиночная пульсовая волна: {}  (S_i = {:.1f} м/с, R_i = {:.0f} %)".format(name, Si, Ri))
    plt.ylim(0, A1 * 1.2)
    plt.grid()
    plt.legend()
    plt.savefig(PLOTS + name + "-wave.png", dpi=150)
    plt.close()

    return pSys, pDia, pulse, Si, Ri


rest = process("rest")
fitness = process("fitness")

# ---------- Итоговая таблица ----------
lines = []
lines.append("Запись    | Систола | Диастола | Пульс  | S_i, м/с | R_i, %")
for name, r in [("rest", rest), ("fitness", fitness)]:
    lines.append("{:9} | {:7.0f} | {:8.0f} | {:6.0f} | {:8.1f} | {:6.0f}".format(name, *r))
print()
for line in lines:
    print(line)
with open(PLOTS + "results.txt", "w") as f:
    f.write("\n".join(lines) + "\n")
print("Таблица сохранена в", PLOTS + "results.txt")
