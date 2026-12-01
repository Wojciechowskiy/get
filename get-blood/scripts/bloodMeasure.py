# Запись давления в манжете (п5.1).
# Скрипт заданное число секунд читает АЦП MCP3021 и сохраняет отсчёты в файл ../data/<имя>.txt
#
# Запуск из папки scripts:
#   python3 bloodMeasure.py "40 mmHg" 10     - калибровка, 10 секунд
#   python3 bloodMeasure.py rest 90          - запись в покое, 90 секунд
#   python3 bloodMeasure.py fitness 90       - запись после нагрузки, 90 секунд
import os
import sys
import time
from mcp3021_driver import MCP3021
from bloodFunctions import save

name = sys.argv[1]              # имя файла без .txt
duration = float(sys.argv[2])   # сколько секунд записывать

# выводим шину I2C на ножки 2 и 3, как на занятии по АЦП
os.system("raspi-gpio set 2 a0")
os.system("raspi-gpio set 3 a0")

os.makedirs("../data", exist_ok=True)

adc = MCP3021(5.0)
samples = []

try:
    print("Запись началась, длительность", duration, "с")
    start = time.time()
    # в цикле только чтение АЦП: без print и без пересчёта в вольты,
    # иначе частота дискретизации упадёт
    while time.time() - start < duration:
        samples.append(adc.get_number())
    finish = time.time()
finally:
    adc.deinit()   # освобождаем шину I2C, даже если нажали Ctrl+C

rate = len(samples) / (finish - start)
print("Отсчётов: {}, частота {:.0f} Гц".format(len(samples), rate))

filename = "../data/" + name + ".txt"
save(samples, start, finish, filename)
print("Сохранено в", filename)
