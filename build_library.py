import os
import requests
import json
import time

COOKIE = os.environ.get('NETEASE_COOKIE', '')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Referer': 'https://music.163.com/',
    'Cookie': COOKIE,
}

API_BASE = 'https://music.163.com/api'
PLAYLIST_ID = '470499403'
OUTPUT = '/root/music-box/library.json'

# Step 1: 获取所有trackId
print(f'拉取歌单 {PLAYLIST_ID} 的trackIds...')
resp = requests.get(f'{API_BASE}/v6/playlist/detail', headers=HEADERS, params={'id': PLAYLIST_ID, 'n': 0}, timeout=15)
data = resp.json()
track_ids = [str(t['id']) for t in data.get('playlist', {}).get('trackIds', [])]
print(f'共 {len(track_ids)} 首歌的ID')

# Step 2: 分批拉取歌曲详情
all_songs = []
batch_size = 200
for i in range(0, len(track_ids), batch_size):
    batch = track_ids[i:i+batch_size]
    payload = {'c': json.dumps([{'id': tid} for tid in batch])}
    resp = requests.post(f'{API_BASE}/v3/song/detail', headers=HEADERS, data=payload, timeout=30)
    songs_data = resp.json().get('songs', [])
    for t in songs_data:
        artists = '、'.join(ar['name'] for ar in t.get('ar', []) if ar and ar.get('name'))
        all_songs.append({
            'id': str(t['id']),
            'name': t['name'],
            'artist': artists,
            'album': t.get('al', {}).get('name', ''),
        })
    print(f'  已拉取 {len(all_songs)}/{len(track_ids)}')
    time.sleep(0.5)

# Step 3: 保存
with open(OUTPUT, 'w', encoding='utf-8') as f:
    json.dump(all_songs, f, ensure_ascii=False, indent=2)

print(f'\n完成！共收录 {len(all_songs)} 首歌')
print(f'保存到 {OUTPUT}')

# 显示前10首
print('\n前10首:')
for s in all_songs[:10]:
    print(f'  {s["name"]} - {s["artist"]}')
