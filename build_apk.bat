@echo off
echo ========================================
echo   记账本 APK 打包脚本
echo ========================================
echo.

echo [1/3] 检查 Flutter 环境...
where flutter >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Flutter SDK
    echo 请先安装 Flutter: https://docs.flutter.dev/get-started/install/windows
    echo 安装后运行: flutter doctor
    pause
    exit /b 1
)
flutter --version
echo.

echo [2/3] 检查 Android SDK...
if "%ANDROID_HOME%"=="" (
    echo [警告] ANDROID_HOME 环境变量未设置
    echo 请安装 Android Studio 并设置 ANDROID_HOME
    echo 或运行: flutter config --android-sdk ^<path^>
)
echo.

echo [3/3] 开始打包 APK...
echo 这可能需要几分钟时间...
echo.
flet build apk --project "记账本" --org "com.expense.tracker" --product "记账本"

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   打包成功！
    echo   APK 位置: build\apk\outputs\
    echo ========================================
) else (
    echo.
    echo [错误] 打包失败，请检查错误信息
)

pause
