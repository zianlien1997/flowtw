"""發布前驗證，避免回退交易日及污染歷史快照。"""
import pandas as pd
import numpy as np

def validate_history(history):
    required={'date','code','market','close','turnover','volume','net'}
    if not required.issubset(history.columns) or history.empty:raise ValueError('歷史必要欄位缺失')
    if history.duplicated(['date','code']).any():raise ValueError('歷史重複主鍵')
    if not pd.to_datetime(history.date,errors='coerce').notna().all():raise ValueError('歷史日期錯誤')
    for key in ['turnover','volume']:
        v=pd.to_numeric(history[key],errors='coerce')
        if not np.isfinite(v).all() or (v<0).any():raise ValueError('歷史單位或數值錯誤')

def guard_date(day,previous):
    if previous and day<previous:raise ValueError('來源日期回退，保留最後成功版本')
