"""
WebSocket Router for real-time progress updates
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from .progress_ws import progress_connection_manager, broadcast_progress
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws/progress/{task_id}")
async def websocket_progress(websocket: WebSocket, task_id: str):
    """WebSocket endpoint for real-time progress updates"""
    await progress_connection_manager.connect(task_id, websocket)
    logger.info(f"WebSocket connected: task_id={task_id}")
    
    try:
        while True:
            # Keep connection alive, wait for any client messages
            try:
                data = await websocket.receive_text()
                # Handle ping/pong or client messages if needed
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
            except WebSocketDisconnect:
                break
    finally:
        progress_connection_manager.disconnect(task_id, websocket)
        logger.info(f"WebSocket disconnected: task_id={task_id}")


@router.websocket("/ws/speech/{task_id}")
async def websocket_speech_progress(websocket: WebSocket, task_id: str):
    """WebSocket endpoint for speech script generation progress"""
    await progress_connection_manager.connect(task_id, websocket)
    logger.info(f"Speech WebSocket connected: task_id={task_id}")
    
    try:
        while True:
            try:
                data = await websocket.receive_text()
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
            except WebSocketDisconnect:
                break
    finally:
        progress_connection_manager.disconnect(task_id, websocket)
        logger.info(f"Speech WebSocket disconnected: task_id={task_id}")
