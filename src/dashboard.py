import os
import psycopg2
from dotenv import load_dotenv

import streamlit as st
import pandas as pd
load_dotenv()

st.set_page_config(page_title="Job Market Intelligence", layout="wide")

st.title("🇺🇸 Python Job Market Intelligence")
st.write("Explore the most requested skills in Python job postings across the United States.")


# Load analyzed data
skills = pd.read_csv("data/skill_summary.csv")
state_skills = pd.read_csv("data/skills_by_state.csv")

# Show total jobs analyzed
connection = psycopg2.connect(
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT")
)

cursor = connection.cursor()
cursor.execute("SELECT COUNT(*) FROM jobs")

total_jobs = cursor.fetchone()[0]

cursor.close()
connection.close()

st.metric("Total Jobs Analyzed", total_jobs)


st.subheader("Most Requested Skills")

st.bar_chart(
    skills.set_index("skill")["job_count"]
)


st.subheader("Explore Skills by State")

# Get available states
states = sorted(state_skills["state"].dropna().unique())

# State selector
selected_state = st.selectbox(
    "Select a State",
    states
)

# Filter data
filtered_data = state_skills[
    state_skills["state"] == selected_state
]


# State metrics
total_jobs = filtered_data["total_jobs_in_state"].iloc[0]
total_skills = len(filtered_data)
top_skill = filtered_data.sort_values(
    "percentage", ascending=False
).iloc[0]

col1, col2, col3 = st.columns(3)

col1.metric("Jobs in State", int(total_jobs))
col2.metric("Skills Identified", total_skills)
col3.metric("Top Skill", top_skill["skill"])


# Show selected state's skills
st.bar_chart(
    filtered_data.set_index("skill")["percentage"]
)

st.subheader("Compare States")

selected_states = st.multiselect(
    "Choose states to compare",
    states,
    default=["Texas", "California"]
)

comparison_data = state_skills[
    state_skills["state"].isin(selected_states)
]


# Keep only the top 10 skills per state
comparison_data = (
    comparison_data
    .sort_values("percentage", ascending=False)
    .groupby("state")
    .head(10)
)

# Create a clearer comparison chart
comparison_pivot = comparison_data.pivot(
    index="skill",
    columns="state",
    values="percentage"
).fillna(0)

st.bar_chart(comparison_pivot)
