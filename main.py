import flet as ft
import os
from datetime import datetime

from database import (
    init_db, insert_expenses, query_expenses,
    get_monthly_summary, get_category_summary,
    get_daily_trend, get_all_categories, get_available_months,
    delete_expense, export_to_csv, export_to_excel,
)
from parser import parse_bill

PRIMARY = ft.Colors.BLUE_600

CATEGORY_META = {
    "餐饮":    {"icon": ft.Icons.RESTAURANT,       "color": ft.Colors.ORANGE_400},
    "购物":    {"icon": ft.Icons.SHOPPING_BAG,      "color": ft.Colors.PINK_400},
    "交通":    {"icon": ft.Icons.DIRECTIONS_CAR,    "color": ft.Colors.BLUE_400},
    "居住":    {"icon": ft.Icons.HOME,              "color": ft.Colors.BROWN_400},
    "娱乐":    {"icon": ft.Icons.SPORTS_ESPORTS,    "color": ft.Colors.PURPLE_400},
    "医疗":    {"icon": ft.Icons.LOCAL_HOSPITAL,    "color": ft.Colors.RED_400},
    "教育":    {"icon": ft.Icons.SCHOOL,            "color": ft.Colors.TEAL_400},
    "通讯":    {"icon": ft.Icons.PHONE_ANDROID,     "color": ft.Colors.CYAN_400},
    "缴费":    {"icon": ft.Icons.RECEIPT,           "color": ft.Colors.INDIGO_400},
    "转账":    {"icon": ft.Icons.SWAP_HORIZ,        "color": ft.Colors.GREY_500},
    "红包":    {"icon": ft.Icons.CARD_GIFTCARD,     "color": ft.Colors.RED_300},
    "工资":    {"icon": ft.Icons.ACCOUNT_BALANCE_WALLET, "color": ft.Colors.GREEN_500},
    "报销":    {"icon": ft.Icons.MONEY,             "color": ft.Colors.GREEN_400},
    "退款":    {"icon": ft.Icons.REFRESH,           "color": ft.Colors.LIGHT_GREEN_400},
    "理财收入": {"icon": ft.Icons.TRENDING_UP,      "color": ft.Colors.GREEN_600},
    "其他":    {"icon": ft.Icons.MORE_HORIZ,        "color": ft.Colors.GREY_400},
    "其他收入": {"icon": ft.Icons.ADD_CIRCLE,        "color": ft.Colors.GREEN_300},
}


def get_category_meta(category: str):
    return CATEGORY_META.get(category, CATEGORY_META["其他"])


def current_year_month():
    return datetime.now().strftime("%Y-%m")


def main(page: ft.Page):
    page.title = "记账本"
    page.window.width = 400
    page.window.height = 800
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 0

    init_db()

    selected_month = current_year_month()

    # ===== 首页 =====
    def build_home(ym):
        summary = get_monthly_summary(ym)
        cat_data = get_category_summary(ym)
        trend_data = get_daily_trend(ym)

        expense_card = ft.Card(
            content=ft.Container(
                padding=20,
                content=ft.Column([
                    ft.Text("本月支出", size=14, color=ft.Colors.GREY_500),
                    ft.Text(f"¥ {summary['total_expense']:,.2f}",
                            size=32, weight=ft.FontWeight.BOLD, color=PRIMARY),
                    ft.Row([
                        ft.Text(f"笔数 {summary['count']}", size=12, color=ft.Colors.GREY_500),
                        ft.Text(f"日均 ¥{summary['daily_avg']:,.2f}", size=12, color=ft.Colors.GREY_500),
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ]),
            ),
            elevation=2,
        )

        income_card = ft.Card(
            content=ft.Container(
                padding=16,
                content=ft.Row([
                    ft.Icon(ft.Icons.TRENDING_UP, color=ft.Colors.GREEN_500),
                    ft.Text(f"本月收入 ¥{summary['total_income']:,.2f}",
                            size=14, color=ft.Colors.GREEN_600),
                ]),
            ),
            elevation=1,
        )

        trend_bars = []
        if trend_data:
            max_val = max(d["total"] for d in trend_data) or 1
            for d in trend_data:
                bar_h = max(2, int(d["total"] / max_val * 120))
                trend_bars.append(
                    ft.Column([
                        ft.Container(
                            width=16, height=bar_h,
                            bgcolor=PRIMARY, border_radius=4,
                            alignment=ft.Alignment.BOTTOM_CENTER,
                        ),
                        ft.Text(d["day"], size=8, color=ft.Colors.GREY_400,
                                text_align=ft.TextAlign.CENTER),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)
                )

        trend_section = ft.Card(
            content=ft.Container(
                padding=16,
                content=ft.Column([
                    ft.Text("每日支出", size=14, weight=ft.FontWeight.W_600),
                    ft.Container(
                        height=160,
                        content=ft.Row(
                            trend_bars,
                            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                            vertical_alignment=ft.CrossAxisAlignment.END,
                            scroll=ft.ScrollMode.AUTO,
                        ),
                    ),
                ]),
            ),
            elevation=1,
        )

        cat_items = []
        total_expense = summary["total_expense"] or 1
        for c in cat_data[:8]:
            meta = get_category_meta(c["category"])
            pct = c["total"] / total_expense * 100
            cat_items.append(
                ft.ListTile(
                    leading=ft.Icon(meta["icon"], color=meta["color"], size=28),
                    title=ft.Text(c["category"]),
                    subtitle=ft.ProgressBar(value=pct / 100, color=meta["color"],
                                             bgcolor=ft.Colors.GREY_200),
                    trailing=ft.Column([
                        ft.Text(f"¥{c['total']:,.0f}", size=14, weight=ft.FontWeight.W_600),
                        ft.Text(f"{c['count']}笔  {pct:.0f}%", size=10, color=ft.Colors.GREY_500),
                    ], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.END),
                )
            )

        cat_section = ft.Card(
            content=ft.Container(
                padding=ft.Padding.only(top=8, bottom=8),
                content=ft.Column([
                    ft.Container(
                        padding=ft.Padding.only(left=16, top=8),
                        content=ft.Text("分类统计", size=14, weight=ft.FontWeight.W_600),
                    ),
                    *cat_items,
                ]),
            ),
            elevation=1,
        )

        return ft.Column(
            [expense_card, income_card, trend_section, cat_section],
            spacing=12, scroll=ft.ScrollMode.AUTO,
        )

    # ===== 导入页面 =====
    import_result = ft.Text("", size=14)
    import_preview = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, height=350)
    import_records = []

    file_path_input = ft.TextField(
        label="账单文件路径",
        hint_text=r"例: D:\下载\微信账单.csv",
        width=340,
        border_radius=8,
    )

    def on_parse_click(e):
        path = file_path_input.value.strip()
        if not path:
            import_result.value = "请输入文件路径"
            import_result.color = ft.Colors.RED_500
            page.update()
            return
        if not os.path.exists(path):
            import_result.value = "文件不存在，请检查路径"
            import_result.color = ft.Colors.RED_500
            page.update()
            return
        try:
            records = parse_bill(path)
            import_records.clear()
            import_records.extend(records)
            import_preview.controls.clear()
            import_preview.controls.append(
                ft.Text(f"解析到 {len(records)} 条记录", size=16,
                        weight=ft.FontWeight.W_600, color=ft.Colors.GREEN_600)
            )
            for r in records[:20]:
                meta = get_category_meta(r["category"])
                import_preview.controls.append(
                    ft.ListTile(
                        leading=ft.Icon(meta["icon"], color=meta["color"]),
                        title=ft.Text(r["description"] or r["merchant"]),
                        subtitle=ft.Text(f"{r['date']}  {r['category']}"),
                        trailing=ft.Text(
                            f"{'+'if r['type']=='收入' else '-'}¥{r['amount']:.2f}",
                            color=ft.Colors.GREEN_500 if r["type"] == "收入" else ft.Colors.RED_500,
                            size=14,
                        ),
                        dense=True,
                    )
                )
            if len(records) > 20:
                import_preview.controls.append(
                    ft.Text(f"...还有 {len(records)-20} 条", color=ft.Colors.GREY_500)
                )
            import_result.value = ""
        except Exception as ex:
            import_result.value = f"解析失败: {ex}"
            import_result.color = ft.Colors.RED_500
        page.update()

    def on_import_click(e):
        if not import_records:
            import_result.value = "请先解析文件"
            import_result.color = ft.Colors.RED_500
            page.update()
            return
        count = insert_expenses(import_records)
        import_result.value = f"成功导入 {count} 条新记录"
        import_result.color = ft.Colors.GREEN_600
        import_records.clear()
        page.update()

    sample_path = os.path.join(os.path.dirname(__file__), "sample", "wechat_bill.csv")

    import_page = ft.Column([
        ft.Card(
            content=ft.Container(
                padding=20,
                content=ft.Column([
                    ft.Icon(ft.Icons.CLOUD_UPLOAD, size=48, color=PRIMARY),
                    ft.Text("导入微信账单", size=18, weight=ft.FontWeight.W_600,
                            text_align=ft.TextAlign.CENTER),
                    ft.Text("请输入微信账单 CSV 文件的完整路径",
                            size=12, color=ft.Colors.GREY_500,
                            text_align=ft.TextAlign.CENTER),
                    file_path_input,
                    ft.Row([
                        ft.Button(
                            "解析文件",
                            icon=ft.Icons.SEARCH,
                            on_click=on_parse_click,
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                        ),
                        ft.Button(
                            "使用示例",
                            icon=ft.Icons.DESCRIPTION,
                            on_click=lambda _: [
                                setattr(file_path_input, 'value', sample_path),
                                page.update(),
                            ],
                            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8)),
                        ),
                    ], alignment=ft.MainAxisAlignment.CENTER, spacing=12),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=12),
            ),
            elevation=2,
        ),
        import_preview,
        ft.Button(
            "确认导入",
            icon=ft.Icons.CHECK,
            on_click=on_import_click,
            style=ft.ButtonStyle(
                bgcolor=PRIMARY, color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            width=340,
        ),
        import_result,
    ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)

    # ===== 明细页面 =====
    detail_month = ft.Dropdown(
        label="月份", width=150,
        options=[ft.dropdown.Option(m) for m in get_available_months()] +
                [ft.dropdown.Option(current_year_month())],
        value=next(iter(get_available_months()), current_year_month()),
    )
    detail_cat = ft.Dropdown(
        label="分类", value="全部", width=150,
        options=[ft.dropdown.Option("全部")] +
                [ft.dropdown.Option(c) for c in get_all_categories()],
    )
    detail_list = ft.Column(spacing=2, scroll=ft.ScrollMode.AUTO, expand=True)

    def refresh_detail(e=None):
        ym = detail_month.value or current_year_month()
        cat_val = None if detail_cat.value == "全部" else detail_cat.value
        records = query_expenses(year_month=ym, category=cat_val)
        detail_list.controls.clear()
        if not records:
            detail_list.controls.append(
                ft.Container(
                    padding=40,
                    content=ft.Column([
                        ft.Icon(ft.Icons.INBOX, size=48, color=ft.Colors.GREY_400),
                        ft.Text("暂无记录", color=ft.Colors.GREY_500),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                )
            )
        else:
            for r in records:
                meta = get_category_meta(r["category"])

                def make_delete(rid):
                    def handler(ev):
                        delete_expense(rid)
                        refresh_detail()
                    return handler

                detail_list.controls.append(
                    ft.Dismissible(
                        content=ft.ListTile(
                            leading=ft.Container(
                                width=40, height=40, border_radius=20,
                                bgcolor=ft.Colors.with_opacity(0.15, meta["color"]),
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(meta["icon"], color=meta["color"], size=20),
                            ),
                            title=ft.Text(r["description"] or r["merchant"] or r["category"],
                                          max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            subtitle=ft.Text(f"{r['date']}  {r['category']}",
                                             size=11, color=ft.Colors.GREY_500),
                            trailing=ft.Text(
                                f"{'+'if r['type']=='收入' else '-'}¥{r['amount']:.2f}",
                                color=ft.Colors.GREEN_500 if r["type"] == "收入" else ft.Colors.RED_600,
                                weight=ft.FontWeight.W_600,
                            ),
                            dense=True,
                        ),
                        dismiss_direction=ft.DismissDirection.END_TO_START,
                        background=ft.Container(
                            bgcolor=ft.Colors.RED_400,
                            alignment=ft.Alignment.CENTER_RIGHT,
                            padding=ft.Padding.only(right=20),
                            content=ft.Icon(ft.Icons.DELETE, color=ft.Colors.WHITE),
                        ),
                        on_dismissed=make_delete(r["id"]),
                    )
                )
        page.update()

    detail_month.on_change = refresh_detail
    detail_cat.on_change = refresh_detail
    refresh_detail()

    detail_page = ft.Column([
        ft.Row([detail_month, detail_cat], alignment=ft.MainAxisAlignment.SPACE_EVENLY),
        ft.Divider(height=1),
        ft.Container(content=detail_list, expand=True),
    ], spacing=8, expand=True)

    # ===== 导出页面 =====
    export_result = ft.Text("", size=14)
    export_month = ft.Dropdown(
        label="选择月份", width=200,
        options=[ft.dropdown.Option(m) for m in get_available_months()] +
                [ft.dropdown.Option("全部")],
        value=next(iter(get_available_months()), "全部"),
    )
    export_format = ft.Dropdown(
        label="导出格式", value="CSV", width=200,
        options=[ft.dropdown.Option("CSV"), ft.dropdown.Option("Excel")],
    )
    export_path = ft.TextField(
        label="保存路径",
        hint_text=r"例: D:\下载\账单导出.csv",
        width=300,
        border_radius=8,
    )

    def on_export_click(e):
        path = export_path.value.strip()
        if not path:
            export_result.value = "请输入保存路径"
            export_result.color = ft.Colors.RED_500
            page.update()
            return
        ym = export_month.value if export_month.value != "全部" else None
        try:
            if export_format.value == "CSV":
                if not path.endswith(".csv"):
                    path += ".csv"
                export_to_csv(path, ym)
            else:
                if not path.endswith(".xlsx"):
                    path += ".xlsx"
                export_to_excel(path, ym)
            export_result.value = f"导出成功: {path}"
            export_result.color = ft.Colors.GREEN_600
        except Exception as ex:
            export_result.value = f"导出失败: {ex}"
            export_result.color = ft.Colors.RED_500
        page.update()

    export_page = ft.Column([
        ft.Card(
            content=ft.Container(
                padding=20,
                content=ft.Column([
                    ft.Icon(ft.Icons.DOWNLOAD, size=48, color=PRIMARY),
                    ft.Text("导出账单", size=18, weight=ft.FontWeight.W_600),
                    export_month,
                    export_format,
                    export_path,
                    ft.Button(
                        "导出", icon=ft.Icons.FILE_DOWNLOAD,
                        on_click=on_export_click,
                        style=ft.ButtonStyle(
                            bgcolor=PRIMARY, color=ft.Colors.WHITE,
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                        width=200,
                    ),
                    export_result,
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=16),
            ),
            elevation=2,
        ),
    ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)

    # ===== 页面容器与导航 =====
    content_area = ft.Container(expand=True, padding=16, content=build_home(selected_month))

    pages = [None, import_page, detail_page, export_page]

    def nav_changed(e):
        idx = e.control.selected_index
        if idx == 0:
            content_area.content = build_home(selected_month)
        else:
            content_area.content = pages[idx]
        page.update()

    def on_month_select(e):
        nonlocal selected_month
        selected_month = e.control.content.value
        content_area.content = build_home(selected_month)
        page.update()

    available_months = get_available_months()
    month_selector = ft.PopupMenuButton(
        items=[
            ft.PopupMenuItem(content=ft.Text(m), on_click=on_month_select)
            for m in (available_months or [current_year_month()])
        ],
        icon=ft.Icons.CALENDAR_MONTH,
        tooltip="选择月份",
    )

    def toggle_theme(e):
        page.theme_mode = (ft.ThemeMode.DARK
                           if page.theme_mode == ft.ThemeMode.LIGHT
                           else ft.ThemeMode.LIGHT)
        page.update()

    page.appbar = ft.AppBar(
        title=ft.Text("记账本"),
        center_title=True,
        bgcolor=ft.Colors.with_opacity(0.05, PRIMARY),
        actions=[month_selector,
                 ft.IconButton(icon=ft.Icons.DARK_MODE, tooltip="深色模式", on_click=toggle_theme)],
    )

    page.navigation_bar = ft.NavigationBar(
        selected_index=0,
        on_change=nav_changed,
        destinations=[
            ft.NavigationBarDestination(icon=ft.Icons.HOME, label="首页"),
            ft.NavigationBarDestination(icon=ft.Icons.UPLOAD_FILE, label="导入"),
            ft.NavigationBarDestination(icon=ft.Icons.LIST_ALT, label="明细"),
            ft.NavigationBarDestination(icon=ft.Icons.DOWNLOAD, label="导出"),
        ],
    )

    page.add(content_area)


if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER)
