"""離線驗證 Pages 發布資料；任何缺檔或空資料阻止部署。"""
import json
from pathlib import Path

def validate_release(root):
    folder=Path(root)/'public/data'
    latest=json.loads((folder/'latest.json').read_text())
    rows=latest.get('rows',[])
    if not rows or len(rows)<1500:raise ValueError('發布行情為空或不完整')
    day=latest['date'];version=latest['version']
    if not day or not version or any(c not in '0123456789abcdef' for c in version):raise ValueError('版本格式錯誤')
    codes=[r['code'] for r in rows]
    if len(codes)!=len(set(codes)):raise ValueError('股票重複')
    if latest.get('history_days',0)<1 or not latest.get('report'):raise ValueError('缺少歷史或研究報告')
    for r in rows:
        if r['date']!=day or not r['code'].isdigit() or len(r['code'])!=4:raise ValueError('資料日期或代號錯誤')
        stock=json.loads((folder/'stocks'/version/(r['code']+'.json')).read_text())
        if not stock or stock[-1]['date']!=day:raise ValueError('個股版本不一致')
    for path in [folder/'industry'/f'{version}.json',folder/'backtest'/f'{version}.json']:
        if not json.loads(path.read_text()):raise ValueError('分析資料為空')
    health=json.loads((folder/'health.json').read_text())
    if health.get('status')!='ok':raise ValueError('更新狀態異常，保留線上最後版本')
    return {'date':day,'stocks':len(rows),'history_days':latest['history_days']}

if __name__=='__main__':
    print(validate_release(Path(__file__).resolve().parents[1]))
