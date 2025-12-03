
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.schemas.cellsheet import WriteResponse,AIResponse, InferBulkResponse, InferBulkRequest
from typing import List
from app.services import cellsheet
from app.utils.websocket_manager import manager
from app.utils import tts
import json
import asyncio
from collections import deque
from typing import Deque, Dict, Tuple, Optional


router = APIRouter(
    tags=["Cellsheet"],
    prefix='/cellsheet'
)

@router.post("/write")
def write_endpoint(text: str) -> WriteResponse:
    rewritten = cellsheet.write(text)    
    return WriteResponse(rewritten=rewritten)

@router.post("/infer", response_model=InferBulkResponse)
def infer_endpoint(req: InferBulkRequest):
    inferred = cellsheet.infer(req)
    return InferBulkResponse(inferences=inferred)

@router.post("/ai", response_model=AIResponse)
def ai_endpoint(prompt: str, content: str = "") -> AIResponse:
    result = cellsheet.ai_function(prompt, content)
    return AIResponse(result=result)


@router.websocket("/ws/interpret-throttled")
async def websocket_throttled(websocket: WebSocket):
    await manager.connect(websocket)
    
    last_process_time = 0
    throttle_interval = 2.0 
    
    try:
        while True:
            data = await websocket.receive_text()
            frame_data = json.loads(data)
            
            current_time = frame_data.get("timestamp", 0)
            
  
            if current_time - last_process_time < throttle_interval:
                continue
            
            last_process_time = current_time
            
            image_base64 = frame_data.get("image")
            
            if not image_base64:
                continue
            
            if "base64," in image_base64:
                image_base64 = image_base64.split("base64,")[1]
            

            asyncio.create_task(
                process_and_send(image_base64, websocket, current_time)
            )
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        _cleanup_state(websocket)
    except Exception as e:
        print(f"Error: {e}")
        manager.disconnect(websocket)
        _cleanup_state(websocket)


def is_valid_sign_language(interpretation: str) -> bool:
    """
    Check if the interpretation actually identified a sign language gesture.
    Returns False if it's an error message, unclear, or no sign detected.
    """
    if not interpretation or not interpretation.strip():
        return False
    
    interpretation_lower = interpretation.lower().strip()
    
    invalid_phrases = [
        "i can't",
        "i cannot",
        "unable to",
        "no sign",
        "no gesture",
        "cannot identify",
        "unclear",
        "not visible",
        "can't see",
        "no hand",
        "no sign language",
        "i don't see",
        "i do not see",
        "nothing",
        "none",
        "error"
    ]
    
    
    for phrase in invalid_phrases:
        if phrase in interpretation_lower:
            return False
    

    if len(interpretation.strip()) < 2:
        return False
    
    return True


_connection_state: Dict[int, Dict[str, object]] = {}


def _get_state(websocket: WebSocket) -> Dict[str, object]:
    key = id(websocket)
    state = _connection_state.get(key)
    if state is None:
        state = {
            "queue": deque(),
            "worker": None,             
            "version": 0                
        }
        _connection_state[key] = state
    return state


async def _audio_worker(websocket: WebSocket):
    state = _get_state(websocket)
    queue: Deque[Tuple[str, bool, float]] = state["queue"] 

    while queue:
        interpretation, is_valid, ts = queue.pop() 
        started_version: int = state["version"]

        audio_base64: Optional[str] = None
        if is_valid:
            try:
                audio_base64 = await tts.text_to_speech(interpretation)
            except Exception as tts_error:
                print(f"TTS failed: {tts_error}")
                audio_base64 = None

       
        if started_version != state["version"]:
            continue

        await manager.send_message({
            "success": True,
            "interpretation": interpretation,
            "is_valid_sign": is_valid,
            "audio": audio_base64,
            "audio_format": "mp3" if audio_base64 else None,
            "timestamp": ts
        }, websocket)

    # drain complete; clear worker handle
    state["worker"] = None


def _enqueue_audio_message(websocket: WebSocket, interpretation: str, is_valid: bool, timestamp: float):
    state = _get_state(websocket)
    queue: Deque[Tuple[str, bool, float]] = state["queue"]  # type: ignore[assignment]
    queue.append((interpretation, is_valid, timestamp))
    # bump version to invalidate any in-flight generation so newest wins
    state["version"] = int(state["version"]) + 1  # type: ignore[assignment]

    # start worker if not running
    if state["worker"] is None:
        task = asyncio.create_task(_audio_worker(websocket))
        state["worker"] = task


def _cleanup_state(websocket: WebSocket):
    key = id(websocket)
    state = _connection_state.get(key)
    if not state:
        return
    worker: Optional[asyncio.Task] = state.get("worker")  # type: ignore[assignment]
    if worker and not worker.done():
        worker.cancel()
    _connection_state.pop(key, None)


async def process_and_send(image_base64: str, websocket: WebSocket, timestamp: float):
    try:
        response = await asyncio.to_thread(
            cellsheet.client.chat.completions.create,
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Identify the sign language gesture in this image. Be concise."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=100
        )
        interpretation = response.choices[0].message.content.strip()
        is_valid = is_valid_sign_language(interpretation)
        if not is_valid:
            print(f"No valid sign language detected: {interpretation}")
        _enqueue_audio_message(websocket, interpretation, is_valid, timestamp)
        
    except Exception as e:
        await manager.send_message({
            "error": str(e),
            "success": False
        }, websocket)

