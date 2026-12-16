"""AWS, Azure and Google Cloud equivalents for a data platform, with the differences that change designs.

The mapping is a teaching summary, checked against each provider's documentation on 2026-12-16. Services change
names and features often: verify before deciding. "open" marks components whose interface is an open standard
(file and table formats, Spark, the Kafka protocol, Airflow, PostgreSQL), which move between clouds with less rework.
"""
import math

CATALOGUE = {
    'object storage': {'aws': 'Amazon S3', 'azure': 'Azure Data Lake Storage Gen2 (Blob)', 'gcp': 'Cloud Storage',
                       'open': False, 'differs': 'ADLS Gen2 adds a hierarchical namespace (real directories, atomic renames); S3 and GCS buckets are flat by default (both now offer hierarchical options).'},
    'table format': {'aws': 'Apache Iceberg on S3', 'azure': 'Delta Lake or Iceberg on ADLS', 'gcp': 'Iceberg on GCS (BigLake)',
                     'open': True, 'differs': 'Same open formats everywhere; catalogs differ (Glue, Unity Catalog or Purview, BigLake metastore).'},
    'catalog': {'aws': 'AWS Glue Data Catalog', 'azure': 'Microsoft Purview / Unity Catalog', 'gcp': 'Dataplex Universal Catalog',
                'open': False, 'differs': 'Catalog APIs are provider-specific; Iceberg REST catalogs reduce the coupling.'},
    'serverless SQL': {'aws': 'Amazon Athena', 'azure': 'Synapse serverless SQL / Fabric', 'gcp': 'BigQuery',
                       'open': False, 'differs': 'All bill on-demand queries by data processed; BigQuery also stores data natively and offers capacity (slot) pricing.'},
    'warehouse': {'aws': 'Amazon Redshift', 'azure': 'Fabric Data Warehouse / Synapse dedicated SQL', 'gcp': 'BigQuery',
                  'open': False, 'differs': 'BigQuery separates storage and compute with no clusters to size; Redshift and Synapse dedicated have nodes or capacity units.'},
    'spark': {'aws': 'Amazon EMR / AWS Glue', 'azure': 'Azure Databricks / Fabric Spark', 'gcp': 'Dataproc / Serverless Spark',
              'open': True, 'differs': 'Spark code ports; cluster configuration, IAM integration and connectors do not.'},
    'event stream': {'aws': 'Kinesis Data Streams / Amazon MSK', 'azure': 'Event Hubs (Kafka-compatible)', 'gcp': 'Pub/Sub / Managed Kafka',
                     'open': False, 'differs': 'Kinesis scales by shards, Event Hubs by partitions and throughput or processing units, Pub/Sub without partitions (ordering keys instead).'},
    'key-value store': {'aws': 'Amazon DynamoDB', 'azure': 'Azure Cosmos DB', 'gcp': 'Bigtable / Firestore',
                        'open': False, 'differs': 'Different consistency options, capacity units and secondary index models; data model redesign is usual.'},
    'relational': {'aws': 'Amazon Aurora PostgreSQL', 'azure': 'Azure Database for PostgreSQL', 'gcp': 'Cloud SQL / AlloyDB',
                   'open': True, 'differs': 'PostgreSQL ports; extensions, replicas and failover differ.'},
    'orchestration': {'aws': 'Amazon MWAA', 'azure': 'Azure Data Factory / Airflow in Fabric', 'gcp': 'Cloud Composer',
                      'open': True, 'differs': 'Airflow DAGs port between MWAA and Composer; Data Factory pipelines do not.'},
    'identity': {'aws': 'IAM roles and policies', 'azure': 'Microsoft Entra ID + Azure RBAC', 'gcp': 'Cloud IAM on the resource hierarchy',
                 'open': False, 'differs': 'AWS uses JSON policies with explicit deny; Azure and GCP centre on role assignments at scopes (with deny features added later).'},
    'keys': {'aws': 'AWS KMS', 'azure': 'Azure Key Vault', 'gcp': 'Cloud KMS',
             'open': False, 'differs': 'All support customer-managed keys and envelope encryption; key policies and rotation settings differ.'},
}

PIPELINE = ['object storage', 'table format', 'catalog', 'spark', 'event stream', 'key-value store',
            'warehouse', 'orchestration', 'identity', 'keys']
EFFORT = {'object storage': 2, 'table format': 1, 'catalog': 3, 'spark': 3, 'event stream': 5, 'key-value store': 8,
          'warehouse': 8, 'orchestration': 3, 'identity': 5, 'keys': 2}  # assumption: relative migration effort if proprietary


def portability(components=PIPELINE, made_open=()):
    """Share of components with open interfaces, and total migration effort (open work counts at half).
    made_open lists components you would switch to an open interface (for example events via the Kafka protocol)."""
    is_open = {c: CATALOGUE[c]['open'] or c in made_open for c in components}
    open_n = sum(is_open.values())
    effort = {c: EFFORT[c] * (0.5 if is_open[c] else 1) for c in components}
    total = sum(effort.values())
    top = sorted(effort, key=effort.get, reverse=True)[:3]
    return open_n / len(components), total, top


def translate(s3_uri, account='calderlake'):
    """Map an s3:// lake path to ADLS Gen2 (abfss) and GCS (gs) equivalents, one container or bucket per zone."""
    bucket, _, key = s3_uri.removeprefix('s3://').partition('/')
    zone = bucket.removeprefix('calder-')
    return {'aws': s3_uri, 'azure': f'abfss://{zone}@{account}.dfs.core.windows.net/{key}', 'gcp': f'gs://{bucket}/{key}'}


def transfer_days(terabytes, gbps, efficiency=0.8):
    """Days to move data over a network link at an assumed sustained efficiency."""
    bits = terabytes * 1e12 * 8
    return bits / (gbps * 1e9 * efficiency) / 86400


def choose_transfer(terabytes, gbps, window_days):
    days = transfer_days(terabytes, gbps)
    return ('network', days) if days <= window_days else ('offline device or parallel links', days)


def devices_needed(terabytes, usable_tb_per_device):
    return math.ceil(terabytes / usable_tb_per_device)
