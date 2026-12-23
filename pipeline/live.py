"""比對公開站的資料版本；內容相同時，備援排程不必重複提交與部署。"""
import json,time
from pipeline.update import ROOT,download

LIVE='https://zianlien1997.github.io/flowtw/data/latest.json'
def changed(path=ROOT/'public/data/latest.json'):
    version=json.loads(path.read_text(encoding='utf-8'))['version']
    try:live=json.loads(download(f'{LIVE}?t={int(time.time())}'))['version']
    except Exception as exc:
        # 無法確認線上版本時照常部署，寧可重複也不漏更新。
        print(f'無法讀取公開站版本，照常部署：{type(exc).__name__}');return True
    print(f'本次版本 {version}，公開站版本 {live}')
    return version!=live

if __name__=='__main__':
    import os
    result='true' if changed() else 'false'
    print('changed='+result)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:f.write(f'changed={result}\n')
