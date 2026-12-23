import{useEffect,useState}from'react';
import{createRoot}from'react-dom/client';
import{ArrowDownLeft,ArrowUpRight,Activity,Moon,Sun}from'lucide-react';
import{amount,gross,investors,money,selectRows,type Investor,type MarketData,type Stock,type Window}from'./flows';
import './style.css';
function App(){
 const[data,D]=useState<MarketData>();const[error,E]=useState('');const[health,H]=useState('');const[market,M]=useState('全部');const[investor,I]=useState<Investor>('net');const[window,W]=useState<Window>('day');const[side,S]=useState<'buy'|'sell'>('buy');const[retry,R]=useState(0);
 const[dark,T]=useState(()=>{try{return localStorage.getItem('flowtw-theme')==='dark'}catch{return false}});
 useEffect(()=>{try{localStorage.setItem('flowtw-theme',dark?'dark':'light');localStorage.removeItem('weights')}catch{}},[dark]);
 useEffect(()=>{const c=new AbortController();E('');fetch(import.meta.env.BASE_URL+'data/latest.json',{signal:c.signal}).then(r=>{if(!r.ok)throw Error('資料暫時無法載入');return r.json()}).then((d:MarketData)=>{if(d.schema_version!==2||!Array.isArray(d.rows)||!d.rows.length)throw Error('資料尚未完成更新');D(d)}).catch(e=>{if(!c.signal.aborted)E(e.message)});fetch(import.meta.env.BASE_URL+'data/health.json',{signal:c.signal}).then(r=>r.ok?r.json():null).then(d=>H(d&&d.status!=='ok'?d.status:'' )).catch(()=>{});return()=>c.abort()},[retry]);
 const fiveReady=!!data&&data.five_dates.length===5&&data.five_missing?.length===0&&data.rows.some(r=>(market==='全部'||r.market===market)&&amount(r,investor,'five')!==null);
 const activeWindow:Window=window==='five'&&!fiveReady?'day':window;
 useEffect(()=>{if(!fiveReady)W('day')},[fiveReady]);
 const result=selectRows(data?.rows||[],investor,activeWindow,side,market);const label=investors.find(i=>i.key===investor)!.label;const period=activeWindow==='day'?'當日':'近5日';
 const fiveMessage=!data?'':data.five_missing?.length?`近5日尚未開放：最近 5 個交易日已有 ${5-data.five_missing.length}/5 日，缺 ${data.five_missing.map(d=>d.slice(5).replace('-','/')).join('、')}。連續 5 日到齊後自動啟用。`:!fiveReady?'近5日尚未開放：所選市場／法人尚無完整五日資料。':'';
 const cell=(r:Stock,key:Investor,w:Window)=>{const value=amount(r,key,w);return <td className={(key===investor?'selected-column ':'')+(value===null?'missing':value>0?'positive':value<0?'negative':'')} title={value===null?'資料缺失':value.toLocaleString('zh-TW',{maximumFractionDigits:2})+' 元'}>{money(value)}</td>};
 return <div className={dark?'app dark':'app'}><main><header><a className="brand" href="#"><Activity size={23}/>FlowTW<span>台股法人買賣超</span></a><button className="theme" aria-label="切換深色模式" aria-pressed={dark} onClick={()=>T(!dark)}>{dark?<Sun size={18}/>:<Moon size={18}/>}</button></header>
 <section className="hero"><p className="eyebrow">FOLLOW THE FLOW</p><h1>法人買了誰，賣了誰。</h1><p>當日與近 5 日買賣超，一張排行就看清楚。</p></section>
 {!data?<section className="panel" role={error?'alert':'status'}><h2>{error||'載入官方資料…'}</h2><p>缺失資料不補零。</p>{error&&<button onClick={()=>R(retry+1)}>重新載入</button>}</section>:<>
 <div className="data-status"><span className="dot"/><span>官方資料日 <strong>{data.date}</strong></span><span>平日下午 4 點後更新</span></div>
 {health&&<p className="warning" role="alert">{health}，目前顯示最後成功版本。</p>}
 {Date.now()-Date.parse(data.date+'T00:00:00+08:00')>4*86400000&&<p className="warning" role="alert">資料可能延遲，請核對官方交易日期。</p>}
 <section className="panel totals" aria-labelledby="totals-title"><div className="section-heading"><div><p className="eyebrow">DAILY TOTALS</p><h2 id="totals-title">當日法人買賣總額</h2></div><span className="totals-scope">上櫃 · {data.date}</span></div>
 {data.market_totals?<div className="totals-grid">{investors.map(i=>{const t=data.market_totals![i.key];return <div className="total" key={i.key} role="group" aria-label={i.label+'買賣總額'}><h3>{i.label}</h3><p className={'total-net '+(t.net>0?'positive':t.net<0?'negative':'')} title={t.net.toLocaleString('zh-TW')+' 元'}><small>{t.net>0?'買超':t.net<0?'賣超':'買賣平衡'}</small>{money(t.net)}</p><dl><div><dt>買進</dt><dd title={t.buy.toLocaleString('zh-TW')+' 元'}>{gross(t.buy)}</dd></div><div><dt>賣出</dt><dd title={t.sell.toLocaleString('zh-TW')+' 元'}>{gross(t.sell)}</dd></div></dl></div>})}</div>:<p className="five-status" role="status">今日官方總額尚未取得，不以估算值代替。</p>}
 <p className="totals-note">官方實際成交金額（新台幣元），涵蓋範圍比下方排行廣，因此與排行估算金額的加總不同。上市法人總額暫缺。</p></section>
 <section className="panel ranking"><div className="section-heading"><div><p className="eyebrow">INSTITUTIONAL FLOWS</p><h2>資金買進、賣出排行榜</h2></div><div className="segments" aria-label="交易期間"><button aria-pressed={activeWindow==='day'} onClick={()=>W('day')}>當日</button><button aria-pressed={activeWindow==='five'} disabled={!fiveReady} title={fiveMessage||'查看近5日排行'} onClick={()=>W('five')}>近5日</button></div></div>
 <div className="toolbar"><div className="segments sides" aria-label="買賣方向"><button className="buy" aria-pressed={side==='buy'} onClick={()=>S('buy')}><ArrowUpRight size={16}/>買進榜</button><button className="sell" aria-pressed={side==='sell'} onClick={()=>S('sell')}><ArrowDownLeft size={16}/>賣出榜</button></div><label>排行法人<select aria-label="排行法人" value={investor} onChange={e=>I(e.target.value as Investor)}>{investors.map(i=><option key={i.key} value={i.key}>{i.label}</option>)}</select></label><label>市場<select aria-label="市場" value={market} onChange={e=>M(e.target.value)}>{['全部','上市','上櫃'].map(m=><option key={m}>{m}</option>)}</select></label></div>
 <div className="scope"><span>{period} · {label} · 依{side==='buy'?'淨買超':'淨賣超'}估算金額排序</span><span>{activeWindow==='day'?data.date:`${data.five_dates[0]} 至 ${data.date}`}</span></div>
 <p className="availability">上市法人資料暫缺，未列入排名。其他缺失資料亦不列入排名。</p>
 {activeWindow==='five'&&!!data.five_estimated?.length&&<p className="five-status" role="note">{data.five_estimated.map(d=>d.slice(5).replace('-','/')).join('、')} 當日更新失敗，事後補回：法人股數為官方資料，成交均價改以收盤價估算，近5日金額可能略有誤差。</p>}
 {fiveMessage&&<p className="five-status" role="status">{fiveMessage}目前顯示當日排行。</p>}
 <div className="counts"><span>淨買超 <b>{result.buyCount}</b> 家</span><span>淨賣超 <b>{result.sellCount}</b> 家</span></div>
 <div className="table-scroll" tabIndex={0} aria-label="可左右滑動查看法人金額"><table><caption>{period}法人估算淨買賣超 · 新台幣元（萬／億為縮寫）</caption><thead><tr><th>排名</th><th>公司</th>{investors.slice(1).map(i=><th key={i.key} className={investor===i.key?'selected-column':''}>{i.label}</th>)}<th className={investor==='net'?'selected-column':''}>三大法人合計</th>{fiveReady&&<th>{activeWindow==='day'?'近5日':'當日'}／{label}</th>}</tr></thead><tbody>{result.ranked.map(r=><tr key={r.code}><td className="rank-number">{r.rank}</td><td className="company"><strong>{r.name}</strong><small>{r.code} · {r.market}</small></td>{cell(r,'foreign',activeWindow)}{cell(r,'trust',activeWindow)}{cell(r,'dealer',activeWindow)}{cell(r,'net',activeWindow)}{fiveReady&&cell(r,investor,activeWindow==='day'?'five':'day')}</tr>)}</tbody></table></div>
 {!result.ranked.length&&<div className="empty" role="status"><h3>{market==='上市'&&result.missing.length?'上市法人資料暫缺':result.missing.length?'此選擇缺少法人資料':'沒有符合條件的前50名股票'}</h3><p>{market==='上市'&&result.missing.length?'請切換全部或上櫃，查看已有資料的排行。':result.missing.length?'缺值不當成零，也不列入買進或賣出排名。':'可切換法人、買賣方向，或切換市場。'}</p></div>}
 <p className="rank-limit">各法人、各期間的買進榜與賣出榜各保留前 50 名。平日台灣時間下午 4 點後更新，實際時間可能延後。</p>
 </section>
 <details className="panel methods"><summary>資料來源與估算方式</summary><p>當日法人買賣總額直接採用櫃買中心公布的買進、賣出與買賣超金額，不是由排行加總或估算。</p><p>買進榜代表淨買超，賣出榜代表淨賣超；不是買進／賣出總額，也不是全市場資金淨流入。正數為買超，負數為賣超。</p><p>每日成交均價＝成交金額 ÷ 成交股數。法人估算金額＝官方法人買賣超股數 × 每日成交均價。近5日＝最近5個市場交易日的每日估算金額加總，缺任一天則不計算；不是累積股數乘最後一天股價。事後補回的日期缺少成交金額，改以次日行情反推的收盤價估算，並於近5日排行標示。</p><p>外資採含外資自營商總計；自營商採自行買賣與避險合計。三大法人合計只加總外資、投信、自營商各一次。股數為官方資料，金額為估算值，並非法人實際成交成本。</p><p>公司主檔交集及四位代號保守排除ETF、其他商品與TDR；完整證券種類對照仍有限制。上市法人未確認可公開再利用授權，保持缺值；不將其他交易者推定為散戶。</p><p><a href="https://data.gov.tw/dataset/11549">證交所每日行情</a> · <a href="https://data.gov.tw/dataset/11370">櫃買每日行情</a> · <a href="https://data.gov.tw/dataset/11856">櫃買三大法人</a> · <a href="https://data.gov.tw/dataset/11743">櫃買法人買賣金額彙總</a>。政府資料開放授權條款第1版；來源：臺灣證券交易所、證券櫃檯買賣中心。</p><p>資料產製時間：{data.updated}。交易日以官方資料日期為準，休市或重取相同日期不新增交易日。</p></details>
 </>}
 <footer><span>FlowTW · 公開資料，透明估算。</span><span>僅供資訊參考。</span></footer></main></div>
}
createRoot(document.getElementById('root')!).render(<App/>);
