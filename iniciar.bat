@echo off
chcp 65001 >nul
title Automatizador Descomplica - Setup e Execução

echo ============================================================
echo   AUTOMATIZADOR DE EXERCICIOS - DESCOMPLICA
echo   Setup automatico
echo ============================================================
echo.

:: Verificar se .env existe
if not exist ".env" (
    echo [ERRO] Arquivo .env nao encontrado!
    echo.
    echo Para usar este script, voce precisa criar um arquivo .env
    echo na mesma pasta deste .bat com suas credenciais.
    echo.
    echo Instrucoes:
    echo   1. Copie o arquivo .env.example e renomeie para .env
    echo   2. Abra o .env com um editor de texto (Bloco de Notas)
    echo   3. Preencha seu EMAIL e SENHA do portal Descomplica
    echo.
    echo Exemplo do conteudo do .env:
    echo   EMAIL=seuemail@gmail.com
    echo   SENHA=suasenha123
    echo.
    pause
    exit /b 1
)

:: Verificar se Python está instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Python nao encontrado. Instalando...
    echo.
    
    :: Baixar instalador do Python
    echo [INFO] Baixando Python 3.12...
    powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe' -OutFile 'python_installer.exe'"
    
    if not exist "python_installer.exe" (
        echo [ERRO] Falha ao baixar Python. Verifique sua conexao com a internet.
        pause
        exit /b 1
    )
    
    :: Instalar Python silenciosamente com PATH
    echo [INFO] Instalando Python (isso pode levar alguns minutos)...
    python_installer.exe /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
    
    :: Limpar instalador
    del python_installer.exe >nul 2>&1
    
    echo [OK] Python instalado! Reiniciando script...
    echo.
    
    :: Atualizar PATH na sessão atual
    set "PATH=%LOCALAPPDATA%\Programs\Python\Python312\;%LOCALAPPDATA%\Programs\Python\Python312\Scripts\;%PATH%"
    
    :: Verificar novamente
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo [ERRO] Python instalado mas nao encontrado no PATH.
        echo Por favor, feche esta janela, abra novamente e rode o .bat de novo.
        pause
        exit /b 1
    )
)

echo [OK] Python encontrado:
python --version
echo.

:: Verificar se pip está disponível
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Instalando pip...
    python -m ensurepip --upgrade
)

:: Instalar dependências
echo [INFO] Instalando dependencias...
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [ERRO] Falha ao instalar dependencias.
    pause
    exit /b 1
)
echo [OK] Dependencias instaladas.
echo.

:: Verificar se Chrome está instalado
reg query "HKLM\SOFTWARE\Google\Chrome" >nul 2>&1
if %errorlevel% neq 0 (
    reg query "HKCU\SOFTWARE\Google\Chrome" >nul 2>&1
    if %errorlevel% neq 0 (
        echo [AVISO] Google Chrome nao detectado no registro.
        echo O script precisa do Chrome instalado para funcionar.
        echo Baixe em: https://www.google.com/chrome/
        echo.
        echo Deseja continuar mesmo assim? (S/N)
        set /p resposta=
        if /i not "%resposta%"=="S" exit /b 1
    )
)

:: Rodar o script principal
echo ============================================================
echo [INFO] Iniciando automacao...
echo ============================================================
echo.
python main.py

echo.
echo ============================================================
echo   Execucao finalizada!
echo ============================================================
pause
