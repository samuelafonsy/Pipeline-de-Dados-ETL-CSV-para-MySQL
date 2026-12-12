# ETL do CSV de salários (IA no trabalho) -> MySQL
# Uso: .venv/bin/python etl_mysql.py
import os
import mysql.connector
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DATASET = os.path.join(BASE, "dataset")

DB_NAME = "etl_cv"
DB_USER = "samuel"
DB_PASSWORD = "samuel"
DB_HOST = "127.0.0.1"
DB_PORT = 3307

SOURCES = [
    os.path.join(DATASET, "ai_jobs_salaries_clean.csv"),
    os.path.join(DATASET, "inpacto_ia_trnalho.csv"),
]

# Renomeação das colunas (mesmo padrão usado no notebook original)
RENAME = {
    "work_year": "ano_trabalho",
    "experience_level": "nivel_esperiencia",
    "employment_type": "employment_type",
    "job_title": "profissao",
    "salary": "salario",
    "salary_currency": "salary_currency",
    "salary_in_usd": "salary_in_usd",
    "employee_residence": "employee_residence",
    "remote_ratio": "remote_ratio",
    "company_location": "company_location",
    "company_size": "company_size",
    "experience_level_label": "experience_level_label",
    "employment_type_label": "employment_type_label",
    "work_mode": "work_mode",
    "salary_outlier_flag": "salary_outlier_flag",
    "role_family": "tipo_familia",
    "isco_group_hint": "isco_group_hint",
}

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS cv_jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    ano_trabalho INT,
    nivel_esperiencia VARCHAR(10),
    employment_type VARCHAR(10),
    profissao VARCHAR(150),
    salario DECIMAL(18,2),
    salary_currency VARCHAR(10),
    salary_in_usd DECIMAL(18,2),
    employee_residence VARCHAR(10),
    remote_ratio INT,
    company_location VARCHAR(100),
    company_size VARCHAR(10),
    experience_level_label VARCHAR(50),
    employment_type_label VARCHAR(50),
    work_mode VARCHAR(20),
    salary_outlier_flag BOOLEAN,
    tipo_familia VARCHAR(120),
    isco_group_hint VARCHAR(200)
)
"""

VIEWS = [
    """
    CREATE OR REPLACE VIEW v_cv_por_ano AS
    SELECT ano_trabalho AS ano,
           COUNT(*) AS total_jobs,
           ROUND(AVG(salary_in_usd), 2) AS salario_medio,
           SUM(salary_in_usd) AS soma_salarios
    FROM cv_jobs
    GROUP BY ano_trabalho
    """,
    """
    CREATE OR REPLACE VIEW v_cv_por_experiencia AS
    SELECT nivel_esperiencia AS nivel,
           COUNT(*) AS total_jobs,
           ROUND(AVG(salary_in_usd), 2) AS salario_medio
    FROM cv_jobs
    GROUP BY nivel_esperiencia
    """,
    """
    CREATE OR REPLACE VIEW v_cv_por_familia AS
    SELECT tipo_familia AS familia,
           COUNT(*) AS total_jobs,
           ROUND(AVG(salary_in_usd), 2) AS salario_medio
    FROM cv_jobs
    GROUP BY tipo_familia
    """,
    """
    CREATE OR REPLACE VIEW v_cv_por_work_mode AS
    SELECT work_mode AS modo,
           COUNT(*) AS total_jobs,
           ROUND(AVG(salary_in_usd), 2) AS salario_medio
    FROM cv_jobs
    GROUP BY work_mode
    """,
    """
    CREATE OR REPLACE VIEW v_cv_top_profissoes AS
    SELECT profissao,
           COUNT(*) AS total_jobs,
           ROUND(AVG(salary_in_usd), 2) AS salario_medio
    FROM cv_jobs
    GROUP BY profissao
    ORDER BY salario_medio DESC, profissao ASC
    LIMIT 15
    """,
]


def to_bool(series):
    if series.dtype == bool:
        return series
    mapping = {"True": True, "False": False, "true": True, "false": False,
               "1": True, "0": False, None: None}
    return series.map(lambda v: mapping.get(v) if isinstance(v, str) else (bool(v) if v is not None else None))


def clean(df):
    df["work_year"] = pd.to_numeric(df["work_year"], errors="coerce")
    df["remote_ratio"] = pd.to_numeric(df["remote_ratio"], errors="coerce")
    df["salary"] = pd.to_numeric(df["salary"], errors="coerce")
    df["salary_in_usd"] = pd.to_numeric(df["salary_in_usd"], errors="coerce")
    df["salary_outlier_flag"] = to_bool(df["salary_outlier_flag"])
    df["remote_ratio"] = df["remote_ratio"].astype("Int64")

    # descarta linhas sem salário válido
    df = df[df["salary_in_usd"].notna()].copy()

    df = df.rename(columns=RENAME)

    df["ano_trabalho"] = df["ano_trabalho"].astype("Int64")
    df["remote_ratio"] = df["remote_ratio"].astype("Int64")
    return df


def rows_to_tuples(df):
    cols = [c for c in df.columns if c != "id"]
    tuples = []
    for _, row in df.iterrows():
        t = []
        for c in cols:
            v = row[c]
            if v is None or (isinstance(v, float) and pd.isna(v)):
                t.append(None)
            else:
                t.append(v)
        tuples.append(t)
    return tuples


def main():
    frames = []
    for src in SOURCES:
        df = pd.read_csv(src)
        frames.append(clean(df))
    df = pd.concat(frames, ignore_index=True)
    # deduplicação por linha completa (o segundo CSV é um subconjunto do primeiro)
    df = df.drop_duplicates(subset=list(RENAME.values()), keep="first")
    print(f"Linhas após limpeza/dedução: {len(df)}")

    conn = mysql.connector.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASSWORD, database=None
    )
    cur = conn.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
    cur.execute(f"USE {DB_NAME}")
    cur.execute("DROP TABLE IF EXISTS cv_jobs")
    cur.execute(CREATE_TABLE)

    cols = [c for c in RENAME.values() if c != "id"]
    placeholders = ", ".join(["%s"] * len(cols))
    insert = f"INSERT INTO cv_jobs ({', '.join(cols)}) VALUES ({placeholders})"
    tuples = rows_to_tuples(df[cols])
    cur.executemany(insert, tuples)
    for v in VIEWS:
        cur.execute(v)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM cv_jobs")
    print("Total de registros carregados:", cur.fetchone()[0])
    cur.execute("SELECT COUNT(*) FROM cv_jobs WHERE salary_in_usd IS NULL")
    print("Registros sem salário:", cur.fetchone()[0])
    conn.close()


if __name__ == "__main__":
    main()
