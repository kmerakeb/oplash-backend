# utils/ollama_quiz_generator.py
from ollama import Client

ollama_client = Client()

def generate_questions(topic, difficulty="Medium", num_questions=5):
    prompt = f"""
Generate {num_questions} multiple-choice questions on the topic "{topic}".
Difficulty: {difficulty}
Each question should have:
- A clear question.
- Four answer choices.
- One correct answer.
- An explanation.

Format:
Q: [Question]
A. [Option 1]
B. [Option 2]
C. [Option 3]
D. [Option 4]
Answer: [Correct option letter]
Explanation: [Brief explanation]
"""

    response = ollama_client.chat(model="llama3", messages=[
        {"role": "user", "content": prompt}
    ])
    return response['message']['content']
