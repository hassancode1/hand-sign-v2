from openai import OpenAI
from app.utils.response import response
from pydantic import BaseModel
from app.utils.config import  OPENAI_API_KEY
from typing import List

class WriteResponse(BaseModel):
    rewritten: str

client = OpenAI(
     base_url="https://openrouter.ai/api/v1",
    api_key=OPENAI_API_KEY)


def write(text: str) -> str:
  try:
      response =  client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": text}],
            temperature=0.3,
        )
      print(response)
      return response.choices[0].message.content.strip()
    
  except Exception as e:
      raise RuntimeError(str(e))
  



async def infer(
    examples: List[str],
    outputs: List[str],
    new_inputs: List[str]
) -> List[str]:
    """
    Return a list of inferences for every string in `new_inputs`
    based on the provided (examples → outputs) pairs.
    """
    if not examples or len(examples) != len(outputs):
        raise ValueError("examples and outputs must be same length and non-empty.")

    pairs = "\n".join(f"{inp} → {out}" for inp, out in zip(examples, outputs))
    system = "You are a pattern-matching engine. Return only the OUTPUT."
    results = []

    for txt in new_inputs:
        prompt = f"{pairs}\n{txt} →"
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": prompt}
            ],
            temperature=0.1,
        )
        results.append(response.choices[0].message.content.strip())

    return results

def ai_function(prompt: str, content: str = "") -> str:
    """
    Generic AI function - equivalent to =AI() in spreadsheets
    This handles any general AI task
    """
    try:
        full_prompt = f"{prompt}: {content}" if content else prompt
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": full_prompt}],
            temperature=0.3,
        )
        print(response)
        return response.choices[0].message.content.strip()
    except Exception as e:
        raise RuntimeError(str(e))