# Общие функции для лабораторной работы 5 «Визуализация пульсовой волны»:
# сохранение и чтение файла с отсчётами АЦП.
#
# Формат файла (как в стартовом наборе курса):
#   - Blood Lab
#   - Date: 2026-12-01 17:30:00
#   - Duration: 90.00 s
#   (пустая строка)
#   446
#   447
#   ...
import time
import numpy as np


def save(samples, start, finish, filename):
    # samples - список отсчётов АЦП, start и finish - время начала и конца записи
    with open(filename, "w") as outfile:
        outfile.write("- Blood Lab\n")
        outfile.write("- Date: {}\n".format(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(start))))
        outfile.write("- Duration: {:.2f} s\n\n".format(finish - start))
        np.savetxt(outfile, np.array(samples), fmt="%d")


def read(filename):
    # возвращает: отсчёты (массив), длительность записи в секундах, число отсчётов
    with open(filename) as f:
        lines = f.readlines()
    duration = float(lines[2].split()[2])
    samples = np.asarray(lines[4:], dtype=int)
    return samples, duration, len(samples)
