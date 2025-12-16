# exam_management/utils/session_key.py
def get_answer_session_key(question_id):
    key = f'answer_{str(question_id)}'
    print(f"🔑 Using session key: {key}")
    return key


