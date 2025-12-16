#ai_tutor/helpers/format_converstion.py
def format_conversation(messages):
    return "\n".join([f"{msg.role}: {msg.content}" for msg in messages])
