#!/usr/bin/env python3
"""Создание репозитория на GitHub через API."""
import os
import sys
import subprocess
import json

try:
    import requests
except ImportError:
    print("Установите requests: pip install requests")
    sys.exit(1)

def get_github_token():
    """Получить GitHub токен из переменных окружения."""
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if not token:
        print("Ошибка: Не найден GitHub токен.")
        print("Создайте токен на https://github.com/settings/tokens")
        print("И установите переменную: set GITHUB_TOKEN=your_token")
        return None
    return token

def create_repo(token, repo_name, description="Credit Calculator Flask app", private=False):
    """Создать репозиторий на GitHub."""
    url = "https://api.github.com/user/repos"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    data = {
        "name": repo_name,
        "description": description,
        "private": private,
        "auto_init": False
    }
    
    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        repo_data = response.json()
        return repo_data.get("clone_url"), repo_data.get("html_url")
    except requests.exceptions.RequestException as e:
        print(f"Ошибка создания репозитория: {e}")
        if hasattr(e.response, 'text'):
            print(f"Ответ сервера: {e.response.text}")
        return None, None

def main():
    repo_name = "CreditCalc"
    token = get_github_token()
    if not token:
        sys.exit(1)
    
    print(f"Создание репозитория '{repo_name}' на GitHub...")
    clone_url, html_url = create_repo(token, repo_name)
    
    if not clone_url:
        sys.exit(1)
    
    print(f"✓ Репозиторий создан: {html_url}")
    
    # Добавление remote и push
    print("\nДобавление remote и загрузка кода...")
    subprocess.run(["git", "remote", "remove", "origin"], capture_output=True)
    subprocess.run(["git", "remote", "add", "origin", clone_url])
    subprocess.run(["git", "push", "-u", "origin", "main"])
    
    print(f"\n✓ Готово! Репозиторий: {html_url}")

if __name__ == "__main__":
    main()
