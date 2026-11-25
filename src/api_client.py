import os

import psycopg2
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

APP_ID = os.getenv("ADZUNA_APP_ID")
APP_KEY = os.getenv("ADZUNA_APP_KEY")

BASE_URL = "https://api.adzuna.com/v1/api/jobs/us/search/"


def search_jobs(keyword, page=1, results_per_page=5):
    params = {
        "app_id": APP_ID,
        "app_key": APP_KEY,
        "results_per_page": results_per_page,
        "what": keyword,
    }

    url = BASE_URL + str(page)

    response = requests.get(url, params=params)
    response.raise_for_status()

    return response.json()


def get_multiple_pages(keyword, num_pages=20, results_per_page=50):
    all_jobs = []

    for page in range(1, num_pages + 1):
        data = search_jobs(
            keyword,
            page=page,
            results_per_page=results_per_page
        )

        all_jobs.extend(data["results"])

    return all_jobs




def clean_job(job):
    area = job.get("location", {}).get("area", [])
    company = job.get("company", {})

    return {
        "job_id": job.get("id"),
        "title": job.get("title"),
        "company": company.get("display_name") or "Unknown",
        "state": area[1] if len(area) > 1 else None,
        "location": job.get("location", {}).get("display_name"),
        "description": job.get("description"),
    }    

data = search_jobs("python", page=1)

print("Total matching jobs:", data["count"])

all_jobs = get_multiple_pages(
    "python",
    num_pages=20,
    results_per_page=50
)

print("Jobs collected:", len(all_jobs))


jobs = []

for job in all_jobs:
    clean = clean_job(job)
    jobs.append(clean)


df = pd.DataFrame(jobs)

connection = psycopg2.connect(
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT")
)


cursor = connection.cursor()


for _, row in df.iterrows():
    cursor.execute("""
        INSERT INTO jobs (
            job_id,
            title,
            company,
            state,
            location,
            description
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (job_id) DO NOTHING
    """, (
        row["job_id"],
        row["title"],
        row["company"],
        row["state"],
        row["location"],
        row["description"]
    ))


connection.commit()

cursor.close()
connection.close()

print("Jobs saved to PostgreSQL!")


print("\nDataFrame:")
print(df)

print("\nShape:")
print(df.shape)

print("\nColumns:")
print(df.columns)

print("\nFirst rows:")
print(df.head())

print("\nJobs by state:")
print(df["state"].value_counts())

print("\nJob titles:")
print(df["title"])

print("\nCalifornia jobs:")
print(df[df["state"] == "California"])
