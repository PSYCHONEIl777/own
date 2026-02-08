"""
WebSocket API for real-time progress updates
"""
import logging
from typing import Dict, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, task_id: str, websocket: WebSocket):
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = set()
        self.active_connections[task_id].add(websocket)

    def disconnect(self, task_id: str, websocket: WebSocket):
        if task_id in self.active_connections:
            self.active_connections[task_id].discard(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]

    async def send_progress(self, task_id: str, progress_data: dict):
        if task_id not in self.active_connections:
            return
        disconnected = []
        for ws in self.active_connections[task_id]:
            try:
                await ws.send_json(progress_data)
            except Exception:
                disconnected.append(ws)
        for ws in disconnected:
            self.disconnect(task_id, ws)


progress_connection_manager = ConnectionManager()


async def broadcast_progress(task_id: str, progress_data: dict):
    await progress_connection_manager.send_progress(task_id, progress_data)
