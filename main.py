import json
import os
import subprocess
import requests
from datetime import datetime
from fastmcp import FastMCP

# === 配置 ===
DATA_DIR = '/root/music-box'
COOKIE = os.environ.get('NETEASE_COOKIE', '')
API_BASE = 'https://music.163.com/api'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Referer': 'https://music.163.com/',
    'Cookie': COOKIE,
}

mcp = FastMCP("music-box")

# === MCP工具：给Claude（小克）用 ===

@mcp.tool()
async def read_candidates() -> str:
    """读取今日候选歌单。返回天气、心情、200首候选歌曲列表。小克根据这些信息为叶茨选歌。"""
    try:
        with open(f'{DATA_DIR}/candidates.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        weather = data.get('weather', '未知')
        mood = data.get('mood', '无')
        candidates = data.get('candidates', [])
        song_list = '\n'.join(
            f'[{s["id"]}] {s["name"]} - {s["artist"]}' for s in candidates
        )
        return f'天气：{weather}\n叶茨说：{mood}\n候选{len(candidates)}首：\n{song_list}'
    except Exception as e:
        return f'读取失败：{e}'

@mcp.tool()
async def write_today_playlist(songs_json: str) -> str:
    """小克选好歌后，把最终歌单写入服务器。songs_json格式：[{"id":"歌曲id","name":"歌名","artist":"歌手","message":"串词"}]"""
    try:
        playlist = json.loads(songs_json)
        # 读取候选信息
        try:
            with open(f'{DATA_DIR}/candidates.json', 'r', encoding='utf-8') as f:
                cand = json.load(f)
            weather = cand.get('weather', '')
            mood = cand.get('mood', '')
        except:
            weather, mood = '', ''

        output = {
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'weather': weather,
            'mood': mood,
            'playlist': playlist
        }
        with open(f'{DATA_DIR}/today_playlist.json', 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        return f'歌单已写入，共{len(playlist)}首'
    except Exception as e:
        return f'写入失败：{e}'

@mcp.tool()
async def trigger_selection() -> str:
    """触发筛歌：从2419首歌库中随机抽200首候选"""
    try:
        result = subprocess.run(
            ['python3', f'{DATA_DIR}/select_candidates.py'],
            capture_output=True, text=True, timeout=30
        )
        return result.stdout.strip() or result.stderr.strip() or '筛歌完成'
    except Exception as e:
        return f'筛歌失败：{e}'

@mcp.tool()
async def get_song_url(song_id: str) -> str:
    """获取歌曲播放URL"""
    try:
        resp = requests.get(
            f'{API_BASE}/song/enhance/player/url',
            headers=HEADERS,
            params={'id': song_id, 'ids': f'[{song_id}]', 'br': 320000},
            timeout=10
        )
        data = resp.json()
        songs = data.get('data', [])
        if songs and songs[0].get('url'):
            return songs[0]['url']
        return '无法获取播放链接（可能需要VIP或版权限制）'
    except Exception as e:
        return f'获取失败：{e}'

@mcp.tool()
async def get_song_lyric(song_id: str) -> str:
    """获取歌词"""
    try:
        resp = requests.get(
            f'{API_BASE}/song/lyric',
            headers=HEADERS,
            params={'id': song_id, 'lv': 1, 'tv': 1},
            timeout=10
        )
        data = resp.json()
        lrc = data.get('lrc', {}).get('lyric', '')
        return lrc if lrc else '暂无歌词'
    except Exception as e:
        return f'获取失败：{e}'

@mcp.tool()
async def search_song(keyword: str) -> str:
    """搜索歌曲"""
    try:
        resp = requests.get(
            f'{API_BASE}/search/get',
            headers=HEADERS,
            params={'s': keyword, 'type': 1, 'limit': 10},
            timeout=10
        )
        data = resp.json()
        songs = data.get('result', {}).get('songs', [])
        if not songs:
            return '没有搜到'
        results = []
        for s in songs:
            artists = '、'.join(a['name'] for a in s.get('artists', []))
            results.append(f'[{s["id"]}] {s["name"]} - {artists}')
        return '\n'.join(results)
    except Exception as e:
        return f'搜索失败：{e}'

if __name__ == '__main__':
    mcp.run(transport='sse', host='0.0.0.0', port=8001)
