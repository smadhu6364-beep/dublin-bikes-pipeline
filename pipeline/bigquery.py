"""--target bigquery: load the staging Parquet into BigQuery and build the marts there.

UNTESTED: written against the google-cloud-bigquery client docs but never run, because no
GCP project exists yet. Needs `pip install -r requirements-bigquery.txt`, `gcloud auth
application-default login`, and env vars BQ_PROJECT and BQ_DATASET (see README).
"""

import os

from .config import SQL_DIR
from .transform import render


def publish(settings) -> None:
    from google.cloud import bigquery  # optional dependency

    project, dataset = os.environ["BQ_PROJECT"], os.environ.get("BQ_DATASET", "dublin_bikes")
    client = bigquery.Client(project=project)
    client.create_dataset(f"{project}.{dataset}", exists_ok=True)

    job_config = bigquery.LoadJobConfig(source_format=bigquery.SourceFormat.PARQUET, write_disposition="WRITE_TRUNCATE")
    for part in sorted(settings.staging_dir.glob("source_month=*/*.parquet")):
        # One load per month partition; first truncates, the rest append.
        with open(part, "rb") as f:
            client.load_table_from_file(f, f"{project}.{dataset}.stg_snapshots", job_config=job_config).result()
        job_config.write_disposition = "WRITE_APPEND"

    for f in sorted((SQL_DIR / "bigquery").glob("*.sql")):
        client.query(render(f.read_text(encoding="utf-8"), {"project": project, "dataset": dataset})).result()
