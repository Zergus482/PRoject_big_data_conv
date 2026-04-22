#!/usr/bin/env python3
"""Единый скрипт для запуска всего пайплайна визуализации"""
import subprocess
import sys
import os

def run_step(name, command):
    """Запускает шаг и проверяет результат"""
    print(f"\n{'='*60}")
    print(f" {name}")
    print(f"{'='*60}")
    
    # 🔧 ИСПРАВЛЕНИЕ: Получаем абсолютный путь к директории скрипта
    # Это решает ошибку FileNotFoundError: [Errno 2] No such file or directory: '': ''
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    try:
        result = subprocess.run(command, shell=True, cwd=script_dir)
        if result.returncode != 0:
            print(f" Ошибка в шаге: {name} (Код возврата: {result.returncode})")
            return False
        return True
    except Exception as e:
        print(f" Критическая ошибка запуска: {e}")
        return False

def main():
    print(" Запуск пайплайна визуализации и отчётности")
    
    steps = [
        (" Шаг 1: Выгрузка данных из HDFS", "python3 get_data_from_hdfs.py"),
        (" Шаг 2: Построение дашборда", "python3 plot_dashboard.py"),
        (" Шаг 3: Генерация отчёта", "python3 generate_report.py"),
    ]
    
    success = True
    for name, cmd in steps:
        if not run_step(name, cmd):
            success = False
            break
    
    print(f"\n{'='*60}")
    if success:
        print(" ВСЕ ЭТАПЫ ЗАВЕРШЕНЫ УСПЕШНО!")
        print(" Результаты сохранены в папках:")
        print("   • Графики: results/plots/")
        print("   • Отчёты: results/reports/")
    else:
        print(" ошибкa")
    print(f"{'='*60}")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())