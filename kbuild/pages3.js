function renderDrawer(box){
  const old=document.getElementById("drawer"); if(old) old.remove(); const os=document.getElementById("scrim"); if(os) os.remove();
  if(!openTicker) { document.body.style.overflow=""; return; }
  const o=rows.find(x=>x.ticker===openTicker); if(!o) return;
  const sc=document.createElement("div"); sc.className="scrim"; sc.id="scrim";
  const d=document.createElement("div"); d.className="drawer"; d.id="drawer"; d.setAttribute("role","dialog"); d.setAttribute("aria-label","Detail "+o.ticker);
  d.innerHTML=`<div class="dr-h"><div>${starBtn(o.ticker)} <b>${esc(o.ticker)}</b> <span class="num">${usd(o.price)}</span> <span class="num ${o.chg1d>0?"ok":o.chg1d<0?"no":""}">${pct(o.chg1d)}</span><br><span class="note">${esc(o.company||"")} · ${esc(o.sector||"")}</span></div><div style="display:flex;gap:6px">${chartBtn(o.ticker)}${calcBtn(o.ticker)}<button type="button" class="iconbtn" id="drClose" aria-label="Tutup">✕</button></div></div><div class="dr-b">${detail(o)}</div>`;
  box.appendChild(sc); box.appendChild(d); document.body.style.overflow="hidden";
  const close=()=>{ openTicker=null; renderResults(); };
  sc.addEventListener("click",close); d.querySelector("#drClose").addEventListener("click",close);
}
document.addEventListener("keydown",ev=>{ if(ev.key==="Escape"&&openTicker){ openTicker=null; renderResults(); } });
// ---------- Waktunya pas (kripto): koin yang kartu Saran-nya berlampu hijau ----------
// Aturannya sama dengan saranStock(): BTC hijau bila di atas rata-rata 200 hari; altcoin hijau bila dipilih Momentum 90 hari
// dan Lampu BTC hijau (BTC di atas rata-rata 50 hari); koin yang sudah dimiliki tidak dihitung.
function pasData(){
  if(!DATA) return null;
  const L=lamp(), keep=filtered().filter(o=>!owned(o.ticker)), now=[];
  keep.forEach(o=>{ if(o.ticker==="BTC"){ if(L.g200) now.push({t:o.ticker,o,k:"btc"}); return; }
    const u=uv(o,"mom90"); if(u.s==="buy"&&L.g50) now.push({t:o.ticker,o,u,k:"mom"}); });
  let near=[], held=0;
  if(CYC&&CYC.watch){ const ids=new Set(keep.map(o=>o.ticker)), g=new Set(now.map(x=>x.t));
    const pl=planList(Object.fromEntries(rows.map(o=>[o.ticker,o]))).list.filter(x=>ids.has(x.t)&&!g.has(x.t));
    near=pl.filter(x=>x.pl.kind==="now"||(x.pl.kind==="queue"&&x.pl.dist>=-5)).sort((a,b)=>b.pl.dist-a.pl.dist);
    held=pl.filter(x=>x.pl.kind==="wait").length; }
  now.sort((a,b)=>(a.k==="btc"?-1:b.k==="btc"?1:(b.o.perf90||0)-(a.o.perf90||0)));
  return {now,near,held,L};
}
function pasLabel(){ const b=$("pas"); if(!b) return; const d=pasData(); b.textContent=`🟢 ${T("Waktunya pas","Memenuhi syarat")}${d?` (${d.now.length})`:""}`; b.setAttribute("aria-pressed",String(pasOnly)); }
window.CF_PAS_JSON=function(){ if(!DATA) return Promise.resolve(null);
  return (CYC||CYC_ERR?Promise.resolve():loadCycles()).then(()=>{ const d=pasData(); if(!d) return null;
    return {date:DATA.priceDate||"", market:"kripto", lamp:{g50:!!d.L.g50,g200:!!d.L.g200,s50:d.L.s50,s200:d.L.s200},
      now:d.now.map(x=>({t:x.t,n:String(x.o.company||""),p:x.o.price,k:x.k,x:x.k==="mom"?((x.u.lv||{}).exit||null):(d.L.s200||null),r:x.o.rk90??null,f:x.o.perf90??null})),
      near:d.near.map(x=>({t:x.t,e:x.pl.e,d:x.pl.dist})), held:d.held}; }); };
function renderPas(box){
  if(!CYC&&!CYC_ERR) loadCycles().then(()=>{ if(pasOnly) renderResults(); });
  const d=pasData(); if(!d){ box.innerHTML=`<div class="tablebox"><div class="empty">Memuat…</div></div>`; return; }
  const L=d.L, srt=store.get(WP+"pas.srt")||"perf";
  const now=srt==="rank"?[...d.now].sort((a,b)=>(a.k==="btc"?-1:b.k==="btc"?1:(a.o.rk90||99)-(b.o.rk90||99))):d.now;
  const risk=`<div class="mcard" style="padding:9px 12px;margin-bottom:10px;font-size:13.5px;border-left:4px solid var(--bad)">⚠️ ${T("Kripto berisiko sangat tinggi: harga bisa turun puluhan persen dalam beberapa hari. Hanya pakai uang yang benar-benar siap hilang.","Kripto berisiko sangat tinggi; nilainya dapat turun sebagian besar dalam waktu singkat. Hasil masa lalu tidak menjamin hasil berikutnya.")}</div>`;
  const lampTxt=`<div class="mcard" style="padding:9px 12px;margin-bottom:10px;font-size:13.5px;background:${L.g50?"var(--good-soft)":"var(--bad-soft)"}">${L.g50?"🟢":"🔴"} Lampu BTC ${L.g50?"hijau":"merah"} ${lampSince(L)} · BTC ${pct(L.d50,1)} dari rata-rata 50 hari.</div>`;
  const card=x=>{ const o=x.o, isB=x.k==="btc", u=x.u||{}, ex=isB?L.s200:(u.lv&&u.lv.exit);
    return `<div class="pas-c row" data-t="${esc(x.t)}" tabindex="0" role="button" aria-label="Buka ${esc(x.t)}">
    <div class="pas-r1">${starBtn(x.t)}<span class="tk">${esc(x.t)}</span>${ixBadges(o)}<span class="nm">${esc(o.company||"")}</span><b class="num">${usd(o.price)}</b></div>
    <div style="font-size:13.5px;margin-top:4px">${isB?`📏 BTC di atas rata-rata 200 hari: tren besar naik <span class="note">(BTC Tren 200)</span>`:`👍 Naik ${pct(o.perf90,0)} dalam 90 hari, peringkat #${o.rk90}, lebih kuat dari BTC <span class="note">(Momentum 90 hari)</span>`}</div>
    <div class="pas-lv"><div>Harga<b>${usd(o.price)}</b></div><div>${isB?"Rata-rata 200 hari":"Jual bila tutup &lt;"}<b class="no">${usd(ex)}</b></div><div>${T("Porsi","Aturan porsi")}<b>${isB?"jangka panjang":"1/5 dana"}</b></div></div>
    <div class="pas-ft"><span class="note">${isB?T("Tahan selama BTC ditutup di atas rata-rata 200 hari.","Aturan: dipegang selama BTC ditutup di atas rata-rata 200 hari."):T("Cek ulang tiap Senin; jual bila keluar dari 8 besar.","Aturan: dicek tiap Senin; keluar bila tidak lagi 8 teratas.")}</span>${o.rsi14>=75?`<span class="note">RSI ${nf(o.rsi14,0)}: sudah panas${SAFE?"":", cicil"}</span>`:""}</div></div>`; };
  const near=d.near.length?`<div class="pas-near"><b>🟡 Di area support</b> <span class="note">lampu kuning di Saran: harga di lantai harga, tapi bukan pilihan Momentum</span><ul style="margin:6px 0 0;padding-left:18px">${d.near.slice(0,8).map(x=>`<li class="row" data-t="${esc(x.t)}"><b class="tk">${esc(x.t)}</b> · area ${usd(x.pl.e)} <span class="note">${x.pl.kind==="now"?"(harga sudah di area)":`(${nf(Math.abs(x.pl.dist),1)}% lagi)`}</span></li>`).join("")}</ul></div>`:"";
  let empty="";
  if(!now.length){
    if(!L.g50) empty=`<p>⏸️ <b>Lampu BTC merah${L.since?` ${lampSince(L)}`:""}, jadi ${T("belum ada koin yang waktunya pas","tidak ada koin yang memenuhi syarat")}.</b> Di uji mundur, membeli altcoin saat lampu merah rata-rata merugi, dan metode Momentum tidak membeli apa pun. Lampu kembali hijau bila BTC ditutup di atas <b>${usd(L.s50)}</b> (rata-rata 50 hari)${L.g200?"":`; BTC sendiri baru masuk daftar bila ditutup di atas ${usd(L.s200)} (rata-rata 200 hari)`}.${d.held?` ${d.held} koin sedang di area support dan rencananya ditunda sampai lampu hijau.`:""}</p>`;
    else empty=`<p>Belum ada koin yang ${T("waktunya pas","memenuhi syarat")} hari ini${$("sector").value||$("q").value.trim()||ixFilter!=="ALL"?" dengan saringan yang dipilih. Coba longgarkan saringannya":""}.</p>`;
  }
  box.innerHTML=`<div class="rhead"><div class="l"><h2>🟢 ${T("Waktunya pas","Memenuhi syarat")}: ${now.length} koin</h2>
    <p class="note" style="margin:4px 0 0">${T("Koin yang kartu Saran-nya lampu hijau:","Koin yang memenuhi semua syarat aturan:")} pilihan Momentum 90 hari saat Lampu BTC hijau, ditambah BTC bila di atas rata-rata 200 hari. ${T("Hitungan otomatis, bukan nasihat keuangan pribadi.","Informasi edukasi, bukan ajakan membeli atau menjual.")}</p></div></div>
    ${risk}${lampTxt}${now.length>1?`<div class="pas-srt" role="group" aria-label="Urutkan"><span class="note">Urut:</span>${[["perf","Kenaikan 90 hari"],["rank","Peringkat"]].map(([k,l])=>`<button type="button" data-pas-srt="${k}" aria-pressed="${srt===k}">${l}</button>`).join("")}</div>`:""}
    ${window.CF_PASN?`<div id="pasN" class="pas-srt" style="margin-top:-2px"></div>`:""}${empty}${now.map(card).join("")}${near}
    <p class="note" style="text-align:center;margin-top:8px">Ketuk kartu untuk membuka ${T("Saran","Keterangan")}, grafik, dan kalkulator. Uji mundur tidak menjamin hasil berikutnya.</p>`;
  if(window.CF_PASN) window.CF_PASN($("pasN"),"kripto");
}
function renderResults(){
  const box=$("results");
  if(!DATA){ box.innerHTML=`<div class="tablebox"><div class="empty">Belum ada data. Setelah workflow kripto selesai, daftar koin muncul di sini.</div></div>`; return; }
  pasLabel();
  if(pasOnly){ renderPas(box); renderDrawer(box); return; }
  if(tab==="summary") renderSummary(box); else if(tab==="lamp") renderLamp(box); else if(tab==="hot") renderHot(box); else if(tab==="cycles") renderCycles(box); else if(tab==="watch") renderWatch(box); else if(tab==="calc") renderCalc(box); else if(tab==="porto") renderPorto(box); else renderMethod(box,MID[tab]||M[0]);
  renderDrawer(box);
}
function renderAll(){ renderStatus(); renderTabs(); renderRail(); renderResults(); }

// ---------- events ----------
$("tabs").addEventListener("click",ev=>{ const b=ev.target.closest(".tab"); if(!b) return; goTab(b.dataset.id); });
$("pas").addEventListener("click",()=>{ pasOnly=!pasOnly; openTicker=null; try{history.replaceState(null,"","#"+(pasOnly?"pas":tab))}catch(e){} renderTabs(); renderResults(); if(pasOnly) setTimeout(()=>{ const tb=document.querySelector(".topbar"), off=(tb&&getComputedStyle(tb).position==="sticky"?tb.offsetHeight:0)+8, y=$("pas").getBoundingClientRect().top+scrollY-off; window.scrollTo({top:Math.max(0,y),behavior:"smooth"}); },30); });
$("results").addEventListener("click",ev=>{ const b=ev.target.closest("[data-pas-srt]"); if(!b) return; ev.stopPropagation(); store.set(WP+"pas.srt",b.dataset.pasSrt); renderResults(); },true);
$("results").addEventListener("keydown",ev=>{ if(ev.key!=="Enter"&&ev.key!==" ") return; const c=ev.target.closest(".pas-c"); if(!c||ev.target.closest("button")) return; ev.preventDefault(); openTicker=c.dataset.t; renderResults(); });
window.addEventListener("hashchange",()=>{ if(location.hash==="#pas"&&!pasOnly){ pasOnly=true; openTicker=null; renderTabs(); renderResults(); window.scrollTo({top:0}); } }); // ketuk notifikasi saat aplikasi sudah terbuka
function toggleRow(tr){ openTicker=openTicker===tr.dataset.t?null:tr.dataset.t; renderResults(); const again=document.querySelector(`tr.row[data-t="${CSS.escape(tr.dataset.t)}"]`); if(again) again.focus({preventScroll:true}); }
$("results").addEventListener("click",ev=>{
  const sl=ev.target.closest("[data-sell]"); if(sl){ ev.stopPropagation(); sellDialog(+sl.dataset.sell); return; }
  const chb=ev.target.closest(".chartbtn"); if(chb){ ev.stopPropagation(); openChart(chb.dataset.chart); return; }
  const cb=ev.target.closest(".calcbtn[data-calc]"); if(cb){ ev.stopPropagation(); openCalc(cb.dataset.calc,cb.dataset.e?{entry:+cb.dataset.e,stop:+cb.dataset.s,target:+cb.dataset.tg||null}:null); return; }
  const sb=ev.target.closest(".star"); if(sb){ ev.stopPropagation(); toggleStar(sb.dataset.star); renderTabs(); renderResults(); return; }
  if(ev.target.closest("form,input,select,label,button")) return;
  const wr=ev.target.closest("tr.wrow"); if(wr){ store.set(WP+"cy.sel",wr.dataset.go); goTab("cycles"); window.scrollTo({top:0}); return; }
  const dr=ev.target.closest("div.row[data-t],li.row[data-t]"); if(dr){ openTicker=dr.dataset.t; renderResults(); return; }
  const tr=ev.target.closest("tr.row"); if(tr) toggleRow(tr); });
$("results").addEventListener("keydown",ev=>{ if(ev.key!=="Enter"&&ev.key!==" ") return; if(ev.target.closest("input,select,textarea,button")) return; const tr=ev.target.closest("tr.row"); if(!tr) return; ev.preventDefault(); if(tr.classList.contains("wrow")){ store.set(WP+"cy.sel",tr.dataset.go); goTab("cycles"); return; } toggleRow(tr); });
$("q").addEventListener("input",()=>{ renderTabs(); renderResults(); });
$("sector").addEventListener("change",()=>{ renderTabs(); renderResults(); });
document.querySelectorAll("#filters .seg button").forEach(b=>{
  b.setAttribute("aria-pressed",String(b.dataset.ix===ixFilter));
  b.addEventListener("click",()=>{ ixFilter=b.dataset.ix; store.set(WP+"ix",ixFilter); document.querySelectorAll("#filters .seg button").forEach(x=>x.setAttribute("aria-pressed",String(x===b))); renderTabs(); renderResults(); });
});
$("mainnav").addEventListener("click",ev=>{ const b=ev.target.closest("[data-g]"); if(!b) return; const g=GROUPS.find(x=>x.id===b.dataset.g); const last=store.get(WP+"g."+g.id); goTab(g.tabs.includes(last)?last:g.tabs[0]); window.scrollTo({top:0}); });
