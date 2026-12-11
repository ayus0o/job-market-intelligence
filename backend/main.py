
import os
import re

import psycopg2
import pandas as pd

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware


SKILLS = {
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


app = FastAPI(
    title="Job Market Intelligence API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT")
    )


def load_jobs():
    connection = get_db_connection()

    try:
        df = pd.read_sql_query(
            """
            SELECT job_id, title, company, state, description
            FROM jobs
            """,
            connection
        )
    finally:
        connection.close()

    if df.empty:
        raise HTTPException(
            status_code=503,
            detail="No jobs available."
        )

    df["text_to_search"] = (
        df["title"].fillna("") + " " +
        df["description"].fillna("")
    )

    for skill, pattern in SKILLS.items():
        df[skill] = df["text_to_search"].apply(
            lambda text: bool(
                re.search(pattern, str(text), flags=re.IGNORECASE)
            )
        )

    df = df[
        df["state"].notna() &
        (df["state"].str.strip() != "") &
        (df["state"].str.strip().str.lower() != "nan")
    ].copy()

    return df


def get_skill_results(df):
    skill_counts = df[list(SKILLS)].sum().sort_values(
        ascending=False
    )

    results = pd.DataFrame({
        "skill": skill_counts.index,
        "job_count": skill_counts.values
    })

    results["percentage"] = (
        results["job_count"] / len(df) * 100
    ).round(1)

    return results


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "Job Market Intelligence API"
    }


@app.get("/api/overview")
def overview():
    df = load_jobs()
    summary = get_skill_results(df)

    top_skill = summary.iloc[0]

    return {
        "total_jobs": int(
            pd.read_sql_query(
                "SELECT COUNT(*) AS total FROM jobs",
                get_db_connection()
            ).iloc[0]["total"]
        ),
        "states_covered": int(df["state"].nunique()),
        "total_skills": int(
            (summary["job_count"] > 0).sum()
        ),
        "top_skill": str(top_skill["skill"]),
        "top_skill_count": int(top_skill["job_count"]),
        "top_skill_percentage": float(top_skill["percentage"]),
        "data_source": "Adzuna",
        "search_keyword": "Python"
    }


@app.get("/api/skills")
def skills(limit: int = Query(default=20, ge=1, le=100)):
    df = load_jobs()
    summary = get_skill_results(df)

    summary = summary[
        summary["job_count"] > 0
    ].head(limit)

    return summary.to_dict(orient="records")


@app.get("/api/states")
def states():
    df = load_jobs()

    df["has_matching_skill"] = df[list(SKILLS)].any(axis=1)

    result = (
        df.groupby("state")
        .agg(
            total_jobs=("job_id", "nunique"),
            matching_jobs=("has_matching_skill", "sum")
        )
        .reset_index()
    )

    result["matching_percentage"] = (
        result["matching_jobs"] /
        result["total_jobs"] * 100
    ).round(1)

    return result.to_dict(orient="records")


@app.get("/api/states/{name}")
def state_detail(name: str):
    df = load_jobs()

    state_data = df[
        df["state"].str.casefold() == name.casefold()
    ].copy()

    if state_data.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for {name}"
        )

    summary = get_skill_results(state_data)

    summary = summary[
        summary["job_count"] > 0
    ].sort_values("job_count", ascending=False)

    return {
        "state": str(state_data.iloc[0]["state"]),
        "total_jobs": int(state_data["job_id"].nunique()),
        "matching_jobs": int(
            state_data[list(SKILLS)].any(axis=1).sum()
        ),
        "matching_percentage": round(
            state_data[list(SKILLS)].any(axis=1).mean() * 100,
            1
        ),
        "skills": summary.to_dict(orient="records")
    }


@app.get("/api/filters")
def filters():
    df = load_jobs()

    return {
        "skills": sorted(SKILLS.keys()),
        "states": sorted(df["state"].unique().tolist())
    }
