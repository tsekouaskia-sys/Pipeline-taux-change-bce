FROM python:3.13-slim
RUN pip install --no-cache-dir dbt-core==1.12.8 dbt-postgres==1.11.0
WORKDIR /dbt
COPY . .
ENV DBT_PROFILES_DIR=/dbt
CMD ["dbt", "build"]
