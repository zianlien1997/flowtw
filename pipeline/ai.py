"""可選Workers AI；只取彙總、每日一次嘗試，沒有訪客端推論。"""
import json,os,re,urllib.request
from pathlib import Path
from datetime import datetime,timezone
MODEL='@cf/meta/llama-3.2-3b-instruct'
SYSTEM='以繁體中文解讀提供的統計摘要。只使用摘要內的阿拉伯數字，不新增數字或投資建議、不宣稱交易意圖或上漲機率。最多300字，說明方向與資料限制。摘要：'

def transport(account,token,prompt):
    req=urllib.request.Request('https://api.cloudflare.com/client/v4/accounts/'+account+'/ai/run/'+MODEL,data=json.dumps({'prompt':prompt,'max_tokens':500,'temperature':0}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=30) as r:
        result=json.loads(r.read(65537))
    if not result.get('success'):raise ValueError('AI請求失敗')
    return result['result']['response']
def validate(text,facts):
    if not isinstance(text,str) or not text.strip() or len(text.encode())>500:raise ValueError('AI輸出過長或空白')
    nums=lambda s:re.findall(r'[-+]?\d+(?:\.\d+)?',s)
    if any(n not in set(nums(facts)) for n in nums(text)):raise ValueError('AI數字不在驗證摘要')
    quantities=lambda s:re.findall(r'[-+]?\d+(?:\.\d+)?\s*(?:億|萬|千|百)?(?:元|股|檔|倍|%|％|交易日)',s)
    if any(q.replace(' ','') not in {v.replace(' ','') for v in quantities(facts)} for q in quantities(text)):raise ValueError('AI數值單位不符')
    if re.search(r'[零〇一二三四五六七八九十百千萬億兩]+(?:%|％|元|股|倍|成|檔|日|機率)',text):raise ValueError('未驗證中文數值')
    if any(w in text for w in ['保證獲利','上漲機率','必漲','主力布局已證實']):raise ValueError('不支持的推論')
    return text.strip()
def generate(day,version,fallback,state_path,env=None,call=transport,utc_day=None):
    env=os.environ if env is None else env
    result={'text':fallback,'method':'規則式','reason':'外部AI未啟用'}
    path=Path(state_path)
    try:
        state=json.loads(path.read_text()) if path.exists() else {'attempts':{},'utc':{},'cache':{}}
        if any(not isinstance(state.get(k),dict) for k in ['attempts','utc','cache']):raise ValueError('狀態格式錯誤')
    except Exception:return {**result,'reason':'AI帳本損壞，停用外部呼叫'}
    key=day+':'+version
    if key in state['cache']:
        cached=state['cache'][key]
        try:
            if cached['method']=='Workers AI':validate(cached['text'],fallback)
            elif cached['text']!=fallback:raise ValueError('規則快取不符')
            return cached
        except Exception:return {**result,'reason':'AI快取驗證失敗，使用規則摘要'}
    token=env.get('CF_AI_TOKEN');account=env.get('CF_ACCOUNT_ID','')
    if env.get('AI_ENABLED')!='true' or env.get('CF_FREE_PLAN_CONFIRMED')!='true' or not token or not re.fullmatch('[a-fA-F0-9]{32}',account):return result
    today=utc_day or datetime.now(timezone.utc).date().isoformat()
    # 以UTF-8位元組上限作保守token上界，含system提示；不送全市場原始資料
    prompt=SYSTEM+fallback
    if len(prompt.encode())>1500:return {**result,'reason':'輸入超過保守1500 token預算'}
    if day in state['attempts'] or today in state['utc']:return {**result,'reason':'每日呼叫預算已使用'}
    # 只允許免費帳戶；本程式不升級方案。帳戶共享額度超限HTTP錯誤即fallback。
    # 以保守input<=1500、output<=500估算，所選模型不到23 neurons；限制<=100預算。
    try:budget=int(env.get('AI_NEURON_BUDGET','0'))
    except ValueError:return {**result,'reason':'免費預算設定不合法'}
    if budget<23 or budget>100:return {**result,'reason':'免費預算不足或超出本地上限'}
    path.parent.mkdir(parents=True,exist_ok=True)
    lock=path.with_suffix('.lock')
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:return {**result,'reason':'AI狀態已鎖定'}
    try:
        # 取得鎖後重讀，避免併行重複
        if path.exists():state=json.loads(path.read_text())
        if day in state['attempts'] or today in state['utc']:return {**result,'reason':'每日呼叫預算已使用'}
        def save():
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(state,ensure_ascii=False));tmp.replace(path)
        state['attempts'][day]=version;state['utc'][today]=day;save()
        if env.get('AI_PERSIST_GIT')=='true':
            import subprocess
            try:
                root=path.resolve().parents[1]
                subprocess.run(['git','add','--',str(path.resolve())],cwd=root,check=True,capture_output=True)
                subprocess.run(['git','commit','-m','Reserve daily AI attempt'],cwd=root,check=True,capture_output=True)
                subprocess.run(['git','push'],cwd=root,check=True,capture_output=True)
            except Exception:return {**result,'reason':'每日預算紀錄無法持久化，未呼叫AI'}
         # 網路呼叫前持久化，失敗不重試
        try:result={'text':validate(call(account,token,prompt),fallback),'method':'Workers AI','reason':'數字白名單驗證通過'}
        except Exception:result={**result,'reason':'AI失敗或驗證未通過，使用規則摘要'}
        state['cache'][key]=result;save();return result
    finally:os.close(fd);lock.unlink(missing_ok=True)
