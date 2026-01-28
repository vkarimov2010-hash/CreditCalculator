#!/usr/bin/env python3
"""Скрипт для инициализации git и подготовки к загрузке на GitHub."""
import subprocess
import sys
import os

def run_cmd(cmd, check=True):
    """Выполнить команду и вернуть результат."""
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, encoding='utf-8'
        )
        if check and result.returncode != 0:
            print(f"Ошибка: {result.stderr}", file=sys.stderr)
            return False
        return True
    except Exception as e:
        print(f"Ошибка выполнения команды: {e}", file=sys.stderr)
        return False

def main():
    print("=== Инициализация git репозитория ===\n")
    
    # Проверка git
    if not run_cmd("git --version", check=False):
        print("Ошибка: Git не установлен. Установите Git с https://git-scm.com/")
        sys.exit(1)
    
    # Инициализация если нужно
    if not os.path.exists(".git"):
        print("Инициализация git репозитория...")
        if not run_cmd("git init"):
            sys.exit(1)
        if not run_cmd("git branch -M main"):
            sys.exit(1)
    
    # Добавление файлов
    print("Добавление файлов...")
    if not run_cmd("git add ."):
        sys.exit(1)
    
    # Проверка статуса
    result = subprocess.run("git status --porcelain", shell=True, capture_output=True, text=True)
    if not result.stdout.strip():
        print("Нет изменений для коммита.")
    else:
        print("Создание коммита...")
        if not run_cmd('git commit -m "Initial commit: Credit Calculator Flask app"'):
            sys.exit(1)
    
    print("\n✓ Git репозиторий готов!")
    print("\nСледующие шаги:")
    print("1. Создайте репозиторий на https://github.com/new")
    print("2. Выполните:")
    print("   git remote add origin <URL-РЕПОЗИТОРИЯ>")
    print("   git push -u origin main")

if __name__ == "__main__":
    main()
