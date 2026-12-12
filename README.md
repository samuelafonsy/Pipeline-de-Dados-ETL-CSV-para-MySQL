# Pipeline de Dados: ETL CSV para MySQL + Dashboard Streamlit

Projeto de ETL dos CSVs de salários/IA no trabalho, carga no MySQL e dashboard em Streamlit.

## Arquivos

- `etl_mysql.py` — ETL: limpeza, deduplicação, carga no MySQL (`database: etl_cv`) e criação das views.
- `app_streamlit.py` — dashboard Streamlit (KPIs + gráficos) lendo as views do MySQL.
- `dataset/` — CSVs de origem (`ai_jobs_salaries_clean.csv` e `inpacto_ia_trnalho.csv`; o segundo é subconjunto do primeiro e é deduplicado).
- `data_dictionary.md` — descrição das colunas.

## MySQL

O script espera um MySQL em `127.0.0.1:3307`, usuário `samuel`, senha `samuel` (usuário criado com `GRANT ALL PRIVILEGES`). No ambiente atual foi iniciado um servidor próprio:

```bash
mkdir -p /tmp/opencode/mysql/data
/usr/sbin/mysqld --initialize-insecure --datadir=/tmp/opencode/mysql/data --basedir=/usr --log-error=/tmp/opencode/mysql/init.err
setsid nohup /usr/sbin/mysqld --datadir=/tmp/opencode/mysql/data --basedir=/usr \
  --socket=/tmp/opencode/mysql/mysql.sock --port=3307 \
  --log-error=/tmp/opencode/mysql/mysqld.err >/dev/null 2>&1 &
```

## Como executar

```bash
# 1) ETL (usa o .venv do projeto, que já tem pandas + mysql-connector-python + streamlit)
.venv/bin/python etl_mysql.py

# 2) Dashboard Streamlit
.venv/bin/streamlit run app_streamlit.py
```

Abra no navegador: `http://localhost:8501`

## O que é feito no ETL

- Leitura dos CSVs e coerção de tipos (`work_year`, `remote_ratio`, `salary`, `salary_in_usd`, `salary_outlier_flag`).
- Renomeação das colunas para o padrão do projeto.
- Deduplicação por linha completa (o segundo CSV é um subconjunto do primeiro).
- Tabela `cv_jobs` no banco `etl_cv` (71.913 de 72.227 linhas originais).
- Views: `v_cv_por_ano`, `v_cv_por_experiencia`, `v_cv_por_familia`, `v_cv_por_work_mode`, `v_cv_top_profissoes`.

## Dashboard (Streamlit)

- KPIs: total de registros, salário médio, anos distintos, registros remotos, outliers.
- Gráficos: salário médio por ano, por nível de experiência, por família de papel, distribuição por modo de trabalho, top profissões (tabela).
