erDiagram
    DIM_DATE     ||--o{ FACT_BORROW : "tarix"
    DIM_BRANCH   ||--o{ FACT_BORROW : "hadisə filialı"
    DIM_BOOK     ||--o{ FACT_BORROW : "kitab"
    DIM_READER   ||--o{ FACT_BORROW : "oxucu"
    DIM_BRANCH   ||--o{ DIM_READER : "oxucunun filialı"

    DIM_DATE {
        int date_key PK
        date full_date
        int year
        int month
        text month_name
        bool is_weekend
    }
    DIM_BRANCH {
        int branch_id PK
        text branch_name UK
    }
    DIM_BOOK {
        int book_key PK
        int book_id UK
        text title
        text category
        numeric price
    }
    DIM_READER {
        int reader_key PK
        int reader_id
        text name
        int branch_id FK
        text plan
        date valid_from
        date valid_to
        bool is_current
    }
    FACT_BORROW {
        int event_id PK
        int reader_key FK
        int book_key FK
        int branch_id FK
        int date_key FK
        int quantity
        numeric amount
    }


DROP TABLE IF EXISTS fact_borrow, dim_reader, dim_book, dim_branch, dim_date CASCADE;

CREATE TABLE dim_date (
    date_key     INT PRIMARY KEY,                 -- YYYYMMDD
    full_date    DATE NOT NULL UNIQUE,
    year         INT NOT NULL,
    month        INT NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name   TEXT NOT NULL,
    day_of_month INT NOT NULL CHECK (day_of_month BETWEEN 1 AND 31),
    weekday_name TEXT NOT NULL,
    is_weekend   BOOLEAN NOT NULL
);

CREATE TABLE dim_branch (
    branch_id   INT PRIMARY KEY,
    branch_name TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_book (
    book_key  INT PRIMARY KEY,
    book_id   INT NOT NULL UNIQUE,
    title     TEXT NOT NULL,
    category  TEXT NOT NULL CHECK (category IN ('A','B','C','D')),
    price     NUMERIC(10,2) NOT NULL CHECK (price >= 0)
);

-- SCD 2 ölçüsü: eyni oxucunun bir neçə versiyası var
CREATE TABLE dim_reader (
    reader_key INT PRIMARY KEY,
    reader_id  INT NOT NULL,
    name       TEXT NOT NULL,
    branch_id  INT NOT NULL REFERENCES dim_branch(branch_id),
    plan       TEXT NOT NULL CHECK (plan IN ('standart','premium')),
    valid_from DATE NOT NULL,
    valid_to   DATE NOT NULL,
    is_current BOOLEAN NOT NULL,
    UNIQUE (reader_id, valid_from),
    CHECK (valid_from <= valid_to)
);

CREATE TABLE fact_borrow (
    event_id   INT PRIMARY KEY,
    reader_key INT NOT NULL REFERENCES dim_reader(reader_key),
    book_key    INT NOT NULL REFERENCES dim_book(book_key),
    branch_id  INT NOT NULL REFERENCES dim_branch(branch_id),
    date_key   INT NOT NULL REFERENCES dim_date(date_key),
    quantity   INT NOT NULL CHECK (quantity BETWEEN 1 AND 4),
    amount     NUMERIC(12,2) NOT NULL CHECK (amount >= 0)
);

                    
