import numpy as np
import duckdb
import os
from scipy.stats import beta
import plotly.express as px
#as with large data set instead of using pandas i will use duck db
os.makedirs("data", exist_ok=True) #
data = duckdb.connect()
data.sql("""
COPY (
        SELECT * FROM read_csv_auto('november.csv.gz')
        UNION ALL BY NAME
        SELECT * FROM read_csv_auto('december.csv.gz')
    )
    TO 'data.parquet' (FORMAT PARQUET)
""")
#kiểm tra số dòng
duckdb.sql("select count(*) as n_rows " 
"from 'data.parquet'").show()
#check kiểu dữ liệu
data.sql("select * from 'data.parquet'").show()
data.sql("select count (*) as total_row, count_if (columns(*) is null) from 'data.parquet'").show() # has  395108 and 27 null data in brand and user_session
#check ngày xem có đủ thàng không và tất cả các ngày có đủ dữ liệu không
data.sql("""select min(event_time),
           max(event_time),
           count(distinct cast(event_time as date)) as n_days
           from 'data.parquet'""").show()
#kiểm tra event_type có giá trị gì khác ngoài cart và purchase không
data.sql("select distinct (event_type) from 'data.parquet'").show()
#kiểm tra min, max của price
data.sql("select min(price), max(price) from 'data.parquet'").show()
#kiểm tra xem product it có chứa 2 sản phẩm
data.sql(""" select product_id,
count (distinct category_code) as n_category, list (distinct category_code),count (*) as n_events from 'data.parquet' 
where category_code is not null
group by product_id
having count(distinct category_code) >1
order by n_category desc, n_events desc
limit 20 """).show()
# kiểm tra product nào có chưa 2 brand 
data.sql(""" select product_id,
count (distinct brand) as n_brand, list (distinct brand),count (*) as n_events from 'data.parquet' 
where brand is not null
group by product_id
having count(distinct brand) >1
order by n_brand desc, n_events desc
limit 20 """).show()
#đo quy mô lệch catogry và brand
data.sql("""
with p as (
select product_id,
count (*) as n_events,
count (distinct category_code) as n_cats,
count (distinct brand) as n_brands
from 'data.parquet'
group by product_id
)
SELECT
       count (*) as total_product,
       count_if (n_cats > 1) as multi_product_cat,
       coalesce (sum(n_events) filter (where n_cats > 1) ,0) as multu_cast_rows,
       count_if (n_brands > 1) as multi_product_brand,
       coalesce (sum(n_events) filter (where n_brands >1) ,0) as multu_cast_rows,
    FROM p
""").show()
#chuẩn hóa category_code và brand
data.sql("""
copy(
with clean_data as (
select product_id,
mode (category_code order by category_code) as best_category,
mode (brand order by brand) as best_brand,
from 'data.parquet'
group by product_id
)
select e.* exclude (category_code, brand),
m.best_category as category_code,
m.best_brand as brand
from 'data.parquet'e 
left join clean_data m using(product_id)
) to 'data_clean.parquet'(format parquet)
""")
n_raw = data.sql(""" select count (*) from 'data.parquet'""").fetchall()[0][0]
n_clean = data.sql(""" select count (*) from 'data_clean.parquet'""").fetchall()[0][0]
n_badpro = data.sql ("""
select count(*)
from(
select product_id
from 'data_clean.parquet'
group by product_id
having count (distinct category_code) > 1 or count (distinct brand) > 1 )""").fetchall()[0][0]
assert n_raw == n_clean, f"Lệch số dòng: {n_raw:,} -> {n_clean:,}"
assert n_badpro == 0, f"Còn {n_badpro} product có nhiều hơn 1 category/brand"
print(f"OK! Đã lưu {n_clean:,} dòng sạch vào data_clean.parquet")
# tính metric
data.sql(
    """ create or replace table product_metric as
    select product_id,
    any_value(category_code) as category_code,
    any_value(brand) as brand,
    count (*) filter (where event_type  = 'purchase') as purchases,                        
    sum(price) filter (where event_type = 'purchase') as revenues,
    count (distinct user_id) filter (where event_type = 'purchase') as unique_customer,
    count (*) filter (where event_type = 'cart') as cart
    from 'data_clean.parquet'
    group by product_id
"""
)
data.sql("""
    ALTER TABLE product_metric ADD COLUMN conversion DOUBLE;
    UPDATE product_metric
    SET conversion = purchases * 1.0 / NULLIF(cart, 0);
""")
data.sql("""
    CREATE OR REPLACE TABLE monthly AS
    SELECT
        product_id,
        SUM(price) FILTER (WHERE event_type = 'purchase' AND MONTH(event_time) = 11) AS nov_revenue,
        SUM(price) FILTER (WHERE event_type = 'purchase' AND MONTH(event_time) = 12) AS dec_revenue,
        COUNT(*)   FILTER (WHERE event_type = 'purchase' AND MONTH(event_time) = 11) AS nov_purchases,
        COUNT(*)   FILTER (WHERE event_type = 'purchase' AND MONTH(event_time) = 12) AS dec_purchases
    FROM 'data_clean.parquet'
    GROUP BY product_id
""")

data.sql("""
    CREATE OR REPLACE TABLE product_metrics_full AS
    SELECT m.*, mo.nov_revenue, mo.dec_revenue, mo.nov_purchases, mo.dec_purchases,
           (mo.dec_revenue - mo.nov_revenue) / NULLIF(mo.nov_revenue, 0) AS revenue_growth
    FROM product_metric m
    LEFT JOIN monthly mo USING (product_id)
""")
df = data.sql(
    """
select *
from 'product_metrics_full'
order by revenues desc"""
).df()
metrics = ["purchases", "revenues", "unique_customer", "cart", "conversion"]
corr = df[metrics].corr(method="spearman")
px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r").show()

d = df[df["cart"]>0].copy()
s = d['purchases'].clip(upper = d['cart'])
d["lo"] = beta.ppf(0.025, s + 1, d["cart"] - s + 1)
d["hi"] = beta.ppf(0.975, s + 1, d["cart"] - s + 1)
d["width"] = d["hi"] - d["lo"]

px.scatter(d.sample(min(len(d), 50_000), random_state=0),
           x="cart", y="width", log_x=True, opacity=0.3).show()



for t in [10, 30, 50, 100]:
    kept = df[df["cart"] >= t]
    print(t, len(kept), "sản phẩm,", round(kept["revenues"].sum() / df["revenues"].sum() * 100, 1), "% doanh thu")
MIN_CART = 30
d = df[df["cart"] >= MIN_CART].copy()
d["revenues"] = d["revenues"].fillna(0)

for m in ["purchases", "revenues", "conversion"]:
    d[f"{m}_pct"] = d[m].rank(pct=True)

d["score"] = (d["purchases_pct"] + d["revenues_pct"] + d["conversion_pct"]) / 3
top10 = d.nlargest(10, "score")[["product_id", "category_code", "brand",
                                 "purchases", "revenues", "conversion", "score"]]
print(top10)

d["score_rev"] = 0.2 * d["purchases_pct"] + 0.6 * d["revenues_pct"] + 0.2 * d["conversion_pct"]
a = set(d.nlargest(10, "score")["product_id"])
b = set(d.nlargest(10, "score_rev")["product_id"])
print("Trùng nhau:", len(a & b), "/ 10")


os.makedirs("reports/figures", exist_ok=True)

cols_show = ["product_id", "category_code", "brand", "purchases", "revenues", "conversion"]


print("=== 7 sản phẩm ổn định ===")
print(d[d["product_id"].isin(a & b)][cols_show])

print("=== Top 10 theo doanh thu ===")
print(d.nlargest(10, "revenues")[cols_show])
print("=== Category gốc của 1002544 ===")
print(data.sql("""
    SELECT category_code, COUNT(*) AS n
    FROM 'data.parquet'
    WHERE product_id = 1002544
    GROUP BY category_code ORDER BY n DESC
""").df())
top = d.nlargest(10, "score").copy()
top["label"] = top["brand"].fillna("unknown") + " " + top["product_id"].astype(str)
fig1 = px.bar(top.sort_values("score"), x="score", y="label", orientation="h",
              title="Top 10 sản phẩm theo điểm tổng")
fig1.write_html("reports/figures/top10_score.html")

d["is_top10"] = d["product_id"].isin(top["product_id"])
fig2 = px.scatter(d, x="conversion", y="revenues", color="is_top10",
                  log_y=True, opacity=0.5, hover_data=["product_id", "brand"],
                  title="Doanh thu và conversion: top 10 nằm ở đâu")
fig2.write_html("reports/figures/revenue_vs_conversion.html")

top[cols_show + ["score"]].to_csv("reports/top10.csv", index=False)
print("Đã lưu biểu đồ và reports/top10.csv")
fig0 = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r",
                 title="Purchases và unique_customer gần như trùng nhau (0,99)")
fig0.write_image("reports/figures/correlation.png", scale=2)

fig1.write_image("reports/figures/top10_score.png", scale=2)
fig2.write_image("reports/figures/revenue_vs_conversion.png", scale=2)

weights = {
    "can_bang":           (1/3, 1/3, 1/3),
    "nghieng_doanh_thu":  (0.2, 0.6, 0.2),
    "nghieng_conversion": (0.2, 0.2, 0.6),
    "nghieng_luot_mua":   (0.6, 0.2, 0.2),
}

tops = {}
for name, (wp, wr, wc) in weights.items():
    s = wp * d["purchases_pct"] + wr * d["revenues_pct"] + wc * d["conversion_pct"]
    tops[name] = set(d.assign(s=s).nlargest(10, "s")["product_id"])

stable = set.intersection(*tops.values())
print("Luôn ở top 10 của cả 4 bộ trọng số:", len(stable), "/ 10")
print(d[d["product_id"].isin(stable)][cols_show])