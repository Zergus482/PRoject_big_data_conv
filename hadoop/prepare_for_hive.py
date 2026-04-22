#!/usr/bin/env python3
import json
import subprocess
import os

print(" Конвертация JSONL → TSV для Hive...")

# Читаем из HDFS
result = subprocess.run(
    ["hdfs", "dfs", "-cat", "/user/cloudera/temp_input/*.jsonl"],
    stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
)

if result.returncode != 0:
    print(" Ошибка чтения HDFS:", result.stderr)
    exit(1)

# Создаём локальную папку для TSV
os.makedirs("/tmp/hive_input", exist_ok=True)
tsv_path = "/tmp/hive_input/currency_data.tsv"

with open(tsv_path, "w", encoding="utf-8") as f:
    # Заголовок (опционально, Hive можно настроить без него)
    # f.write("date\trate\tsource\tingested_at\n")
    
    for line in result.stdout.strip().split('\n'):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
            date_val = data.get("Дата (ДД/ММ/ГГГГ)", "")
            rate_val = data.get("Курс JPY к RUB", "")
            source_val = data.get("source", "unknown")
            ingested_val = data.get("ingested_at", "")
            
            # Записываем в TSV (табуляция как разделитель)
            f.write(f"{date_val}\t{rate_val}\t{source_val}\t{ingested_val}\n")
        except:
            continue

print(f" Создан файл: {tsv_path}")
print(f" Строк: {sum(1 for _ in open(tsv_path, encoding='utf-8'))}")

# Загружаем в HDFS в отдельную папку для Hive
print("📤 Загрузка в HDFS...")
subprocess.run(["hdfs", "dfs", "-mkdir", "-p", "/user/cloudera/hive_input"], check=True)
subprocess.run(["hdfs", "dfs", "-put", "-f", tsv_path, "/user/cloudera/hive_input/currency_data.tsv"], check=True)
print(" Готово! Данные в /user/cloudera/hive_input/currency_data.tsv")