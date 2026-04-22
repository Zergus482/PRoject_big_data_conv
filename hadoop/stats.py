import json
import subprocess
from collections import defaultdict

print(" Читаем данные из HDFS...")
result = subprocess.run(
    ["hdfs", "dfs", "-cat", "/user/cloudera/temp_input/*.jsonl"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    universal_newlines=True
)

if result.returncode != 0:
    print("❌ Ошибка HDFS:", result.stderr)
    exit(1)

# Собираем статистику по датам
stats = defaultdict(list)
lines = result.stdout.strip().split('\n')
print(f" Обработано строк: {len(lines)}")

for line in lines:
    if not line.strip():
        continue
    try:
        data = json.loads(line)
        
        # Правильные ключи
        date_val = data.get("Дата (ДД/ММ/ГГГГ)", "unknown")
        rate_val = data.get("Курс JPY к RUB")
        
        if rate_val is not None:
            rate = float(rate_val)
            stats[date_val].append(rate)
    except (json.JSONDecodeError, ValueError, TypeError):
        continue

# Вывод результатов
print("\n Статистика по курсу JPY/RUB:")
print("Date\t\tCount\tAvg\t\tMin\t\tMax")
print("-" * 60)

all_rates = []
for date_str in sorted(stats.keys()):
    rates = stats[date_str]
    if rates:
        all_rates.extend(rates)
        avg = sum(rates) / len(rates)
        print(f"{date_str}\t{len(rates)}\t{avg:.4f}\t{min(rates):.4f}\t{max(rates):.4f}")

# Общая статистика
if all_rates:
    print("\n" + "=" * 60)
    print(" ОБЩАЯ СТАТИСТИКА:")
    print(f"Всего записей: {len(all_rates)}")
    print(f"Средний курс: {sum(all_rates)/len(all_rates):.4f}")
    print(f"Минимальный: {min(all_rates):.4f}")
    print(f"Максимальный: {max(all_rates):.4f}")
    print("=" * 60)

# Сохраняем в файл
with open("jpy_rub_stats.txt", "w", encoding="utf-8") as f:
    f.write("Date\tCount\tAvg\tMin\tMax\n")
    for date_str in sorted(stats.keys()):
        rates = stats[date_str]
        if rates:
            avg = sum(rates) / len(rates)
            f.write(f"{date_str}\t{len(rates)}\t{avg:.4f}\t{min(rates):.4f}\t{max(rates):.4f}\n")
    f.write(f"\nОБЩАЯ СТАТИСТИКА\n")
    f.write(f"Всего записей: {len(all_rates)}\n")
    f.write(f"Средний курс: {sum(all_rates)/len(all_rates):.4f}\n")
    f.write(f"Минимальный: {min(all_rates):.4f}\n")
    f.write(f"Максимальный: {max(all_rates):.4f}\n")

print("\n Результаты сохранены в jpy_rub_stats.txt")