export type Investor='net'|'foreign'|'trust'|'dealer';
export type Window='day'|'five';
export type Stock={code:string;name:string;market:string;date:string;[key:string]:string|number|null};
export type MarketData={schema_version:number;date:string;updated:string;history_days:number;five_dates:string[];five_missing?:string[];five_estimated?:string[];rows:Stock[]};
export const investors:{key:Investor;label:string}[]=[{key:'net',label:'三大法人合計'},{key:'foreign',label:'外資'},{key:'trust',label:'投信'},{key:'dealer',label:'自營商'}];
export function amount(row:Stock,investor:Investor,window:Window):number|null{const value=row[investor+(window==='day'?'_amount':'_five')];return typeof value==='number'&&Number.isFinite(value)?value:null}
export function selectRows(rows:Stock[],investor:Investor,window:Window,side:'buy'|'sell',market:string){
 const pool=rows.filter(r=>market==='全部'||r.market===market);const known=pool.filter(r=>amount(r,investor,window)!==null);
 const board=(direction:'buy'|'sell')=>known.filter(r=>direction==='buy'?amount(r,investor,window)!>0:amount(r,investor,window)!<0).sort((a,b)=>Math.abs(amount(b,investor,window)!)-Math.abs(amount(a,investor,window)!)||a.code.localeCompare(b.code)).slice(0,50).map((r,i)=>({...r,rank:i+1}));
 const buys=board('buy'),sells=board('sell');
 return{ranked:side==='buy'?buys:sells,missing:pool.filter(r=>amount(r,investor,window)===null),buyCount:buys.length,sellCount:sells.length}
}
export function money(value:number|null){if(value===null)return '資料缺失';if(value===0)return '0';const a=Math.abs(value);return(value>0?'+':'−')+(a>=1e8?(a/1e8).toLocaleString('zh-TW',{maximumFractionDigits:2})+'億':a>=1e4?(a/1e4).toLocaleString('zh-TW',{maximumFractionDigits:1})+'萬':a.toLocaleString('zh-TW',{maximumFractionDigits:2}))}
// 估算金額與成交金額用同一個均價，相除等於買賣超股數 ÷ 成交股數；只適用當日。
export function volumeShare(row:Stock,investor:Investor):number|null{const value=amount(row,investor,'day');return value!==null&&typeof row.turnover==='number'&&row.turnover>0?value/row.turnover*100:null}
export function percent(value:number|null){if(value===null)return '資料缺失';const a=Math.abs(value);return(a<.05?a>0?(value>0?'+<':'−<')+'0.1':'0.0':(value>0?'+':'−')+a.toFixed(1))+'%'}
export type Traded=Stock&{close:number|null;average:number|null;volume:number;turnover:number;rank:number};
// 上市沒有可公開的法人資料，改列官方行情；無成交者不列入。
export function selectTraded(rows:Stock[],market:string):Traded[]{return rows.filter(r=>r.market===market&&typeof r.turnover==='number'&&r.turnover>0&&typeof r.volume==='number'&&r.volume>0).sort((a,b)=>(b.turnover as number)-(a.turnover as number)||a.code.localeCompare(b.code)).slice(0,50).map((r,i)=>({...r,rank:i+1}) as Traded)}
export function price(value:number|null){return typeof value==='number'?value.toLocaleString('zh-TW',{minimumFractionDigits:2,maximumFractionDigits:2}):'資料缺失'}
