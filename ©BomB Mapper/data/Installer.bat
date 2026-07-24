@echo off
:: Configura a codificacao do terminal para UTF-8 (suporta acentos e emojis)
chcp 65001 > nul
cls
color 0

echo =======================================================
echo          Todos Os Direitos reservados
echo                Feito Por ManoK
echo =======================================================
echo.
echo Iniciando a instalacao dos componentes necessários...
echo.
timeout /t 3 > nul

:: 1. Verifica se o Python ja esta instalado
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Python ja esta instalado na maquina!
) else (
    echo [!] Python nao encontrado. Baixando o instalador do Python...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.8/python-3.11.8-amd64.exe' -OutFile 'python_installer.exe'"
    
    echo [*] Instalando o Python silenciosamente...
    start /wait python_installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
    
    del python_installer.exe
    echo [OK] Python instalado com sucesso!
)

echo.
echo =======================================================
echo           Instalando Dependencias do Mapper
echo =======================================================
echo.

:: 2. Atualiza o PIP
echo [*] Atualizando o pip...
python -m pip install --upgrade pip >nul 2>&1

:: 3. Instala as bibliotecas necessarias
echo [*] Instalando pygame...
python -m pip install pygame

echo [*] Instalando keyboard...
python -m pip install keyboard

echo [*] Instalando pynput...
python -m pip install pynput

echo [*] Instalando pywin32 (necessario para a camera no Minecraft)...
python -m pip install pywin32

echo.
echo =======================================================
echo               Agradecemos Por instalar
echo =======================================================
echo.
echo Todas as dependencias foram instaladas com sucesso!
echo Voce ja pode executar o script do seu Mapper.
echo.
pause