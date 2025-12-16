# exam_management/utils/parser.py
import re

def parse_generated_questions(text):
    pattern = re.compile(
        r"Q: (.*?)\nA\. (.*?)\nB\. (.*?)\nC\. (.*?)\nD\. (.*?)\nAnswer: ([A-D])\nExplanation: (.*?)(?=\nQ:|\Z)",
        re.DOTALL
    )
    matches = pattern.findall(text)

    questions = []
    for match in matches:
        question, a, b, c, d, correct, explanation = match
        options = [a.strip(), b.strip(), c.strip(), d.strip()]
        correct_index = "ABCD".index(correct.strip())

        questions.append({
            "question": question.strip(),
            "options": options,
            "correct_index": correct_index,
            "explanation": explanation.strip()
        })

    return questions
