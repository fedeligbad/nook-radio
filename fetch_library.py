import requests
import json
import os

COOKIE = os.environ.get('NETEASE_COOKIE', '')

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Referer': 'https://music.163.com/',
    'Cookie': COOKIE,
}

API_BASE = 'https://music.163.com/api'

print('正在获取用户信息...')
resp = requests.get(f'{API_BASE}/nuser/account/get', headers=HEADERS, timeout=15)
user_data = resp.json()
uid = user_data.get('account', {}).get('id')
nickname = user_data.get('profile', {}).get('nickname', '未知')
print(f'用户: {nickname} (UID: {uid})')

if uid:
    url = f'{API_BASE}/user/playlist'
    params = {'uid': uid, 'limit': 100, 'offset': 0}
    resp = requests.get(url, headers=HEADERS, params=params, timeout=15)
    data = resp.json()
    playlists = data.get('playlist', [])
    print(f'\n找到 {len(playlists)} 个歌单:')
    for p in playlists:
        print(f'  [{p["id"]}] {p["name"]} ({p["trackCount"]}首)')
else:
    print('登录失败，请检查cookie')
    print(json.dumps(user_data, indent=2, ensure_ascii=False)[:500])
