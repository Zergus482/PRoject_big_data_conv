#!/usr/bin/env python3
"""Выгружает данные из HDFS в локальный CSV для визуализации"""
import subprocess
import pandas as pd
import json
import os

def fetch_from_hdfs(hdfs_path, local_path):
    """Скачивает данные из HDFS и конвертирует JSONL → CSV"""
    print(f"Выгрузка данных из {hdfs_path}...")
    
    # Читаем из HDFS
    result = subprocess.run(
        ["hdfs", "dfs", "-cat", f"{hdfs_path}/*.jsonl"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
    )
    
    if result.returncode != 0:
        print(f"Ошибка HDFS: {result.stderr}")
        return False
    
    # Парсим JSONL
    records = []
    for line in result.stdout.strip().split('\n'):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except:
            continue
    
    if not records:
        print("Нет данных для обработки")
        return False
    
    # Создаём DataFrame
    df = pd.DataFrame(records)
    
    # Конвертируем дату в правильный формат для сортировки
    if 'Дата (ДД/ММ/ГГГГ)' in df.columns:
        df['date_parsed'] = pd.to_datetime(df['Дата (ДД/ММ/ГГГГ)'], format='%d/%m/%Y', errors='coerce')
        df = df.sort_values('date_parsed').reset_index(drop=True)
    
    # Сохраняем локально
    os.makedirs(os.path.dirname(local_path) if os.path.dirname(local_path) else '.', exist_ok=True)
    df.to_csv(local_path, index=False, encoding='utf-8')
    
    print(f"Сохранено {len(df)} записей в {local_path}")
    return True

if __name__ == "__main__":
    fetch_from_hdfs(
        hdfs_path="/user/cloudera/temp_input",
        local_path="../data/currency_data.csv"
    )