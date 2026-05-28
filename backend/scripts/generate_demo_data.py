"""
生成母婴品类电商模拟数据集

场景：虚构母婴品牌 2024-2025 年度销售数据
涵盖 618、双11 等大促节点
约 10MB CSV，~100K 行 × 25+ 列
"""

import csv
import random
import os
import sys
from datetime import datetime, timedelta

random.seed(42)

# ─── 维度定义 ───

BRANDS = {
    "萌芽时光": {"base_share": 0.35, "base_price_mult": 1.0},
    "棉初": {"base_share": 0.15, "base_price_mult": 1.4},
    "小蓝象": {"base_share": 0.08, "base_price_mult": 0.75},
}

CATEGORIES = {
    "纸尿裤": {
        "skus": [
            ("纸尿裤NB码", 69, "新生儿"),
            ("纸尿裤S码", 79, "小月龄"),
            ("纸尿裤M码", 89, "中月龄"),
            ("纸尿裤L码", 89, "大月龄"),
            ("纸尿裤XL码", 99, "学步期"),
            ("拉拉裤L码", 99, "大月龄"),
            ("拉拉裤XL码", 109, "学步期"),
            ("拉拉裤XXL码", 119, "大童"),
            ("夜用纸尿裤M码", 99, "中月龄"),
            ("夜用纸尿裤L码", 109, "大月龄"),
        ],
        "weight": 0.45,
    },
    "湿巾": {
        "skus": [
            ("婴儿湿巾80抽", 19.9, "日常"),
            ("婴儿湿巾80抽×3", 49.9, "囤货"),
            ("手口专用湿巾", 25.9, "日常"),
            ("便携湿巾10抽×8", 29.9, "外出"),
        ],
        "weight": 0.20,
    },
    "洗护": {
        "skus": [
            ("婴儿洗发沐浴露", 59, "日常"),
            ("婴儿润肤乳", 49, "日常"),
            ("婴儿护臀膏", 39, "日常"),
            ("婴儿防晒霜", 69, "季节"),
            ("婴儿洗衣液1L", 45, "日常"),
            ("婴儿洗衣液2L", 79, "囤货"),
        ],
        "weight": 0.20,
    },
    "喂养用品": {
        "skus": [
            ("PP奶瓶240ml", 89, "日常"),
            ("PPSU奶瓶280ml", 139, "日常"),
            ("硅胶奶嘴S号2只", 39, "耗材"),
            ("硅胶奶嘴M号2只", 39, "耗材"),
            ("辅食碗勺套装", 59, "辅食期"),
            ("保温杯350ml", 129, "学步期"),
        ],
        "weight": 0.15,
    },
}

CHANNELS = [
    ("天猫旗舰店", 0.30),
    ("京东自营", 0.25),
    ("抖音电商", 0.18),
    ("拼多多", 0.10),
    ("线下KA", 0.10),   # 大润发/沃尔玛
    ("母婴专卖店", 0.05),
    ("社区团购", 0.02),
]

REGIONS = [
    ("华东", 0.32), ("华南", 0.22), ("华北", 0.18),
    ("华中", 0.12), ("西南", 0.08), ("东北", 0.05), ("西北", 0.03),
]

PROMO_TYPES = ["无促销", "满减", "折扣", "买赠", "秒杀", "直播专属"]

# ─── 时间因子 ───

def get_seasonality(date):
    """季节性系数"""
    m, d = date.month, date.day
    # 618 大促
    if m == 6 and 1 <= d <= 20:
        return 2.2 + random.uniform(0, 0.8)
    # 双11
    if m == 11 and 1 <= d <= 15:
        return 2.8 + random.uniform(0, 1.0)
    # 双12
    if m == 12 and 8 <= d <= 15:
        return 1.5 + random.uniform(0, 0.3)
    # 年货节
    if m == 1 and 10 <= d <= 25:
        return 1.4 + random.uniform(0, 0.3)
    # 38 女王节
    if m == 3 and 1 <= d <= 10:
        return 1.3 + random.uniform(0, 0.2)
    # 周末
    if date.weekday() >= 5:
        return 1.1 + random.uniform(0, 0.1)
    # 常规
    return 0.8 + random.uniform(0, 0.4)


def get_competition_intensity(date):
    """竞品活动强度 0-1"""
    m = date.month
    if m in [6, 11]:
        return 0.7 + random.uniform(0, 0.3)
    if m in [3, 12, 1]:
        return 0.4 + random.uniform(0, 0.3)
    return 0.1 + random.uniform(0, 0.3)


def get_media_spend(date, channel):
    """媒体投入（万元/天）"""
    base = {"天猫旗舰店": 8, "京东自营": 6, "抖音电商": 12, "拼多多": 3, "线下KA": 2, "母婴专卖店": 1, "社区团购": 0.5}
    b = base.get(channel, 2)
    m = date.month
    if m in [6, 11]:
        b *= 3.5
    elif m in [3, 12]:
        b *= 1.8
    return round(b * (0.7 + random.uniform(0, 0.6)), 1)


# ─── 生成 ───

def generate():
    # 支持命令行传入文件名
    filename = sys.argv[1] if len(sys.argv) > 1 else "baby_sales_2024_2025.csv"
    out_path = os.path.join(os.path.dirname(__file__), "..", "uploads", "tables", filename)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    start = datetime(2024, 1, 1)
    end = datetime(2025, 12, 31)
    days = (end - start).days + 1

    headers = [
        "date", "year", "month", "week_of_year", "day_of_week", "is_weekend",
        "brand", "category", "sku_name", "sku_id", "age_stage",
        "channel", "region",
        "base_price", "selling_price", "discount_rate",
        "promo_type", "is_promo_period",
        "units_sold", "gmv", "cost", "gross_profit", "gross_margin_pct",
        "media_spend_wan", "roi",
        "competition_intensity", "seasonality_index",
        "stock_level", "stockout_flag",
        "review_score", "review_count",
        "return_rate_pct",
    ]

    row_count = 0
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()

        for day_offset in range(days):
            date = start + timedelta(days=day_offset)
            seasonality = get_seasonality(date)
            comp_intensity = get_competition_intensity(date)
            is_weekend = date.weekday() >= 5

            for brand_name, brand_info in BRANDS.items():
                for cat_name, cat_info in CATEGORIES.items():
                    for sku_name, base_price, age_stage in cat_info["skus"]:
                        for ch_name, ch_share in CHANNELS:
                            for reg_name, reg_share in REGIONS:
                                # 控制数据量：按概率采样
                                # 小渠道 × 小区域 大概率跳过
                                sample_rate = ch_share * reg_share * 0.85
                                if random.random() > sample_rate:
                                    continue

                                # 促销
                                is_promo = seasonality > 1.3
                                if is_promo:
                                    promo_type = random.choice(PROMO_TYPES[1:])
                                    discount = random.uniform(0.6, 0.9)
                                else:
                                    promo_type = "无促销"
                                    discount = random.uniform(0.95, 1.0)

                                sell_price = round(base_price * brand_info["base_price_mult"] * discount, 1)
                                discount_rate = round(1 - discount, 3)

                                # 销量
                                base_units = (cat_info["weight"] * brand_info["base_share"]
                                              * ch_share * reg_share * 2000)
                                units = max(1, int(base_units * seasonality
                                                    * (1 - comp_intensity * 0.3)
                                                    * (1 + random.gauss(0, 0.3))))

                                gmv = round(units * sell_price, 2)
                                cost_rate = 0.35 + random.uniform(-0.05, 0.05)
                                cost = round(gmv * cost_rate, 2)
                                gross_profit = round(gmv - cost, 2)
                                gross_margin = round(gross_profit / gmv * 100, 1) if gmv > 0 else 0

                                media = get_media_spend(date, ch_name)
                                roi = round(gmv / (media * 10000) if media > 0 else 0, 2)

                                stock = max(0, int(500 * brand_info["base_share"] * (1 + random.gauss(0, 0.5))))
                                stockout = 1 if stock < units * 0.1 else 0

                                review_score = round(4.2 + random.gauss(0, 0.3), 1)
                                review_score = min(5.0, max(3.0, review_score))
                                review_count = max(0, int(units * 0.08 * random.uniform(0.5, 2)))
                                return_rate = round(max(0, 1.5 + random.gauss(0, 0.8)), 1)

                                sku_id = f"MB-{cat_name[:2]}-{sku_name[:3]}-{brand_name[:2]}"

                                writer.writerow({
                                    "date": date.strftime("%Y-%m-%d"),
                                    "year": date.year,
                                    "month": date.month,
                                    "week_of_year": date.isocalendar()[1],
                                    "day_of_week": date.strftime("%A"),
                                    "is_weekend": 1 if is_weekend else 0,
                                    "brand": brand_name,
                                    "category": cat_name,
                                    "sku_name": sku_name,
                                    "sku_id": sku_id,
                                    "age_stage": age_stage,
                                    "channel": ch_name,
                                    "region": reg_name,
                                    "base_price": round(base_price * brand_info["base_price_mult"], 1),
                                    "selling_price": sell_price,
                                    "discount_rate": discount_rate,
                                    "promo_type": promo_type,
                                    "is_promo_period": 1 if is_promo else 0,
                                    "units_sold": units,
                                    "gmv": gmv,
                                    "cost": cost,
                                    "gross_profit": gross_profit,
                                    "gross_margin_pct": gross_margin,
                                    "media_spend_wan": media,
                                    "roi": roi,
                                    "competition_intensity": round(comp_intensity, 2),
                                    "seasonality_index": round(seasonality, 2),
                                    "stock_level": stock,
                                    "stockout_flag": stockout,
                                    "review_score": review_score,
                                    "review_count": review_count,
                                    "return_rate_pct": return_rate,
                                })
                                row_count += 1

    print(f"生成完成: {row_count} 行")
    size_mb = os.path.getsize(out_path) / (1024 * 1024)
    print(f"文件大小: {size_mb:.1f} MB")
    print(f"路径: {out_path}")


if __name__ == "__main__":
    generate()
