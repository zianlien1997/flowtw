"""重建已合法保存的快照，不從未確認授權的歷史API補抓。"""
import argparse,json
from pathlib import Path
import pandas as pd
from pipeline.update import ROOT,run

def inspect(archive,start=None,end=None):
    files=sorted(Path(archive).glob('*.parquet'));days=[]
    for p in files:
        if start and p.stem<start or end and p.stem>end:continue
        d=pd.read_parquet(p)
        if d.empty or d.date.nunique()!=1 or d.date.iloc[0]!=p.stem or d.duplicated(['date','code']).any():raise ValueError('歷史快照驗證失敗：'+p.name)
        days.append({'date':p.stem,'rows':len(d)})
    return days
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--start');p.add_argument('--end');p.add_argument('--rebuild',action='store_true');a=p.parse_args()
    print(json.dumps({'snapshots':inspect(ROOT/'data/history',a.start,a.end),'limitation':'只檢查/重算現有合法快照，不下載未知授權歷史'},ensure_ascii=False))
    if a.rebuild:run(offline=True)
