from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import json
import httpx
import uuid

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

players = {}  # id → websocket


# ============================================================
# ASTEROIDES NASA
# ============================================================
@app.get("/asteroids")
async def get_asteroids():
    url = "https://ssd-api.jpl.nasa.gov/cad.api?dist-max=0.05&sort=date&limit=10"
    async with httpx.AsyncClient() as client:
        r = await client.get(url)
    return JSONResponse(r.json())


# ============================================================
# PÁGINAS
# ============================================================
@app.get("/controller")
def controller_page():
    return FileResponse("static/controller.html")


@app.get("/display")
def display_page():
    return FileResponse("static/display.html")


# ============================================================
# WEBSOCKETS
# ============================================================
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()

    # Primer mensaje siempre indica el tipo
    try:
        client_id = await ws.receive_text()
    except:
        return

    if client_id == "new":
        client_id = str(uuid.uuid4())[:8]

    players[client_id] = ws
    print(f"📡 Cliente conectado: {client_id}")
    # Enviar al cliente su ID
    await ws.send_text(json.dumps({
        "type": "id",
        "id": client_id
    }))


    try:
        while True:
            raw = await ws.receive_text()

            try:
                data = json.loads(raw)
            except:
                print("⚠ JSON inválido recibido, ignorando:", raw)
                continue

            # Siempre agregar ID
            data["id"] = client_id

            # Validación mínima
            if "type" not in data:
                print("⚠ Mensaje sin 'type':", data)
                continue

            await broadcast(data)

    except Exception as e:
        print("WS error:", e)
    finally:
        # Limpieza segura
        if client_id in players:
            del players[client_id]
        print(f"❌ Cliente desconectado: {client_id}")


# ============================================================
# BROADCAST
# ============================================================
async def broadcast(data):
    remove = []
    for cid, socket in players.items():
        try:
            await socket.send_text(json.dumps(data))
        except:
            remove.append(cid)

    # Limpiar desconectados
    for cid in remove:
        if cid in players:
            del players[cid]
            print(f"🧹 Eliminado cliente inactivo: {cid}")
