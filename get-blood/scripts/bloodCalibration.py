# Калибровка датчика давления (п5.4).
# Читает все файлы калибровки "../data/<давление> mmHg.txt" (например, 8 штук: 40, 60, ... 180),
# находит прямую P = k*N + b методом наименьших квадратов,
# сохраняет график ../plots/pressure-calibration.png и коэффициенты в ../data/calibration.txt
#
# Запуск из папки scripts:
#   python3 bloodCalibration.py
import glob
import os
import numpy as np
import matplotlib.pyplot as plt
from bloodFunctions import read

os.makedirs("../plots", exist_ok=True)

pressures = []   # давление по манометру, мм рт. ст.
means = []       # средний отсчёт АЦП в этом файле

for filename in glob.glob("../data/* mmHg.txt"):
    samples, duration, count = read(filename)
    # давление берём из имени файла: "../data/40 mmHg.txt" -> 40
    pressure = float(os.path.basename(filename).split()[0])
    pressures.append(pressure)
    means.append(np.mean(samples))

# сортируем точки по давлению, чтобы таблица и график шли по порядку
order = np.argsort(pressures)
pressures = np.array(pressures)[order]
means = np.array(means)[order]

# прямая P = k*N + b и погрешности коэффициентов (cov=True)
fit, cov = np.polyfit(means, pressures, 1, cov=True)
k, b = fit
dk = np.sqrt(cov[0][0])
db = np.sqrt(cov[1][1])

print("Точек калибровки:", len(pressures))
print("Давление, мм рт. ст. | средний отсчёт | по прямой | отклонение")
for P, N in zip(pressures, means):
    Pfit = k * N + b
    print("  {:6.0f}  | {:8.1f} | {:7.1f} | {:+5.1f}".format(P, N, Pfit, Pfit - P))
print("k = {:.4f} ± {:.4f} мм рт. ст. на отсчёт".format(k, dk))
print("b = {:.2f} ± {:.2f} мм рт. ст.".format(b, db))

# сохраняем коэффициенты: их читает bloodProcessing.py
with open("../data/calibration.txt", "w") as f:
    f.write("{} {}\n".format(k, b))

# график калибровки
N = np.linspace(0, max(means) * 1.05, 100)
plt.figure(figsize=(8, 5))
plt.plot(means, pressures, "o", markersize=7, label="измерения")
plt.plot(N, k * N + b, "-", label="P = {:.3f}·N {:+.1f}".format(k, b))
plt.xlabel("Отсчёт АЦП N")
plt.ylabel("Давление P, мм рт. ст.")
plt.title("Калибровка датчика давления")
plt.grid()
plt.legend()
plt.savefig("../plots/pressure-calibration.png", dpi=150)
print("График: ../plots/pressure-calibration.png")
