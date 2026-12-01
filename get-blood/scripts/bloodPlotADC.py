# График записи в исходных отсчётах АЦП: без калибровки и без сглаживания.
#
# Запуск из папки scripts:
#   python3 bloodPlotADC.py rest
#   python3 bloodPlotADC.py fitness
import sys
import numpy as np
import matplotlib.pyplot as plt
from bloodFunctions import read

name = sys.argv[1]
samples, duration, count = read("../data/" + name + ".txt")   # отсчёты АЦП как есть
time = np.linspace(0, duration, count)                        # время каждого отсчёта, с

print("Отсчётов: {}, длительность {:.0f} с, частота {:.0f} Гц".format(count, duration, count / duration))
print("Отсчёт АЦП: наименьший {}, наибольший {}".format(samples.min(), samples.max()))

plt.figure(figsize=(11, 5))
plt.plot(time, samples, linewidth=0.5)
plt.xlabel("Время, с")
plt.ylabel("Отсчёт АЦП")
plt.title("Исходная запись АЦП: " + name)
plt.grid()
plt.savefig("../plots/" + name + "-adc.png", dpi=150)   # сохраняем картинку для отчёта
plt.show()
