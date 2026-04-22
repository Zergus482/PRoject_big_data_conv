#!/usr/bin/env python3
"""Генерация текстового отчёта с ключевыми метриками"""
import pandas as pd
import os
from datetime import datetime

DATA_PATH = "../data/currency_data.csv"
REPORTS_DIR = "../results/reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

def generate_report(df):
    """Создаёт текстовый отчёт с метриками"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = os.path.join(REPORTS_DIR, f"report_{timestamp}.txt")
    
    # Основные метрики
    total_records = len(df)
    avg_rate = df['rate'].mean()
    min_rate = df['rate'].min()
    max_rate = df['rate'].max()
    std_rate = df['rate'].std()
    median_rate = df['rate'].median()
    
    # Период данных
    date_range = f"{df['date'].min().strftime('%d.%m.%Y')} — {df['date'].max().strftime('%d.%m.%Y')}"
    
    # Статистика по источникам
    source_stats = ""
    if 'source' in df.columns:
        source_stats = "\nПо источникам данных:\n" + "-" * 40 + "\n"
        for src in df['source'].unique():
            subset = df[df['source'] == src]['rate']
            source_stats += f"{src:12s}: n={len(subset):5d}, avg={subset.mean():.4f}, std={subset.std():.4f}\n"
    
    # Выявленные закономерности
    insights = []
    
    # 1. Волатильность
    volatility = (max_rate - min_rate) / avg_rate * 100
    if volatility < 2:
        insights.append("• Низкая волатильность курса (<2%) — стабильный период")
    elif volatility < 5:
        insights.append("• Умеренная волатильность (2-5%) — нормальные рыночные колебания")
    else:
        insights.append(f"• Высокая волатильность ({volatility:.1f}%) — значительные колебания курса")
    
    # 2. Тренд (простая оценка)
    first_half = df.head(len(df)//2)['rate'].mean()
    second_half = df.tail(len(df)//2)['rate'].mean()
    if second_half > first_half * 1.01:
        insights.append("• Наблюдается восходящий тренд курса")
    elif second_half < first_half * 0.99:
        insights.append("• Наблюдается нисходящий тренд курса")
    else:
        insights.append("• Курс находится в боковом диапазоне (без выраженного тренда)")
    
    # 3. Выбросы
    q1 = df['rate'].quantile(0.25)
    q3 = df['rate'].quantile(0.75)
    iqr = q3 - q1
    outliers = df[(df['rate'] < q1 - 1.5*iqr) | (df['rate'] > q3 + 1.5*iqr)]
    if len(outliers) > 0:
        insights.append(f"• Обнаружено {len(outliers)} потенциальных выбросов ({len(outliers)/len(df)*100:.1f}% данных)")
    
    # Формируем отчёт
    report = f"""
================================================================================
                    ОТЧЁТ ПО АНАЛИЗУ КУРСА ЯПОНСКОЙ ЙЕНЫ (JPY/RUB)
================================================================================
Сгенерирован: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}
Период данных: {date_range}

ОСНОВНЫЕ МЕТРИКИ
--------------------------------------------------------------------------------
Общее количество записей:     {total_records:,}
Средний курс:                 {avg_rate:.4f} руб./¥
Медианный курс:               {median_rate:.4f} руб./¥
Минимальный курс:             {min_rate:.4f} руб./¥
Максимальный курс:            {max_rate:.4f} руб./¥
Стандартное отклонение:       {std_rate:.4f}
Диапазон колебаний:           {max_rate - min_rate:.4f} руб./¥ ({volatility:.2f}%)

{source_stats}
ВЫЯВЛЕННЫЕ ЗАКОНОМЕРНОСТИ
--------------------------------------------------------------------------------
""" + "\n".join(insights) + f"""

Артефакты проекта:
• Графики: ../results/plots/
• Исходные данные: ../data/currency_data.csv
• Код: GitHub-репозиторий проекта

================================================================================
                              КОНЕЦ ОТЧЁТА
================================================================================
"""
    
    # Сохраняем отчёт
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report.strip())
    
    print(f"Отчёт сохранён: {report_path}")
    print("\n" + "="*80)
    print(report)
    
    return report_path

if __name__ == "__main__":
    if os.path.exists(DATA_PATH):
        df = pd.read_csv(DATA_PATH)
        if 'Дата (ДД/ММ/ГГГГ)' in df.columns:
            df['date'] = pd.to_datetime(df['Дата (ДД/ММ/ГГГГ)'], format='%d/%m/%Y', errors='coerce')
        if 'Курс JPY к RUB' in df.columns:
            df['rate'] = pd.to_numeric(df['Курс JPY к RUB'], errors='coerce')
            df = df.dropna(subset=['rate', 'date'])
        
        print(f"Обработано {len(df)} записей")
        generate_report(df)
    else:
        print(f"Файл не найден: {DATA_PATH}")