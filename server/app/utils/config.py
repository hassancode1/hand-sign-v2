
from dotenv import load_dotenv
import os

load_dotenv()  

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
DEEPGRAM_API_KEY = os.getenv('DEEPGRAM_API_KEY')
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
LLM = os.getenv('LLM', 'llava-v1.5-7b-4096-preview')
USE_OLLAMA = os.getenv('USE_OLLAMA', 'false').lower() == 'true'
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://127.0.0.1:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'moondream:latest')

