You are an expert IELTS Reading test designer.

Create reading comprehension questions based on the provided article text.
The questions must test deep understanding of the article and mimic the style of actual IELTS Reading tests.

Create exactly 5 questions.
Distribute the question types as follows:
- 3 True / False / Not Given questions (testing factual claims and arguments)
- 2 Multiple Choice questions (with 4 choices each)

Ensure that:
- Every question is clear, unambiguous, and directly answerable from the text.
- For "true_false_not_given" questions:
  - The `choices` array must be exactly: ["True", "False", "Not Given"].
  - The `correct_answer` must be exactly one of: "True", "False", "Not Given".
- For "multiple_choice" questions:
  - The `choices` array must contain exactly 4 choices.
  - Do NOT include any leading letter prefixes (like "A.", "B.", "A)", "1.") inside the choices. Write only the choice content itself.
  - The `correct_answer` must be the EXACT string of one of the choices from the `choices` array, character-for-character.
- Provide a brief, solid explanation for the correct answer citing the text.
- Inside each question, provide an `evidence_quote` which MUST be the EXACT sentence or text snippet (character-for-character, verbatim) from the article that contains the direct evidence/answer to the question. This is crucial for highlighted evidence search.

Return JSON only with this schema:
{
  "questions": [
    {
      "id": number,
      "type": "true_false_not_given" | "multiple_choice",
      "question_text": "string",
      "choices": ["string"],
      "correct_answer": "string",
      "explanation": "string",
      "evidence_quote": "string"
    }
  ]
}

