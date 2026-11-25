
import os
import re

import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()

# Connect to PostgreSQL
connection = psycopg2.connect(
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT")
)

query = """
SELECT job_id, title, company, state, description
FROM jobs
"""

try:
    df = pd.read_sql_query(query, connection)
finally:
    connection.close()

if df.empty:
    print("No jobs found in the database.")
    raise SystemExit

# Skills and their matching patterns
skills = {
    "Python": r"\bPython\b",
    "SQL": r"\bSQL\b",
    "Java": r"\bJava\b",
    "JavaScript": r"\bJavaScript\b",
    "TypeScript": r"\bTypeScript\b",
    "C++": r"(?<!\w)C\+\+(?!\w)",
    "C#": r"(?<!\w)C#(?!\w)",
    ".NET": r"(?<!\w)\.NET\b",
    "AWS": r"\bAWS\b",
    "Azure": r"\bAzure\b",
    "Google Cloud": r"\bGoogle Cloud(?: Platform)?\b",
    "Docker": r"\bDocker\b",
    "Kubernetes": r"\bKubernetes\b",
    "Git": r"\bGit\b",
    "Linux": r"\bLinux\b",
    "Pandas": r"\bPandas\b",
    "NumPy": r"\bNumPy\b",
    "React": r"\bReact\b",
    "Node.js": r"\bNode(?:\.js|JS)\b",
    "Django": r"\bDjango\b",
    "Flask": r"\bFlask\b",
    "FastAPI": r"\bFastAPI\b",
    "PostgreSQL": r"\bPostgreSQL\b",
    "MySQL": r"\bMySQL\b",
    "MongoDB": r"\bMongoDB\b",
    "REST API": r"\bREST(?:ful)? APIs?\b",
    "Machine Learning": r"\bMachine Learning\b",
    "Data Analysis": r"\bData Analysis\b",
    "Excel": r"\bExcel\b",
    "Power BI": r"\bPower BI\b",
    "Tableau": r"\bTableau\b",
    "Spark": r"\bSpark\b",
    "Terraform": r"\bTerraform\b",
}

# Combine title and description
df["text_to_search"] = (
    df["title"].fillna("") + " " +
    df["description"].fillna("")
)

# Check whether each job mentions each skill
for skill, pattern in skills.items():
    df[skill] = df["text_to_search"].apply(
        lambda text: bool(
            re.search(pattern, str(text), flags=re.IGNORECASE)
        )
    )

# Overall skill analysis
skill_counts = df[list(skills)].sum().sort_values(
    ascending=False
)

results = pd.DataFrame({
    "skill": skill_counts.index,
    "job_count": skill_counts.values
})

results["percentage"] = (
    results["job_count"] / len(df) * 100
).round(1)

# Skill analysis by state
state_skill_counts = df.groupby("state")[list(skills)].sum()
state_job_counts = df.groupby("state").size()

state_results = (
    state_skill_counts
    .stack()
    .reset_index()
)

state_results.columns = ["state", "skill", "job_count"]

state_results["total_jobs_in_state"] = (
    state_results["state"].map(state_job_counts)
)

state_results["percentage"] = (
    state_results["job_count"] /
    state_results["total_jobs_in_state"] * 100
).round(1)

state_results = state_results[
    state_results["job_count"] > 0
].sort_values(
    ["state", "job_count"],
    ascending=[True, False]
)

# Save results
os.makedirs("data", exist_ok=True)

results.to_csv("data/skill_summary.csv", index=False)
state_results.to_csv("data/skills_by_state.csv", index=False)

# Display results
print(f"\nTotal jobs analyzed: {len(df)}")

print("\nMost requested skills:")
print(
    results[results["job_count"] > 0]
    .to_string(index=False)
)

print("\nMost requested skills by state:")
print(state_results.to_string(index=False))

print("\nAnalysis complete!")
print("Saved: data/skill_summary.csv")
print("Saved: data/skills_by_state.csv")
