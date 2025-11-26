from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import httpx

app = FastAPI()

# Servir archivos estáticos (HTML)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ====================================
#   ENDPOINT NASA: SB Close Approach
# ====================================
@app.get("/asteroids")
async def get_asteroids():
    url = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=0.05&sort=date&limit=10"
    async with httpx.AsyncClient() as client:
        r = await client.get(url)
    return JSONResponse(r.json())


# ====================================
#   Páginas
# ====================================
@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/controller")
def controller_page():
    return FileResponse("static/controller.html")

@app.get("/display")
def display_page():
    return FileResponse("static/display.html")


# ====================================
#   WebSocket para celular → display
# ====================================
clients = set()

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)

    try:
        while True:
            msg = await ws.receive_text()
            for c in clients:
                if c != ws:
                    await c.send_text(msg)
    except:
        pass
    finally:
        clients.remove(ws)
