@echo off
chcp 65001 >nul
echo === Загрузка проекта на GitHub ===
echo.

REM Проверка git
where git >nul 2>&1
if errorlevel 1 (
    echo Ошибка: Git не установлен. Установите Git с https://git-scm.com/
    exit /b 1
)

REM Инициализация репозитория если нужно
if not exist ".git" (
    echo Инициализация git репозитория...
    git init
    git branch -M main
)

REM Добавление файлов
echo Добавление файлов...
git add .

REM Проверка изменений
git status --porcelain >nul 2>&1
if errorlevel 1 (
    echo Нет изменений для коммита.
) else (
    echo Создание коммита...
    git commit -m "Initial commit: Credit Calculator Flask app"
)

REM Проверка GitHub CLI
where gh >nul 2>&1
if not errorlevel 1 (
    echo.
    echo Обнаружен GitHub CLI (gh). Создать репозиторий автоматически? (y/n)
    set /p create=
    if /i "%create%"=="y" (
        echo Создание репозитория на GitHub...
        for %%I in (.) do set repoName=%%~nxI
        gh repo create %repoName% --public --source=. --remote=origin --push
        echo.
        echo Готово! Репозиторий создан и код загружен.
        exit /b 0
    )
)

REM Инструкции для ручного создания
echo.
echo === Следующие шаги ===
echo 1. Создайте новый репозиторий на https://github.com/new
echo 2. НЕ создавайте README (он уже есть)
echo 3. Скопируйте URL репозитория и выполните:
echo    git remote add origin ^<URL-РЕПОЗИТОРИЯ^>
echo    git push -u origin main
echo.
echo Или используйте GitHub CLI:
echo    gh repo create CreditCalc --public --source=. --remote=origin --push
