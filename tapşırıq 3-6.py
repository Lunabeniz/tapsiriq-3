# inj_demo.py
from sqlalchemy import create_engine, text
engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/w3")

# 1) TƏHLÜKƏLİ: sətir birləşdirmə
def axtar_tehlukeli(filial):
    sql = ("SELECT f.event_id, rb.branch_name FROM fact_borrow f "
           "JOIN dim_branch rb ON rb.branch_id = f.branch_id "
           "WHERE rb.branch_name = '" + filial + "'")
    with engine.connect() as c:
        return c.execute(text(sql)).fetchall()

print(len(axtar_tehlukeli("Yasamal")))                       # normal: 1 filialın sətirləri
print(len(axtar_tehlukeli("X' OR '1'='1")))                  # İNJeksiya: BÜTÜN 25 000 sətir!

# 2) TƏHLÜKƏSİZ: parametrli sorğu
def axtar_tehlukesiz(filial):
    sql = ("SELECT f.event_id, rb.branch_name FROM fact_borrow f "
           "JOIN dim_branch rb ON rb.branch_id = f.branch_id "
           "WHERE rb.branch_name = :f")
    with engine.connect() as c:
        return c.execute(text(sql), {"f": filial}).fetchall()

print(len(axtar_tehlukesiz("X' OR '1'='1")))                 # 0 sətir — injection ölü



# Qərar jurnalı — ID 2026201240 (kitabxana)

## 1. Fakt cədvəlinin dənəvərliyi
**Qərar:** 1 sətir = 1 götürmə hadisəsi (event_id səviyyəsində).
**Rədd edilən alternativ:** aylıq aqreqat cədvəl.
**Səbəb:** aqreqatda SCD 2 tarixçəsini hadisə tarixinə düzgün bağlamaq
mümkün olmazdı, həmçinin d/e kimi yeni suallar cavablanmazdı.

## 2. Surroqat açar
**Qərar:** dim_reader-da reader_key (surroqat) PK; reader_id adi sütun.
**Rədd edilən alternativ:** person_id-ni PK etmək.
**Səbəb:** SCD 2-də eyni oxucunun bir neçə versiyası olur — person_id
unikal olmadığından PK ola bilməz.

## 3. SCD tipi
**Qərar:** dim_reader üçün SCD tip 2 (valid_from/valid_to/is_current).
**Rədd edilən alternativ:** SCD tip 1.
**Səbəb:** changes faylı iyun–noyabr tarixli dəyişiklikləri verir; tarixi
(aylıq artım c) atribusiya (e) üçün oxucunun filialı HADİSƏ ZAMANI
lazımdır — SCD 1 bu tarixçi məhv edər.
