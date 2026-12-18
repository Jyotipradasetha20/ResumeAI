import re
import joblib
import pandas as pd

from pathlib import Path
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity


# Locate saved ML models
BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR.parent / "ML" / "saved_models"


# Load trained models
classifier = joblib.load(MODEL_DIR / "resume_classifier_pipeline.pkl")

job_recommender = joblib.load(MODEL_DIR / "job_recommender.pkl")

skill_dictionary = joblib.load(MODEL_DIR / "skill_dictionary.pkl")


# Get recommendation components
job_vectorizer = job_recommender["vectorizer"]
job_matrix = job_recommender["job_matrix"]
jobs_df = job_recommender["jobs_df"]


# Resume cleaning function
def clean_resume(text):

    text = str(text).lower()

    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"http\S+|www\S+", " ", text)
    text = re.sub(r"\S+@\S+", " ", text)

    text = re.sub(r"[^a-z0-9+#./\s-]", " ", text)

    words = text.split()

    words = [
        word for word in words if word not in ENGLISH_STOP_WORDS or word in ["c", "r"]
    ]

    return " ".join(words)


# Extract skills from resume
def extract_skills(text):

    text = str(text).lower()

    found_skills = []

    for skill in skill_dictionary:

        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"

        if re.search(pattern, text):
            found_skills.append(skill)

    return sorted(set(found_skills))


# Predict resume category
def predict_category(resume_text):

    cleaned_text = clean_resume(resume_text)

    prediction = classifier.predict([cleaned_text])

    return str(prediction[0])


# Recommend matching jobs
def recommend_jobs(resume_text, top_n=5):

    cleaned_text = clean_resume(resume_text)

    resume_vector = job_vectorizer.transform([cleaned_text])

    scores = cosine_similarity(resume_vector, job_matrix).flatten()

    recommendations = jobs_df.copy()

    recommendations["Match_Score"] = scores * 100

    recommendations = recommendations.sort_values(by="Match_Score", ascending=False)

    return recommendations.head(top_n)


# Complete resume analysis
def analyze_resume(resume_text, top_n=5):

    category = predict_category(resume_text)

    skills = extract_skills(resume_text)

    recommendations = recommend_jobs(resume_text, top_n)

    results = []

    for _, job in recommendations.iterrows():

        required_skills = extract_skills(job["Required_Skills"])

        missing_skills = sorted(set(required_skills) - set(skills))

        results.append(
            {
                "job_title": str(job["Job_Title"]),
                "category": str(job["Category"]),
                "required_skills": required_skills,
                "missing_skills": missing_skills,
                "match_score": round(float(job["Match_Score"]), 2),
            }
        )

    return {
        "predicted_category": category,
        "resume_skills": skills,
        "recommendations": results,
    }
