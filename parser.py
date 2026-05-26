import csv
import re
from datetime import datetime

# 分类规则：关键词 → 分类名
# 优先级从上到下，先匹配到的优先
CATEGORY_RULES = [
    # 收入类
    ("工资", "工资"),
    ("薪资", "工资"),
    ("薪酬", "工资"),
    ("奖金", "工资"),
    ("报销", "报销"),
    ("利息", "理财收入"),
    ("理财", "理财收入"),
    ("收益", "理财收入"),
    ("退款", "退款"),
    ("红包", "红包"),

    # 转账类
    ("转账", "转账"),
    ("提现", "转账"),

    # 缴费类
    ("电费", "缴费"),
    ("水费", "缴费"),
    ("燃气", "缴费"),
    ("话费", "缴费"),
    ("宽带", "缴费"),
    ("物业", "缴费"),
    ("供暖", "缴费"),

    # 餐饮
    ("美团", "餐饮"),
    ("饿了么", "餐饮"),
    ("外卖", "餐饮"),
    ("餐厅", "餐饮"),
    ("餐饮", "餐饮"),
    ("食堂", "餐饮"),
    ("小吃", "餐饮"),
    ("火锅", "餐饮"),
    ("奶茶", "餐饮"),
    ("咖啡", "餐饮"),
    ("面包", "餐饮"),
    ("蛋糕", "餐饮"),
    ("烧烤", "餐饮"),
    ("麦当劳", "餐饮"),
    ("肯德基", "餐饮"),
    ("星巴克", "餐饮"),
    ("瑞幸", "餐饮"),
    ("超市", "购物"),
    ("便利店", "餐饮"),

    # 交通出行
    ("滴滴", "交通"),
    ("打车", "交通"),
    ("出租", "交通"),
    ("地铁", "交通"),
    ("公交", "交通"),
    ("高铁", "交通"),
    ("火车", "交通"),
    ("机票", "交通"),
    ("航空", "交通"),
    ("12306", "交通"),
    ("加油", "交通"),
    ("停车", "交通"),
    ("过路费", "交通"),
    ("ETC", "交通"),
    ("共享单车", "交通"),

    # 购物
    ("淘宝", "购物"),
    ("京东", "购物"),
    ("拼多多", "购物"),
    ("天猫", "购物"),
    ("购物", "购物"),
    ("商城", "购物"),
    ("百货", "购物"),

    # 居住
    ("房租", "居住"),
    ("租房", "居住"),
    ("房贷", "居住"),
    ("贷款", "居住"),

    # 医疗健康
    ("医院", "医疗"),
    ("药店", "医疗"),
    ("诊所", "医疗"),
    ("挂号", "医疗"),
    ("体检", "医疗"),
    ("药房", "医疗"),

    # 娱乐休闲
    ("电影", "娱乐"),
    ("游戏", "娱乐"),
    ("KTV", "娱乐"),
    ("健身", "娱乐"),
    ("运动", "娱乐"),
    ("旅游", "娱乐"),
    ("酒店", "娱乐"),
    ("景区", "娱乐"),
    ("门票", "娱乐"),

    # 教育
    ("学费", "教育"),
    ("培训", "教育"),
    ("书店", "教育"),
    ("课程", "教育"),

    # 通讯
    ("中国移动", "通讯"),
    ("中国联通", "通讯"),
    ("中国电信", "通讯"),
]

# 收入关键词
INCOME_KEYWORDS = [
    "工资", "薪资", "薪酬", "奖金", "报销", "红包", "转账(收入)",
    "退款", "利息", "理财", "收益", "进账", "收入"
]


def classify(description: str, merchant: str = "", tx_type: str = "") -> str:
    text = f"{description} {merchant}".lower()
    for keyword, category in CATEGORY_RULES:
        if keyword.lower() in text:
            return category
    if tx_type and "收入" in tx_type:
        return "其他收入"
    return "其他"


def is_income(description: str, merchant: str, tx_type: str) -> bool:
    text = f"{description} {merchant} {tx_type}".lower()
    for kw in INCOME_KEYWORDS:
        if kw.lower() in text:
            return True
    return False


def parse_wechat_csv(file_path: str) -> list[dict]:
    """解析微信账单 CSV 文件"""
    records = []

    with open(file_path, "r", encoding="utf-8-sig") as f:
        content = f.read()

    # 微信账单开头有几行说明文字，找到真正的表头
    lines = content.strip().split("\n")
    header_idx = 0
    for i, line in enumerate(lines):
        if "交易时间" in line and "交易类型" in line:
            header_idx = i
            break

    # 从表头行开始解析
    csv_lines = lines[header_idx:]
    reader = csv.DictReader(csv_lines)

    for row in reader:
        try:
            # 微信账单字段可能有空格
            cleaned = {k.strip(): v.strip() for k, v in row.items() if k}

            trade_time = cleaned.get("交易时间", "")
            trade_type = cleaned.get("交易类型", "")
            trade_status = cleaned.get("交易状态", "")
            product = cleaned.get("商品", "") or cleaned.get("商品名称", "")
            merchant_name = cleaned.get("交易对方", "") or cleaned.get("收/付款方", "")
            amount_str = cleaned.get("金额(元)", "") or cleaned.get("金额", "")
            pay_method = cleaned.get("支付方式", "")

            # 跳过未完成的交易
            if trade_status and "已退款" in trade_status:
                continue

            # 解析金额
            amount_str = amount_str.replace("¥", "").replace(",", "").strip()
            if not amount_str:
                continue
            amount = abs(float(amount_str))

            # 解析日期
            date_str = trade_time[:10] if len(trade_time) >= 10 else trade_time

            # 判断收入/支出
            if is_income(product, merchant_name, trade_type):
                expense_type = "收入"
            elif "收入" in trade_type or "已收" in trade_type:
                expense_type = "收入"
            else:
                expense_type = "支出"

            category = classify(product, merchant_name, trade_type)

            records.append({
                "date": date_str,
                "category": category,
                "amount": amount,
                "description": product,
                "merchant": merchant_name,
                "type": expense_type,
            })
        except (ValueError, KeyError):
            continue

    return records


def parse_generic_csv(file_path: str) -> list[dict]:
    """解析通用格式的账单 CSV（备用）"""
    records = []
    with open(file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cleaned = {k.strip(): v.strip() for k, v in row.items() if k}
            try:
                date_str = cleaned.get("日期", cleaned.get("date", ""))
                amount = abs(float(cleaned.get("金额", cleaned.get("amount", "0"))))
                desc = cleaned.get("描述", cleaned.get("description", ""))
                merchant = cleaned.get("商户", cleaned.get("merchant", ""))
                category = classify(desc, merchant)

                records.append({
                    "date": date_str,
                    "category": category,
                    "amount": amount,
                    "description": desc,
                    "merchant": merchant,
                    "type": "支出",
                })
            except (ValueError, KeyError):
                continue
    return records


def parse_bill(file_path: str) -> list[dict]:
    """自动检测格式并解析"""
    with open(file_path, "r", encoding="utf-8-sig") as f:
        head = f.read(500)

    if "微信" in head or "交易时间" in head:
        return parse_wechat_csv(file_path)
    return parse_generic_csv(file_path)
