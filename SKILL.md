# IELTS Reading App Skill

This project follows [IELTS_READING_APP_SKILL_GUIDE.md](/C:/Working/IELTSApp/IELTS_READING_APP_SKILL_GUIDE.md).

Use this app as a personal IELTS Reading workspace:

- FastAPI backend owns Supabase, Groq, and dictionary access.
- Streamlit frontend calls FastAPI only.
- Supabase stores articles, dictionary cache, AI analysis jobs, vocabulary, review history, and progress.
- Dictionary definitions are the source of truth; Groq is used for context, examples, paraphrases, and article analysis.
