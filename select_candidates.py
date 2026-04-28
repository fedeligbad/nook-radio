import requests
import json
import random
from datetime import datetime

LIBRARY_FILE = '/root/music-box/library.json'
COMMENT_FILE = '/root/music-box/live_comment.json'
CANDIDATES_FILE = '/root/music-box/candidates.json'

def get_weather():
    try:
        resp = requests.get('https://wttr.in/Hong+Kong?format=3&lang=zh', timeout=5)
        return resp.text.strip()
    except:
        return '天气未知'

def get_mood():
    try:
        with open(COMMENT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('text', '').strip() or '没有留言，自由发挥'
    except:
        return '没有留言，自由发挥'

def main():
    weather = get_weather()
    mood = get_mood()

    with open(LIBRARY_FILE, 'r', encoding='utf-8') as f:
        library = json.load(f)

    sampled = random.sample(library, min(200, len(library)))
    candidates = [{'id': s['id'], 'name': s['name'], 'artist': s['artist']} for s in sampled]

    output = {
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'weather': weather,
        'mood': mood,
        'total_library': len(library),
        'candidates': candidates
    }

    with open(CANDIDATES_FILE, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f'完成 | 天气：{weather} | 心情：{mood} | 候选{len(candidates)}首')

if __name__ == '__main__':
    main()
