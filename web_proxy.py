# 音频代理补丁 - 追加到web.py
from starlette.responses import StreamingResponse
import httpx

@app.get("/api/proxy_audio")
async def proxy_audio(id: str):
    """代理音频流，解决HTTPS混合内容问题"""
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
        
        # 流式代理音频
        async def stream():
            async with httpx.AsyncClient() as client:
                async with client.stream('GET', audio_url, headers={
                    'User-Agent': 'Mozilla/5.0',
                    'Referer': 'https://music.163.com/'
                }, timeout=30) as r:
                    async for chunk in r.aiter_bytes(8192):
                        yield chunk
        
        return StreamingResponse(stream(), media_type="audio/mpeg",
            headers={"Accept-Ranges": "bytes", "Cache-Control": "public, max-age=3600"})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
