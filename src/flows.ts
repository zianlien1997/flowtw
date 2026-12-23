export type Investor='net'|'foreign'|'trust'|'dealer';
export type Window='day'|'five';
export type Stock={code:string;name:string;market:string;date:string;[key:string]:string|number|null};
export type MarketTotals={date:string;market:string}&Record<Investor,{buy:number;sell:number;net:number}>;
export type ListedTotals=MarketTotals&{source_name:string;source_url:string;note?:string};
export type MarketData={schema_version:number;date:string;updated:string;history_days:number;five_dates:string[];five_missing?:string[];five_estimated?:string[];market_totals?:MarketTotals|null;listed_totals?:ListedTotals|null;rows:Stock[]};
export const investors:{key:Investor;label:string}[]=[{key:'net',label:'三大法人合計'},{key:'foreign',label:'外資'},{key:'trust',label:'投信'},{key:'dealer',label:'自營商'}];
export function amount(row:Stock,investor:Investor,window:Window):number|null{const value=row[investor+(window==='day'?'_amount':'_five')];return typeof value==='number'&&Number.isFinite(value)?value:null}
export function selectRows(rows:Stock[],investor:Investor,window:Window,side:'buy'|'sell',market:string){
 const pool=rows.filter(r=>market==='全部'||r.market===market);const known=pool.filter(r=>amount(r,investor,window)!==null);
 const board=(direction:'buy'|'sell')=>known.filter(r=>direction==='buy'?amount(r,investor,window)!>0:amount(r,investor,window)!<0).sort((a,b)=>Math.abs(amount(b,investor,window)!)-Math.abs(amount(a,investor,window)!)||a.code.localeCompare(b.code)).slice(0,50).map((r,i)=>({...r,rank:i+1}));
 const buys=board('buy'),sells=board('sell');
 return{ranked:side==='buy'?buys:sells,missing:pool.filter(r=>amount(r,investor,window)===null),buyCount:buys.length,sellCount:sells.length}
}
export function money(value:number|null){if(value===null)return '資料缺失';if(value===0)return '0';const a=Math.abs(value);return(value>0?'+':'−')+(a>=1e8?(a/1e8).toLocaleString('zh-TW',{maximumFractionDigits:2})+'億':a>=1e4?(a/1e4).toLocaleString('zh-TW',{maximumFractionDigits:1})+'萬':a.toLocaleString('zh-TW',{maximumFractionDigits:2}))}
// 買進、賣出總額沒有方向，不加正負號。
export function gross(value:number){return money(value).replace(/^\+/,'')}
