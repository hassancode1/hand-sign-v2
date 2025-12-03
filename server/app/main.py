from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.apis.cellsheet import router as cellsheet_router
from pydantic import BaseModel

app = FastAPI(
    title="Cellsheet API",
    description="API for Cellsheet with WebSocket support for sign language interpretation"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all HTTP headers
)

app.include_router(cellsheet_router)


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Cellsheet API",
        "docs": "/docs",
        "websocket_endpoint": "/cellsheet/ws/interpret-throttled"
    }


@app.get("/routes")
async def list_routes():
    """List all registered routes"""
    routes = []
    for route in app.routes:
        route_info = {
            "path": route.path,
            "methods": getattr(route, "methods", None),
            "name": getattr(route, "name", None),
        }
        # For WebSocket routes
        if hasattr(route, "endpoint") and hasattr(route.endpoint, "__name__"):
            route_info["endpoint"] = route.endpoint.__name__
        routes.append(route_info)
    return {"routes": routes}

