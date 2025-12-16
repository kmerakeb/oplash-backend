# # ai_tutor/llm_service.py

# ai_tutor/llm_service.py
from ollama import Client
import logging

logger = logging.getLogger(__name__)

_client = None

def get_client():
    """Lazy-load Ollama client (prevents schema/Redoc crashes)."""
    global _client
    if _client is None:
        try:
            _client = Client(host='http://localhost:11434')
        except Exception as e:
            logger.error(f"Failed to initialize Ollama client: {e}")
            return None
    return _client


def select_model_based_on_prompt(prompt):
    prompt_lower = prompt.lower()
    
    if any(keyword in prompt_lower for keyword in ["code", "python", "function", "program"]):
        return "codellama:13b"
    elif any(keyword in prompt_lower for keyword in ["quiz", "multiple choice", "mcq", "test"]):
        return "llama3"
    elif any(keyword in prompt_lower for keyword in ["article", "essay", "write about", "explain"]):
        return "mistral:7b-instruct"
    elif any(keyword in prompt_lower for keyword in ["logic", "reasoning", "riddle", "puzzle"]):
        return "zephyr"
    elif any(keyword in prompt_lower for keyword in ["tutor", "explain to a student", "lesson"]):
        return "dolphin-mixtral"
    else:
        return "llama3"


def chat_with_llm(prompt, model=None, history=None):
    """Send prompt to LLM, return the reply content."""
    client = get_client()
    if client is None:
        return "⚠️ AI service unavailable."

    if model is None:
        model = select_model_based_on_prompt(prompt)

    messages = [{"role": "user", "content": prompt}]
    
    if history:
        messages = history + messages

    try:
        response = client.chat(model=model, messages=messages)
        return response['message']['content']
    except Exception as e:
        logger.error(f"LLM chat failed: {e}")
        return "⚠️ Sorry, the AI was unable to respond."



# # shared between other services
# from ollama import Client
# import logging

# logger = logging.getLogger(__name__)
# client = Client(host='http://localhost:11434')

# def chat_with_llm(prompt, model="llama3", history=None):
#     """Send prompt to LLM, return the reply content."""
#     messages = [{"role": "user", "content": prompt}]
    
#     if history:
#         messages = history + messages

#     try:
#         response = client.chat(model=model, messages=messages)
#         return response['message']['content']
#     except Exception as e:
#         logger.error(f"LLM chat failed: {e}")
#         return "⚠️ Sorry, the AI was unable to respond."


# def select_model_based_on_prompt(prompt):
#     prompt_lower = prompt.lower()
    
#     if any(keyword in prompt_lower for keyword in ["code", "python", "function", "program"]):
#         return "codellama:13b"
#     elif any(keyword in prompt_lower for keyword in ["quiz", "multiple choice", "mcq", "test"]):
#         return "llama3"
#     elif any(keyword in prompt_lower for keyword in ["article", "essay", "write about", "explain"]):
#         return "mistral:7b-instruct"
#     elif any(keyword in prompt_lower for keyword in ["logic", "reasoning", "riddle", "puzzle"]):
#         return "zephyr"
#     elif any(keyword in prompt_lower for keyword in ["tutor", "explain to a student", "lesson"]):
#         return "dolphin-mixtral"
#     else:
#         return "llama3"  # default fallback

# def chat_with_llm(prompt, model=None, history=None):
#     """Send prompt to LLM, return the reply content."""
#     if model is None:
#         model = select_model_based_on_prompt(prompt)

#     messages = [{"role": "user", "content": prompt}]
#     if history:
#         messages = history + messages

#     try:
#         response = client.chat(model=model, messages=messages)
#         return response['message']['content']
#     except Exception as e:
#         logger.error(f"LLM chat failed: {e}")
#         return "⚠️ Sorry, the AI was unable to respond."
