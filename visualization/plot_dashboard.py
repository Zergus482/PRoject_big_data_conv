#!/usr/bin/env python3
"""Упрощённый дашборд без seaborn-зависимостей"""
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Важно для работы без GUI
import matplotlib.pyplot as plt
import os

DATA_PATH = "../data/currency_data.csv"
OUTPUT_DIR = "../results/plots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Загрузка данных
print(" Загрузка данных...")
df = pd.read_csv(DATA_PATH)
df['date'] = pd.to_datetime(df['Дата (ДД/ММ/ГГГГ)'], format='%d/%m/%Y', errors='coerce')
df['rate'] = pd.to_numeric(df['Курс JPY к RUB'], errors='coerce')
df = df.dropna(subset=['rate', 'date']).sort_values('date').reset_index(drop=True)

print(f" Обработано {len(df)} записей")

# 1. Временной ряд
plt.figure(figsize=(12, 4))
plt.plot(df['date'], df['rate'], linewidth=0.5, color='#2E86AB')
plt.xlabel('Дата', fontsize=10)
plt.ylabel('Курс JPY/RUB', fontsize=10)
plt.title('📈 Динамика курса японской йены', fontsize=12, fontweight='bold')
plt.xticks(rotation=45, ha='right')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/01_time_series.png", dpi=150)
plt.close()
print(" График 1: временной ряд")

# 2. Гистограмма
plt.figure(figsize=(10, 4))
plt.hist(df['rate'], bins=40, edgecolor='black', color='#A23B72')
plt.xlabel('Курс (руб./¥)', fontsize=10)
plt.ylabel('Количество записей', fontsize=10)
plt.title('📊 Распределение значений курса', fontsize=12, fontweight='bold')
plt.axvline(df['rate'].mean(), color='red', linestyle='--', label=f'Среднее: {df["rate"].mean():.4f}')
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/02_histogram.png", dpi=150)
plt.close()
print(" График 2: гистограмма")

# 3. Скользящее среднее
df['rolling'] = df['rate'].rolling(window=200, min_periods=50).mean()
plt.figure(figsize=(12, 4))
plt.plot(df['date'], df['rate'], alpha=0.2, label='Исходные', color='lightgray')
plt.plot(df['date'], df['rolling'], linewidth=2, label='Скользящее среднее', color='#06A77D')
plt.xlabel('Дата', fontsize=10)
plt.ylabel('Курс', fontsize=10)
plt.title('📉 Тренд курса', fontsize=12, fontweight='bold')
plt.xticks(rotation=45, ha='right')
plt.grid(alpha=0.3)
plt.legend()
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/03_trend.png", dpi=150)
plt.close()
print(" График 3: тренд")

# 4. Мин/Макс
min_idx, max_idx = df['rate'].idxmin(), df['rate'].idxmax()
plt.figure(figsize=(12, 4))
plt.plot(df['date'], df['rate'], linewidth=0.5, alpha=0.5, color='gray')
plt.scatter([df.loc[min_idx, 'date'], df.loc[max_idx, 'date']], 
            [df.loc[min_idx, 'rate'], df.loc[max_idx, 'rate']], 
            c=['green', 'red'], s=60, zorder=5, edgecolors='white')
plt.text(df.loc[min_idx, 'date'], df.loc[min_idx, 'rate']-0.002, f'Мин: {df["rate"].min():.4f}', 
         ha='center', fontsize=9, bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.5))
plt.text(df.loc[max_idx, 'date'], df.loc[max_idx, 'rate']+0.002, f'Макс: {df["rate"].max():.4f}', 
         ha='center', fontsize=9, bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.5))
plt.xlabel('Дата', fontsize=10)
plt.ylabel('Курс', fontsize=10)
plt.title(' Экстремальные значения', fontsize=12, fontweight='bold')
plt.xticks(rotation=45, ha='right')
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(f"{OUTPUT_DIR}/04_min_max.png", dpi=150)
plt.close()
print(" График 4: экстремумы")

# 5. Статистика по источникам (если есть поле source)
if 'source' in df.columns:
    plt.figure(figsize=(8, 4))
    df.boxplot(column='rate', by='source')
    plt.xlabel('Источник', fontsize=10)
    plt.ylabel('Курс', fontsize=10)
    plt.title(' Сравнение источников', fontsize=12, fontweight='bold')
    plt.suptitle('')  # Убираем лишний заголовок pandas
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/05_source.png", dpi=150)
    plt.close()
    print(" График 5: сравнение источников")

# 6. Корреляция (дата ↔ курс) — для демонстрации
df['day_num'] = (df['date'] - df['date'].min()).dt.days
if len(df) > 100:
    plt.figure(figsize=(8, 4))
    plt.scatter(df['day_num'][::100], df['rate'][::100], alpha=0.6, s=20)
    plt.xlabel('Дни от начала периода', fontsize=10)
    plt.ylabel('Курс', fontsize=10)
    plt.title(' Корреляция времени и курса', fontsize=12, fontweight='bold')
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"{OUTPUT_DIR}/06_scatter.png", dpi=150)
    plt.close()
    print(" График 6: scatter-диаграмма")

print(f"\n Готово! Все графики сохранены в {OUTPUT_DIR}/")