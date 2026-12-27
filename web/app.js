"use strict";
const $=id=>document.getElementById(id);
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=(x,d=1,unit="")=>typeof x==="number"&&Number.isFinite(x)?x.toLocaleString("de-DE",{minimumFractionDigits:d,maximumFractionDigits:d})+(unit?" "+unit:""):"—";
const signed=(x,d,u)=>typeof x==="number"?(x>0?"+":"")+fmt(x,d,u):"—";
const metric=(name,value)=>'<div class="metric"><label>'+esc(name)+'</label><strong>'+esc(value)+'</strong></div>';
let token="",cfgKey="",deviceKey="",state=null,history=[],busy=false,dirty=false;
function pack(p,i){
 const s=p.sample,live=p.live,vals=s?.cells_mv??[],valid=vals.filter(v=>typeof v==="number"),min=valid.length?Math.min(...valid):null,max=valid.length?Math.max(...valid):null;
 const status=live?"Live":p.status==="error"?"Keine Antwort":p.status==="missing"?"Nicht gefunden":"Warte";
 const age=p.age===null?"Noch keine Messung":'Letzte Messung vor '+Math.round(p.age)+' s';
 const cells=vals.length?vals.map((v,j)=>'<div class="cell '+(v!==null&&min!==max?(v===min?'min':v===max?'max':''):'')+'"><small>Zelle '+(j+1)+'</small><strong>'+fmt(v===null?null:v/1000,3,"V")+'</strong></div>').join(""):'<span class="subtle">Keine Zellwerte verfügbar</span>';
 const temps=(s?.temperatures??[]).map((t,j)=>'T'+(j+1)+': '+fmt(t,1,"°C")).join(' · ');
 return '<article class="pack"><div class="pack-head"><div><h3>'+esc(p.name)+'</h3><div class="address">'+esc(p.resolved||p.address||"MAC noch nicht zugeordnet")+'</div></div><span class="status '+(live?"live":"")+'">'+status+'</span></div><div class="pack-soc"><strong>'+fmt(s?.soc,1,"%")+'</strong><div><b>'+fmt(p.capacity,0,"Ah")+'</b> <small>Nenn</small></div></div><div class="bar"><i style="width:'+Math.max(0,Math.min(100,s?.soc??0))+'%"></i></div><div class="pack-grid">'+metric("Spannung",fmt(s?.voltage,2,"V"))+metric("Strom",signed(s?.current,1,"A"))+metric("Leistung",signed(p.power,0,"W"))+metric("Rest · geschätzt",fmt(p.remaining_ah,1,"Ah"))+metric("Rest · BMS",fmt(s?.reported_ah,1,"Ah"))+metric("Zyklen",fmt(s?.cycles,0))+'</div><div class="section-head"><h3>Zellspannungen</h3><span>Δ '+fmt(valid.length>=2?max-min:null,0,"mV")+'</span></div><div class="cellrow">'+cells+'</div><div class="subtle">Temperatur: '+esc(temps||"—")+(s?.mos_temperature!=null?' · MOS: '+fmt(s.mos_temperature,1,"°C"):"")+'</div><div class="'+(s?.alarm===true?'warning':'subtle')+'">BMS-Alarm: '+(s?.alarm===true?"Aktiv":s?.alarm===false?"Kein Alarm gemeldet":"Nicht gemeldet")+'</div><div class="diag">'+esc(p.message||"Warte auf Bluetooth-Suche")+'<br>'+esc(age)+(s?.protocol?' · '+esc(s.protocol):'')+'</div></article>';
}
function render(s){
 state=s;token=s.token;const g=s.total;
 $("headerstatus").classList.toggle("good",g.live_count===2);
 $("headerstatus").innerHTML='<i></i>'+g.live_count+' von 2 BMS liefern Daten';
 $("banner").hidden=!s.driver_error;$("banner").textContent=s.driver_error;
 $("coverage").textContent=g.live_count+" / 2 BMS";
 $("soc").textContent=fmt(g.soc,1,"%");$("ring").style.setProperty("--arc",((g.soc??0)*3.6)+"deg");
 $("capacity").textContent=fmt(g.capacity,0,"Ah");$("nominalenergy").textContent=fmt(g.nominal_kwh,2,"kWh")+" Nennenergie";
 $("remain").textContent=fmt(g.remaining_ah,1,"Ah");$("energy").textContent=g.remaining_kwh===null?"—":fmt(g.remaining_kwh,2,"kWh")+" · geschätzt";
 $("metrics").innerHTML=metric("Spannung · Mittel",fmt(g.voltage,2,"V"))+metric("Gesamtstrom",signed(g.current,1,"A"))+metric("Gesamtleistung",signed(g.power,0,"W"))+metric("Restlaufzeit · bei aktueller Last",fmt(g.runtime,1,"h"));
 $("overallnote").textContent=g.live_count!==2?"Gesamt-Livewerte erst verfügbar, wenn beide BMS antworten. Nennkapazität ist konfiguriert.":(g.current>0.2?"Laden":g.current<-.2?"Entladen":"Nahezu im Leerlauf")+" · Spannungsdifferenz: "+fmt(g.voltage_delta,2,"V")+" · Positive Werte = Laden; negative = Entladen. Laufzeit bis rechnerisch 0 %.";
 $("packs").innerHTML=s.packs.map(pack).join("");
 $("scanstatus").textContent=s.scan_message+(s.scan_ts?" · "+new Date(s.scan_ts*1000).toLocaleTimeString("de-DE"):"");
 const dk=JSON.stringify(s.devices);if(dk!==deviceKey){deviceKey=dk;$("devices").innerHTML=s.devices.length?s.devices.map((d,i)=>'<div class="device"><div><b>'+esc(d.name)+'</b><div class="address">'+esc(d.address)+' · '+fmt(d.rssi,0,"dBm")+'</div></div><div class="device-actions"><button class="secondary" data-assign="'+i+':0">→ BMS 1</button><button class="secondary" data-assign="'+i+':1">→ BMS 2</button></div></div>').join(""):'<p class="subtle">Keine BLE-Geräte in der Liste.</p>'}
 const ck=JSON.stringify(s.config);if(!dirty&&cfgKey!==ck){cfgKey=ck;buildFields(s.config)}
}
function buildFields(cfg){
 $("fields").innerHTML=cfg.devices.map((d,i)=>'<div class="setting"><h3>Batterie '+(i+1)+'</h3><label>Gerätename<input id="name'+i+'" value="'+esc(d.name)+'" maxlength="80" required></label><label>Bluetooth-MAC (leer = automatische Namenssuche)<input id="mac'+i+'" value="'+esc(d.address)+'" placeholder="AA:BB:CC:DD:EE:FF" pattern="([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}"></label><label>Nennkapazität (Ah)<input id="cap'+i+'" type="number" min="1" max="10000" step="0.1" value="'+d.capacity+'" required></label><label>Protokoll<select id="proto'+i+'"><option value="auto">Automatisch</option><option value="daly">DALY klassisch (A5)</option><option value="daly2">DALY Modbus (D2)</option></select></label><label class="check"><input id="inv'+i+'" type="checkbox" '+(d.invert?'checked':'')+'> Stromrichtung umkehren (nur Anzeige)</label></div>').join("");
 cfg.devices.forEach((d,i)=>$("proto"+i).value=d.protocol);$("nominal").value=cfg.nominal_voltage;
}
async function request(path,data){
 const r=await fetch(path,{method:"POST",headers:{"X-Wonder-Token":token,"Content-Type":"application/json"},body:JSON.stringify(data??{})});
 const j=await r.json();if(!r.ok)throw Error(j.error||"Fehler");return j;
}
async function poll(){if(busy)return;busy=true;try{const r=await fetch("/api/state");if(!r.ok)throw Error("Server nicht erreichbar");render(await r.json())}catch(e){$("headerstatus").classList.remove("good");$("headerstatus").textContent="Lokaler Server nicht erreichbar";$("banner").hidden=false;$("banner").textContent="Verbindung zum Monitor verloren. Die angezeigten Werte sind nicht aktuell."; $("packs").innerHTML=""; $("soc").textContent="—";$("ring").style.setProperty("--arc","0deg");$("remain").textContent="—";$("energy").textContent="—";$("metrics").innerHTML=metric("Spannung","—")+metric("Strom","—")+metric("Leistung","—")+metric("Restlaufzeit","—");$("coverage").textContent="Offline";$("overallnote").textContent="Keine aktuellen Messwerte."}finally{busy=false}}
$("settings").addEventListener("input",()=>dirty=true);
$("devices").addEventListener("click",e=>{const b=e.target.closest("[data-assign]");if(!b||!state)return;const [j,i]=b.dataset.assign.split(":").map(Number);const d=state.devices[j];if(d){$("mac"+i).value=d.address;dirty=true;$("savefeedback").textContent="MAC übernommen. Bitte speichern.";$("settings").scrollIntoView({behavior:"smooth",block:"center"})}});
$("settings").addEventListener("submit",async e=>{e.preventDefault();const data={nominal_voltage:Number($("nominal").value),devices:[0,1].map(i=>({name:$("name"+i).value,address:$("mac"+i).value,capacity:Number($("cap"+i).value),protocol:$("proto"+i).value,invert:$("inv"+i).checked}))};try{await request("/api/settings",data);dirty=false;cfgKey="";$("savefeedback").textContent="Gespeichert. Verbindung wird neu aufgebaut.";await poll()}catch(e){$("savefeedback").textContent=e.message}});
$("scan").addEventListener("click",async()=>{try{await request("/api/scan");$("scanstatus").textContent="Suche angefordert …";await poll()}catch(e){$("scanstatus").textContent=e.message}});
const colors=["#4be0bc","#6caeff","#ffc27b"];let chartPoints=[];
function draw(){
 const canvas=$("chart"),w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;const dpr=window.devicePixelRatio||1;canvas.width=w*dpr;canvas.height=h*dpr;const ctx=canvas.getContext("2d");ctx.scale(dpr,dpr);const field=$("series").value,hours=Number($("range").value);
 const keys=field==="power"?["power"]:[field,field+"1",field+"2"];const labels=["Gesamt","BMS 1","BMS 2"];$("legend").innerHTML=keys.map((_,i)=>'<span><b style="background:'+colors[i]+'"></b>'+labels[i]+'</span>').join("");
 const all=history.flatMap(r=>keys.map(k=>r[k])).filter(v=>typeof v==="number");$("emptychart").hidden=all.length>0;
 const a=48,b=w-14,t=14,z=h-28;let lo=0,hi=field==="soc"?100:0;if(field!=="soc")for(const v of all){lo=Math.min(lo,v);hi=Math.max(hi,v)}if(!all.length){lo=0;hi=1}if(lo===hi)hi=lo+1;
 const end=Date.now()/1000,start=end-hours*3600;const X=x=>a+(x-start)/(end-start)*(b-a),Y=y=>z-(y-lo)/(hi-lo)*(z-t);ctx.font="11px Segoe UI";ctx.fillStyle="#91a5b9";ctx.strokeStyle="#2b4052";
 for(let i=0;i<5;i++){const y=t+i*(z-t)/4;ctx.beginPath();ctx.moveTo(a,y);ctx.lineTo(b,y);ctx.stroke();ctx.fillText(fmt(hi-i*(hi-lo)/4,field==="voltage"?1:0),3,y+4)}
 for(let i=0;i<5;i++){const x=a+i*(b-a)/4,dt=new Date((start+i*(end-start)/4)*1000);ctx.fillText(hours<=24?dt.toLocaleTimeString("de-DE",{hour:"2-digit",minute:"2-digit"}):dt.toLocaleDateString("de-DE",{day:"2-digit",month:"2-digit"}),Math.min(x-8,w-44),h-7)}
 chartPoints=[];keys.forEach((k,i)=>{ctx.strokeStyle=colors[i];ctx.fillStyle=colors[i];ctx.lineWidth=2;ctx.beginPath();let last=null;for(const r of history){if(typeof r[k]!=="number"){last=null;continue}const x=X(r.ts),y=Y(r[k]);if(last===null||r.ts-last>180)ctx.moveTo(x,y);else ctx.lineTo(x,y);last=r.ts;chartPoints.push({x,y,v:r[k],ts:r.ts,label:labels[i]})}ctx.stroke();for(const p of chartPoints.filter(p=>p.label===labels[i])){ctx.beginPath();ctx.arc(p.x,p.y,1.8,0,Math.PI*2);ctx.fill()}});
 $("chartdetail").textContent=history.length?history.length+" gespeicherte Zeitpunkte · Lücken entsprechen fehlenden Daten.":"Historie beginnt automatisch mit der ersten Messung.";
}
async function loadHistory(){try{const r=await fetch("/api/history?hours="+$("range").value);if(!r.ok)throw Error();history=await r.json();$("export").href="/api/export?hours="+$("range").value;draw()}catch{$("chartdetail").textContent="Historie konnte nicht geladen werden."}}
$("range").addEventListener("change",loadHistory);$("series").addEventListener("change",draw);window.addEventListener("resize",draw);
$("chart").addEventListener("mousemove",e=>{if(!chartPoints.length)return;const box=e.currentTarget.getBoundingClientRect();const x=e.clientX-box.left,y=e.clientY-box.top;let best=null,dist=Infinity;for(const p of chartPoints){const d=(p.x-x)**2+(p.y-y)**2;if(d<dist){dist=d;best=p}}if(best&&dist<900)$("chartdetail").textContent=best.label+" · "+new Date(best.ts*1000).toLocaleString("de-DE")+" · "+fmt(best.v,2)});
poll();loadHistory();setInterval(poll,2000);setInterval(loadHistory,30000);
