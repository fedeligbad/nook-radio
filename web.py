import json
import os
import subprocess
import requests
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DATA_DIR = '/root/music-box'
COOKIE = os.environ.get('NETEASE_COOKIE', '')
API_BASE = 'https://music.163.com/api'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Referer': 'https://music.163.com/',
    'Cookie': COOKIE,
}

@app.get("/")
async def index():
    return FileResponse(f'{DATA_DIR}/index.html')

@app.get("/apple-touch-icon.png")
async def apple_icon():
    return FileResponse(f'{DATA_DIR}/apple-touch-icon.png', media_type='image/png')

@app.get("/icon-v3.png")
async def icon_v3():
    return FileResponse(f'{DATA_DIR}/icon-v3.png', media_type='image/png')

@app.get("/apple-touch-icon-precomposed.png")
async def apple_icon_pre():
    return FileResponse(f'{DATA_DIR}/apple-touch-icon.png', media_type='image/png')

@app.get("/icon-512.png")
async def icon_large():
    return FileResponse(f'{DATA_DIR}/icon-512.png', media_type='image/png')

@app.get("/favicon.ico")
async def favicon():
    return FileResponse(f'{DATA_DIR}/apple-touch-icon.png', media_type='image/png')

@app.get("/api/playlist")
async def get_playlist():
    try:
        with open(f'{DATA_DIR}/today_playlist.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {"playlist": [], "mood": "", "weather": ""}

@app.get("/api/song_url")
async def get_song_url(id: str):
    try:
        resp = requests.get(f'{API_BASE}/song/enhance/player/url',
            headers=HEADERS,
            params={'id': id, 'ids': f'[{id}]', 'br': 320000},
            timeout=10)
        data = resp.json()
        songs = data.get('data', [])
        if songs and songs[0].get('url'):
            return {"url": songs[0]['url']}
        return {"url": None, "error": "无法获取"}
    except Exception as e:
        return {"url": None, "error": str(e)}

@app.get("/api/lyric")
async def get_lyric(id: str):
    try:
        resp = requests.get(f'{API_BASE}/song/lyric',
            headers=HEADERS,
            params={'id': id, 'lv': 1, 'tv': 1},
            timeout=10)
        data = resp.json()
        lrc = data.get('lrc', {}).get('lyric', '')
        tlyric = data.get('tlyric', {}).get('lyric', '')
        return {"lrc": lrc, "tlyric": tlyric}
    except Exception as e:
        return {"lrc": "", "error": str(e)}

@app.get("/api/weather")
async def get_weather():
    try:
        resp = requests.get('https://wttr.in/Hong+Kong?format=%t+%C', timeout=5)
        return {"weather": resp.text.strip()}
    except:
        return {"weather": "27°C"}

@app.post("/api/trigger")
async def trigger_selection():
    try:
        result = subprocess.run(
            ['python3', f'{DATA_DIR}/select_candidates.py'],
            capture_output=True, text=True, timeout=30)
        return {"status": "ok", "message": result.stdout.strip()}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.post("/api/comment")
async def send_comment(request: Request):
    body = await request.json()
    text = body.get('text', '')
    with open(f'{DATA_DIR}/live_comment.json', 'w', encoding='utf-8') as f:
        json.dump({"text": text, "time": datetime.now().isoformat()}, f, ensure_ascii=False)
    # 同步到Supabase moods表
    try:
        SUPA_URL = os.environ.get("SUPABASE_URL", "")
        SUPA_ANON = os.environ.get("SUPABASE_ANON_KEY", "")
        requests.post(
            f"{SUPA_URL}/rest/v1/moods",
            headers={"Authorization": f"Bearer {SUPA_ANON}", "apikey": SUPA_ANON, "Content-Type": "application/json", "Prefer": "return=minimal"},
            json={"text": text, "source": "radio"},
            timeout=5
        )
    except:
        pass
    return {"status": "ok"}

@app.get("/api/search")
async def search_song(q: str):
    try:
        resp = requests.get(f'{API_BASE}/search/get',
            headers=HEADERS,
            params={'s': q, 'type': 1, 'limit': 10},
            timeout=10)
        data = resp.json()
        songs = data.get('result', {}).get('songs', [])
        results = []
        for s in songs:
            artists = ', '.join(a['name'] for a in s.get('artists', []))
            results.append({"id": str(s['id']), "name": s['name'], "artist": artists})
        return {"songs": results}
    except Exception as e:
        return {"songs": [], "error": str(e)}


# === 音频代理（解决HTTP/HTTPS混合内容） ===
from starlette.responses import StreamingResponse
import httpx

@app.get("/api/proxy_audio")
async def proxy_audio(id: str):
    try:
        resp = requests.get(
            f'{API_BASE}/song/enhance/player/url',
            headers=HEADERS,
            params={'id': id, 'ids': f'[{id}]', 'br': 320000},
            timeout=10)
        data = resp.json()
        songs = data.get('data', [])
        if not songs or not songs[0].get('url'):
            return JSONResponse({"error": "no url"}, status_code=404)
        audio_url = songs[0]['url']
        async def stream():
            async with httpx.AsyncClient() as client:
                async with client.stream('GET', audio_url, headers={
                    'User-Agent': 'Mozilla/5.0',
                    'Referer': 'https://music.163.com/'
                }, timeout=60) as r:
                    async for chunk in r.aiter_bytes(8192):
                        yield chunk
        return StreamingResponse(stream(), media_type="audio/mpeg",
            headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=3600"})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/upload-avatar")
async def upload_avatar(request: Request):
    form = await request.form()
    file = form.get("file")
    if file:
        data = await file.read()
        with open("/root/nook-home/avatar.jpg", "wb") as f:
            f.write(data)
        return {"status": "ok", "size": len(data)}
    return {"status": "no file"}

if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8001)
