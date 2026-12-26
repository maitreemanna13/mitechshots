"""Advanced Data Engineering track: card registry (used by build_site.py) and page builder (run directly).

Run with the olenv interpreter (needs duckdb, pandas, numpy, matplotlib):
    olenv/Scripts/python.exe adv_cards.py [module ...]
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (works on any machine)
TRACK = 'advanced-data-engineering'
M1, M2, M3 = 'Module 1 · Programming', 'Module 2 · Data Engineering Fundamentals', 'Module 3 · Data Engineering Tools'
M4, M5, M6 = 'Module 4 · Cloud Technologies', 'Module 5 · DSA for Data Engineers', 'Module 6 · System Design'
M7 = 'Module 7 · GenAI &amp; Agentic Systems'

# module, file, title, card description, topics, group, page subtitle, letter
CARDS = [
 ('adv_sql', 'Advanced SQL Reference.html', 'Advanced SQL',
  'How queries really run, joins and their traps, grouping sets, aggregation, CTEs, subqueries, regex, window functions and recursive CTEs, all run on real data.',
  ['Windows', 'CTEs', 'Regex'], M1,
  'Everything from advanced SELECT to window functions and recursive CTEs, with every query run on a sample database and its real result shown.', 'S'),
 # static pages built by build_pyref.py; the module name must not exist, so that build() below never overwrites the page
 ('pyref_static', 'Python for Data Engineers Reference.html', 'Python for Data Engineers',
  'Learn. Practice. Code. Revise. 23 sections from core Python to production pipelines, 252 questions, cheat sheets and a Python playground in the browser.',
  ['Python', 'Playground', 'Practice'], M1,
  'The Python a data engineer uses every day, from functional patterns and robust error handling to NumPy and pandas, ending with a full stock market analysis project.', 'P'),
 ('adv_dbms', 'Database Systems Reference.html', 'Database Systems',
  'Database types with real use cases, ACID and isolation levels, how a database engine works, ER modelling, normalisation and denormalisation.',
  ['ACID', 'Normalisation', 'NoSQL'], M2,
  'How databases work and how to choose one: relational, NoSQL, columnar and graph engines, transactions, storage internals, ER modelling and normal forms.', 'D'),
 ('adv_dwh', 'Data Warehousing Deep Dive Reference.html', 'Data Warehousing Deep Dive',
  'OLTP vs OLAP, warehouse architectures, fact types, star vs snowflake, ELT, SCD types 1, 2 and 3, indexing, clustering, sharding, query optimisation and data management.',
  ['SCD', 'Star schema', 'Optimisation'], M2,
  'How analytical data is stored, modelled and optimised: architectures, facts and dimensions, SCDs, indexing and clustering, sharding and data management strategies.', 'W'),
 ('adv_cases', 'Data Modelling Case Studies Reference.html', 'Data Modelling Case Studies',
  'Six worked designs: banking, cab booking, e-commerce, a video streaming service, an online learning platform and a hospital network, each with OLTP and analytics models.',
  ['Case studies', 'ER', 'Star schema'], M2,
  'Six realistic systems modelled end to end: requirements, entities, a tested OLTP schema, an analytics star schema and the queries the business asks.', 'C'),
 ('adv_tools', 'Data Engineering Tools Reference.html', 'Data Engineering Tools',
  'dbt, Airflow, Fivetran, Snowflake, BigQuery, Databricks, HDFS, Spark and Kafka: what each does, how it works inside and when to use it.',
  ['dbt', 'Spark', 'Kafka'], M3,
  'The tools data engineers use daily, explained from the inside: integration and orchestration, cloud warehouses and lakehouses, distributed storage, processing and streaming.', 'T'),
 ('adv_design', 'Data Engineering System Design Reference.html', 'Data Engineering System Design',
  'Batch vs streaming, Lambda and Kappa, ingest-process-store-serve, video streaming and ride-hailing pipelines, scalability and fault tolerance, and an interview method.',
  ['Lambda', 'Kappa', 'Scalability'], M3,
  'How to design data systems that scale and survive failure, with worked designs for a video streaming service and a ride-hailing platform.', 'Y'),
 ('adv_cloud', 'Cloud Data Services Reference.html', 'Cloud Data Services: GCP, Azure, AWS',
  'BigQuery, Cloud Storage, Dataflow, Dataproc; Synapse, ADLS, Data Factory, Azure Databricks; S3, RDS, Glue, DMS, EC2, Lambda, IAM, KMS, CloudWatch and CloudTrail.',
  ['GCP', 'Azure', 'AWS'], M4,
  'The data services of all three major clouds side by side: storage, processing, databases, compute, security and monitoring, with a cross-cloud service map.', 'L'),
 ('adv_devops', 'DevOps for Data Engineering Reference.html', 'DevOps for Data Engineering',
  'CI/CD for data pipelines, Jenkins and GitLab CI, Terraform, Docker and Kubernetes, with tests and pipeline files for a real PySpark project.',
  ['CI/CD', 'Terraform', 'Docker'], M4,
  'Shipping data pipelines like software: automated tests, CI/CD with Jenkins and GitLab, infrastructure as code with Terraform, and containers with Docker and Kubernetes.', 'O'),
 ('adv_dsa', 'DSA for Data Engineers Reference.html', 'DSA for Data Engineers',
  'Complexity, arrays, maths, bits, strings, binary search, recursion, backtracking, sorting, two pointers, hashing, stacks, queues, linked lists, trees, DP and graphs.',
  ['Algorithms', 'Python', 'Interviews'], M5,
  'The data structures and algorithms data engineering interviews actually ask, each with a tested Python solution, its complexity and where it appears in real data systems.', 'A'),
 # static pages built by build_sysdesign.py (hub + one page per track under system-design/); the module name must not exist
 ('sysdesign_static', 'System Design Reference.html', 'System Design',
  'Beginner to principal architect: fundamentals, distributed systems, high-level and low-level design, data engineering design, cloud, AI and GenAI design, and interview preparation.',
  ['HLD', 'LLD', 'Distributed'], M6,
  'How to design systems that scale, stay correct and survive failure, with tested Python, architecture case studies and interview practice.', 'Z'),
 ('adv_genai', 'GenAI for Data Engineers Reference.html', 'GenAI &amp; Agentic Systems',
  'LLM fundamentals and cost, prompting, structured outputs, failure modes, embeddings, vector databases, chunking, semantic search, RAG and practical agents.',
  ['LLMs', 'RAG', 'Agents'], M7,
  'Practical GenAI for data workflows: how LLMs work and what they cost, reliable structured outputs, retrieval systems and simple, dependable agents.', 'G'),
]

# other tracks that also list a guide (the guide page keeps this track's theme, because TRACK stays first)
ALSO_IN = {'GenAI for Data Engineers Reference.html': ['gen-ai']}

ADV_GUIDES = [(f, title, desc, topics, [TRACK] + ALSO_IN.get(f, []), group)
              for mod, f, title, desc, topics, group, sub, letter in CARDS
              if os.path.exists(os.path.join(ROOT, f))]

def build(only=None):
    import importlib
    from docmerge import make_page
    CODE = '<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">'
    for mod, f, title, desc, topics, group, sub, letter in CARDS:
        if only and mod not in only:
            continue
        try:
            m = importlib.import_module(mod)
        except ModuleNotFoundError as e:
            if e.name == mod:
                continue                      # card not written yet
            raise
        sections = [(i, t, [b.replace('<code>', CODE) for b in blocks]) for i, t, blocks in m.sections()]
        make_page(ROOT, f, 'Advanced Data Engineering', title, sub, sections, letter)
        print('built', f, len(sections), 'sections')

if __name__ == '__main__':
    build(sys.argv[1:] or None)
