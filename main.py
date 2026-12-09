from fastapi import FastAPI
from lunch_menu.routers import router as api_router
from lunch_menu.mcp_routers import router as mcp_router
from web.router import router as web_router

app = FastAPI(
    title = "Lunch Menu",
    description = "App providing lunch menus for local establishments."
)

app.include_router(api_router, prefix = "/api")
app.include_router(web_router)
app.include_router(mcp_router, prefix = "/mcp", tags = ["MCP"])