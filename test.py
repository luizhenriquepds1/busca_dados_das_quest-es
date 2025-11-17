import peewee
import pandas as pd
import psycopg2
import json
import re

# Database connection configuration
DB_HOST = ""
DB_NAME = ""
DB_USER = ""
DB_PASS = ""

# Initialize Peewee database connection (example for PostgreSQL, change accordingly)
db = peewee.PostgresqlDatabase(
    DB_NAME,
    user=DB_USER,
    password=DB_PASS,
    host=DB_HOST
)

# Function to execute raw SQL query
def execute_query(query):
    with db.connection_context():
        cursor = db.execute_sql(query)
        columns = [desc[0] for desc in cursor.description]
        data = cursor.fetchall()
    return columns, data

# Function to manipulate and persist data
def process_and_save_to_excel(columns, data, output_file="output.xlsx"):
    df = pd.DataFrame(data, columns=columns)

    if "alternatives" in df.columns:
        alternatives = df["alternatives"].apply(lambda x: json.loads(x) if isinstance(x, str) else x)

        def clean_statement(text):
            if not isinstance(text, str):
                return text
            return re.sub(r'^<p>|</p>$', '', text)

        for idx, alt in enumerate(alternatives.iloc[0]):
            df[f"Alternative_{chr(65 + idx)}"] = alternatives.apply(
                lambda x: clean_statement(x[idx]["statement"]) if x and len(x) > idx else None
            )

        df.drop(columns=["alternatives"], inplace=True)

    df.to_excel(output_file, index=False)
    print(f"Data saved to {output_file}")

# Base query without LIMIT or OFFSET
base_sql_query = """
SELECT questions.id                    AS question_id,
       questions.discipline_name,
       questions.difficulty,
       questions.institute_name,
       questions.publication_year,
       questions.multiple_choice,
       questions.nullified,
       questions.outdated,
       questions.clean_sanitized_statement,
       questions.associated_text,
       questions.alternatives,
       exams.id                        AS exam_id,
       exams.name                      AS exam_name,
       questions_job_roles.id_job_role AS job_role_id,
       questions_subjects.id_subject   AS subject_id,
       questions.id_knowledge_area     AS knowledge_area_id,
       examinations.id_examining_board AS examining_board_id,
       examinations.id_product         AS product_id,
       exams.level                     AS exam_level,
       subjects.name                   as subject,
       examining_boards.name as examining_boards
FROM al_qdb.questions
         JOIN al_qdb.exams_questions ON exams_questions.id_question = questions.id
         JOIN al_qdb.exams ON exams.id = exams_questions.id_exam
         LEFT JOIN al_qdb.questions_job_roles ON questions_job_roles.id_question = questions.id
         LEFT JOIN al_qdb.questions_subjects ON questions_subjects.id_question = questions.id
         left join al_qdb.subjects ON questions_subjects.id_subject = subjects.id
         LEFT JOIN al_qdb.examinations ON examinations.slug = exams.slug_examination
         LEFT join al_qdb.examining_boards on examining_boards.id = examinations.id_examining_board
LIMIT 10000 OFFSET 0;
"""

# Get total count of records (no LIMIT/OFFSET in subquery!)
columns, data = execute_query(base_sql_query)

print(f"Total de registros retornados: {len(data)}")

# Save to Excel
process_and_save_to_excel(columns, data)
