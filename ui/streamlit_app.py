from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from app.audit import AuditLogger
from app.parser import extract_text_from_bytes, split_into_sections
from app.scorer import score_resume_against_jd

st.set_page_config(page_title="Resume Scanner", layout="wide")
st.title("Resume Scanner")
audit_logger = AuditLogger()

uploaded = st.file_uploader("Upload Resume", type=["pdf", "docx", "txt", "md"])
jd_text = st.text_area("Job Description", height=180)
must_have_raw = st.text_input("Must-Have Skills (comma-separated)")
use_embeddings = st.checkbox("Enable sentence-transformers (with TF-IDF fallback)", value=False)

if st.button("Scan Resume", type="primary") and uploaded and jd_text.strip():
    text = extract_text_from_bytes(uploaded.getvalue(), uploaded.name)
    sections = split_into_sections(text)
    skills = [s.strip() for s in must_have_raw.split(",") if s.strip()]
    res = score_resume_against_jd(
        resume_text=text,
        job_description=jd_text,
        must_have_skills=skills,
        enable_embeddings=use_embeddings,
    )
    audit_logger.log_scan(
        resume_text=text,
        job_description=jd_text,
        result=res,
        backend=res["backend"],
        metadata={"ui": "streamlit", "filename": uploaded.name},
    )
    st.metric("Overall", f"{res['overall_score']}%")
    st.write(f"Sections: {', '.join(sections.keys())} | Matched: {', '.join(res['matched_terms'])}")

log_path = Path("logs/scans.jsonl")
if log_path.exists():
    st.json([json.loads(x) for x in log_path.read_text(encoding="utf-8").splitlines()[-5:]])
