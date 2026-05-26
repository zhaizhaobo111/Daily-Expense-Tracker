# 记账本 - 微信账单管理工具

一个基于 Flet 的个人记账应用，支持导入微信账单 CSV、自动分类、统计分析。

## 功能特性

- **账单导入**：支持微信导出的 CSV 账单文件
- **自动分类**：餐饮、交通、购物、娱乐、转账、红包、工资、缴费等 17 种分类
- **月度统计**：总支出、总收入、日均消费、每日趋势图
- **分类统计**：按类别查看消费占比
- **账单明细**：按月份、分类筛选，支持滑动删除
- **账单导出**：支持导出为 CSV 或 Excel 格式
- **深色模式**：支持跟随系统或手动切换

## 快速开始

### 1. 安装依赖

```bash
pip install flet pandas openpyxl -i https://pypi.tuna.tsinghua.edu.cn/simple/
```

### 2. 运行应用

```bash
cd D:\PythonProject\expense_tracker
python main.py
```

应用将在浏览器中打开（默认 http://localhost:8550）

### 3. 导入账单

1. 打开微信 → 我 → 服务 → 钱包 → 账单
2. 点击右上角"..." → 账单下载
3. 选择时间范围，导出 CSV 文件
4. 在应用中点击"导入"页面，选择导出的 CSV 文件

## 打包为 Android APK

### 前置条件

1. 安装 [Flutter SDK](https://docs.flutter.dev/get-started/install/windows)
2. 安装 [Android Studio](https://developer.android.com/studio)
3. 设置环境变量 `ANDROID_HOME` 指向 Android SDK 路径

### 打包命令

```bash
flet build apk --project "记账本" --org "com.expense.tracker"
```

或运行打包脚本：

```bash
build_apk.bat
```

打包完成后，APK 文件位于 `build/apk/outputs/` 目录。

## 项目结构

```
expense_tracker/
├── main.py           # Flet 主界面
├── parser.py         # 微信账单 CSV 解析器
├── database.py       # SQLite 数据库操作
├── requirements.txt  # Python 依赖
├── pyproject.toml    # 项目配置
├── build_apk.bat     # APK 打包脚本
└── sample/
    └── wechat_bill.csv  # 示例账单文件
```

## 分类规则

应用自动识别以下分类：

| 分类 | 关键词示例 |
|------|-----------|
| 餐饮 | 美团、饿了么、食堂、咖啡、火锅 |
| 交通 | 滴滴、地铁、公交、12306、加油 |
| 购物 | 淘宝、京东、拼多多、商城 |
| 缴费 | 电费、水费、燃气、话费 |
| 转账 | 转账、提现 |
| 红包 | 微信红包 |
| 工资 | 工资、薪资、奖金 |
| 医疗 | 医院、药店、诊所 |
| 娱乐 | 电影、游戏、健身、旅游 |
