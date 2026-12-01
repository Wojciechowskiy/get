# Быстрый просмотр одной записи сразу после измерения.
#
# Запуск из папки scripts:
#   python3 bloodPlot.py rest
#   python3 bloodPlot.py fitness
#   python3 bloodPlot.py "100 mmHg"
import sys
import numpy as np
import matplotlib.pyplot as plt
from bloodFunctions import read

name = sys.argv[1]
samples, duration, count = read("../data/" + name + ".txt")
time = np.linspace(0, duration, count)      # время каждого отсчёта, с
rate = count / duration                     # отсчётов в секунду

# если калибровка уже сделана - рисуем в мм рт. ст., иначе в отсчётах АЦП
try:
    with open("../data/calibration.txt") as f:
        k, b = [float(x) for x in f.read().split()]
    values = k * samples + b
    ylabel = "Давление, мм рт. ст."
except FileNotFoundError:
    values = samples
    ylabel = "Отсчёт АЦП"

# сглаживание по 50 мс убирает «ступеньки» АЦП, пульсовые зубчики остаются
window = int(rate * 0.05)
values = np.convolve(values, np.ones(window) / window, mode="same")

print("Длительность {:.0f} с, частота {:.0f} Гц".format(duration, rate))
print("Наибольшее значение {:.0f}, в конце записи {:.0f}".format(values.max(), values[-window]))

plt.figure(figsize=(11, 5))
plt.plot(time, values)
plt.xlabel("Время, с")
plt.ylabel(ylabel)
plt.title("Запись: " + name)
plt.grid()
plt.show()
