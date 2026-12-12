# Dashboard Streamlit — lê as views do MySQL (banco etl_cv)
import mysql.connector
import streamlit as st

st.set_page_config(page_title="IA no Trabalho — Dashboard", layout="wide")

DB = dict(host="127.0.0.1", port=3307, user="root", password="", database="etl_cv")

QUERIES = {
    "por_ano": "SELECT ano, total_jobs, salario_medio, soma_salarios FROM v_cv_por_ano ORDER BY ano",
    "por_experiencia": "SELECT nivel, total_jobs, salario_medio FROM v_cv_por_experiencia ORDER BY salario_medio DESC",
    "por_familia": "SELECT familia, total_jobs, salario_medio FROM v_cv_por_familia ORDER BY salario_medio DESC",
    "por_work_mode": "SELECT modo, total_jobs, salario_medio FROM v_cv_por_work_mode ORDER BY total_jobs DESC",
    "top_profissoes": "SELECT profissao, total_jobs, salario_medio FROM v_cv_top_profissoes",
}

KPIS_SQL = """
SELECT
    (SELECT COUNT(*) FROM cv_jobs) AS total_jobs,
    (SELECT COUNT(DISTINCT ano_trabalho) FROM cv_jobs) AS total_anos,
    (SELECT ROUND(AVG(salary_in_usd), 2) FROM cv_jobs) AS salario_medio,
    (SELECT COUNT(*) FROM cv_jobs WHERE work_mode = 'Remote') AS total_remote,
    (SELECT COUNT(*) FROM cv_jobs WHERE salary_outlier_flag = TRUE) AS outliers
"""


@st.cache_data(ttl=300)
def load_data():
    conn = mysql.connector.connect(**DB)
    cur = conn.cursor()
    cur.execute(KPIS_SQL)
    cols = [d[0] for d in cur.description]
    kpis = dict(zip(cols, cur.fetchone()))
    charts = {}
    for name, sql in QUERIES.items():
        cur.execute(sql)
        c = [d[0] for d in cur.description]
        charts[name] = [dict(zip(c, row)) for row in cur.fetchall()]
    conn.close()
    return kpis, charts


def main():
    kpis, charts = load_data()

    st.title("📊 Impacto de IA no Mercado de Trabalho")
    st.caption("Salários e empregos (CSV) carregados via ETL no MySQL")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de registros", kpis["total_jobs"])
    col2.metric("Salário médio (USD)", f"{kpis['salario_medio']:,.2f}")
    col3.metric("Anos distintos", kpis["total_anos"])
    col4.metric("Registros remotos", kpis["total_remote"])

    st.markdown(f"**Outliers (fora do IQR):** {kpis['outliers']}")

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Salário médio por ano")
        st.line_chart(
            {"labels": [r["ano"] for r in charts["por_ano"]],
             "datasets": [{"data": [r["salario_medio"] for r in charts["por_ano"]],
                           "border_color": "#38bdf8", "fill": True}]}
        )
    with col_b:
        st.subheader("Salário médio por nível de experiência")
        st.bar_chart(
            {"labels": [r["nivel"] for r in charts["por_experiencia"]],
             "datasets": [{"data": [r["salario_medio"] for r in charts["por_experiencia"]],
                           "background_color": "#a78bfa"}]}
        )

    col_c, col_d = st.columns(2)
    with col_c:
        st.subheader("Distribuição por modo de trabalho")
        st.pie(labels=[r["modo"] for r in charts["por_work_mode"]],
               values=[r["total_jobs"] for r in charts["por_work_mode"]])
    with col_d:
        st.subheader("Top famílias de papel")
        st.bar_chart(
            {"labels": [r["familia"] for r in charts["por_familia"]],
             "datasets": [{"data": [r["salario_medio"] for r in charts["por_familia"]],
                           "background_color": "#34d399"}]}
        )

    st.subheader("Top profissões (salário médio)")
    prof = charts["top_profissoes"]
    st.dataframe(
        [{"profissão": r["profissao"], "total": r["total_jobs"], "salario_medio": r["salario_medio"]}
         for r in prof],
        use_container_width=True,
    )


if __name__ == "__main__":
    main()
