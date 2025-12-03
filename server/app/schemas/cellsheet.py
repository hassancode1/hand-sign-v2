from pydantic import BaseModel
from typing import List

class WriteResponse(BaseModel):
    rewritten: str


class InferResponse(BaseModel):
    inferred: str

class AIResponse(BaseModel):
    result: str


class InferBulkRequest(BaseModel):
    examples: List[str]
    outputs:  List[str]
    new_inputs: List[str] 

class InferBulkResponse(BaseModel):
    inferences: List[str]