# Скрипт для загрузки проекта на GitHub
# Запуск: .\deploy-to-github.ps1

$ErrorActionPreference = "Stop"

Write-Host "=== Загрузка проекта на GitHub ===" -ForegroundColor Cyan

# Проверка git
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Ошибка: Git не установлен. Установите Git с https://git-scm.com/" -ForegroundColor Red
    exit 1
}

# Инициализация репозитория если нужно
if (-not (Test-Path .git)) {
    Write-Host "Инициализация git репозитория..." -ForegroundColor Yellow
    git init
    git branch -M main
}

# Добавление файлов
Write-Host "Добавление файлов..." -ForegroundColor Yellow
git add .

# Проверка изменений
$status = git status --porcelain
if ([string]::IsNullOrWhiteSpace($status)) {
    Write-Host "Нет изменений для коммита." -ForegroundColor Yellow
} else {
    Write-Host "Создание коммита..." -ForegroundColor Yellow
    git commit -m "Initial commit: Credit Calculator Flask app"
}

# Проверка GitHub CLI
$hasGh = Get-Command gh -ErrorAction SilentlyContinue

if ($hasGh) {
    Write-Host "`nОбнаружен GitHub CLI (gh). Создать репозиторий автоматически? (y/n)" -ForegroundColor Cyan
    $create = Read-Host
    if ($create -eq "y" -or $create -eq "Y") {
        Write-Host "Создание репозитория на GitHub..." -ForegroundColor Yellow
        $repoName = Split-Path -Leaf (Get-Location)
        gh repo create $repoName --public --source=. --remote=origin --push
        Write-Host "`nГотово! Репозиторий создан и код загружен." -ForegroundColor Green
        Write-Host "URL: https://github.com/$(gh api user --jq .login)/$repoName" -ForegroundColor Cyan
        exit 0
    }
}

# Инструкции для ручного создания
Write-Host "`n=== Следующие шаги ===" -ForegroundColor Cyan
Write-Host "1. Создайте новый репозиторий на https://github.com/new" -ForegroundColor Yellow
Write-Host "2. НЕ создавайте README (он уже есть)" -ForegroundColor Yellow
Write-Host "3. Скопируйте URL репозитория и выполните:" -ForegroundColor Yellow
Write-Host "   git remote add origin <URL-РЕПОЗИТОРИЯ>" -ForegroundColor White
Write-Host "   git push -u origin main" -ForegroundColor White
Write-Host "`nИли используйте GitHub CLI:" -ForegroundColor Yellow
Write-Host "   gh repo create CreditCalc --public --source=. --remote=origin --push" -ForegroundColor White
