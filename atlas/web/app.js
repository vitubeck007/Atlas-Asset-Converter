"use strict";
const $ = id => document.getElementById(id);
const esc = v => String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const icon = name => `<svg class="icon" aria-hidden="true"><use href="icons.svg#${name}"/></svg>`;
const fmt = n => Number(n||0).toLocaleString(locale);
const date = timestamp => new Date(timestamp).toLocaleString(locale);
const size = n => n>=1048576 ? (n/1048576).toLocaleString(locale,{maximumFractionDigits:1})+" MB" : fmt(Math.ceil(n/1024))+" KB";
const tool = {
 objects:["Objetos","Box"], paths:["Caminhos","Route"], patterns:["Padrões","Grid2X2"], terrain:["Terrenos","Trees"],
 tilesets:["Pisos","Layers"], walls:["Paredes","BrickWall"], portals:["Portas e janelas","DoorOpen"], roofs:["Telhados","House"],
 materials:["Materiais","Gem"], caves:["Cavernas","Mountain"], lights:["Luzes","Sun"]
};
const views = {all:["Acervo","LayoutGrid"],pending:["Revisão","CircleDashed"],changed:["Alterações","RefreshCw"],packs:["Pacotes","Package"],report:["Atividade","History"]};
const label = k => t(tool[k]?.[0] || k || "A revisar");
const simpleTools = ["objects","paths","patterns","terrain"];
const nativeTools = ["tilesets","walls","portals","materials","caves","lights","roofs"];
const companionFields = {
 walls:[["end","Terminação"]], materials:[["border","Borda do material"]], caves:[["wall","Parede da caverna"]],
 roofs:[["edge","Beiral"],["ridge","Cumeeira"],["hip","Haste diagonal"]]
};
const roles = a => a.roles.length?a.roles:[a.draft||a.suggested].filter(Boolean);
const nameOf = path => path.split("/").pop();
const ext = path => path.split(".").pop().toUpperCase();
const title = path => nameOf(path).replace(/\.[^.]+$/,"").replace(/_\d+x\d+$/i,"").replaceAll("_"," ");
const roofPart = path => /(?:^|\/)roofs\/[^/]+\/(tiles|edge|ridge|hip)\.[^.]+$/i.test(path);
const displayName = path => {
 const [file,folder,role]=path.split("/").reverse();
 return nativeTools.includes(role)&&/^(tiles?|wall|end|piso|portal|mask|edge|hip|ridge|floor|border)\./i.test(file)
   ?folder+" · "+title(path):title(path);
};
const src = (a,big=false) => "image?"+new URLSearchParams({lib,path:a.path,...(big?{large:1}:{})});
const button = (action,ico,text="",cls="",tip=text)=>`<button data-do="${action}" class="${cls}" title="${esc(tip)}" aria-label="${esc(tip)}">${ico?icon(ico):""}${esc(text)}</button>`;
const opt = (value,text,selected) => `<option value="${esc(value)}" ${selected===value?"selected":""}>${esc(text)}</option>`;
const blank = (ico,text,extra="") => `<div class="empty">${icon(ico)}<b>${esc(text)}</b>${extra}</div>`;
const modal = $("modal");
let lib=null,config,data,mode="all",role="",q="",order="",page=1,pack="",list=false;
let selected="",requestId=0,timer,noticeTimer,waiting=false,signature="",packs=[],picked=new Set(),checked=new Set();

async function api(action,params={}) {
 const response=await fetch("api",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({lib,action,...params})});
 const obj=await response.json();
 if(!response.ok) throw Error(diagnostic(obj.error)||t("Falha ao ler a resposta."));
 return obj;
}
function notice(msg,fail=false) {
 if(modal.open){
   let feedback=$("feedback");
   if(!feedback){feedback=document.createElement("p");feedback.id="feedback";feedback.role="status";modal.append(feedback)}
   feedback.className=fail?"error":"";
   feedback.textContent=msg;
   feedback.scrollIntoView({block:"nearest"});
   return;
 }
 clearTimeout(noticeTimer);
 const el=$("toast");
 el.hidden=false; el.textContent=msg; el.className=fail?"error":"";
 noticeTimer=setTimeout(()=>el.hidden=true,fail?8500:3200);
}
function show(heading,body,wide=false) {
 modal.className=wide?"wide":"";
 modal.innerHTML=`<div class="heading"><h2>${esc(heading)}</h2>${waiting?"":button("close","X","","plain",t("Fechar"))}</div>${body}`;
 if(!modal.open) modal.showModal();
}
modal.oncancel=e=>{if(waiting)e.preventDefault()};
window.addEventListener("unhandledrejection",e=>notice(e.reason.message||String(e.reason),true));
document.addEventListener("error",e=>{
 if(e.target.tagName==="IMG")e.target.outerHTML=`<span class="missing" title="${t("Prévia indisponível")}">${icon("ImageOff")}</span>`;
},true);

const pixKey = "882d24a1-5abc-48a2-b870-6e34af36dcca";
function shell(){
 const info=config.libs[lib];
 $("library").innerHTML=icon("LibraryBig")+`<strong>${esc(info?.name || t("Bibliotecas"))}</strong>`+icon("ChevronDown");
 $("library").title=t("Trocar ou adicionar biblioteca");
 $("simulate").innerHTML=icon("ScanSearch")+t("Simular alterações");
 $("simulate").disabled=!info;
 $("lower").innerHTML=(info?button("settings","Settings",t("Configurações"),"nav"):"")+
   `<button class="nav support" data-do="support" title="${t("Apoiar o Atlas")}" aria-label="${t("Apoiar o Atlas")}"><span aria-hidden="true">♥</span>${t("Apoiar o Atlas")}</button>`+
   `<div class="online"><i></i> ${t("Sessão local")} ${button("quit","Power","","plain",t("Encerrar o Atlas"))}</div>`;
}
function nav(){
 const counts=data.counts;
 const link=(k,[text,i],active,badge)=>`<button class="nav ${active?"active":""}" data-go="${k}">${icon(i)}${t(text)}${badge?`<small>${fmt(badge)}</small>`:""}</button>`;
 $("nav").innerHTML=`<h4>${t("Biblioteca")}</h4>`+Object.entries(views).map(([key,item])=>link(key,item,mode===key&&!role,
    key==="pending"?counts.pending:key==="changed"?data.draftCount:0)).join("")+
    `<h4>${t("Ferramentas")}</h4>`+Object.entries(tool).filter(([k])=>counts[k]).map(([k,item])=>link(k,item,role===k,0)).join("");
}
function toolbar(){
 $("title").textContent=role?label(role):t(views[mode][0]);
 $("tools").innerHTML=mode==="packs"?button("export","Download",t("Exportar seleção"),"primary"):
   mode==="report"?button("refresh","RefreshCw",t("Atualizar")):
   `<div class="switch">${button("grid","LayoutGrid","",!list?"on":"",t("Grade"))}${button("list","List","",list?"on":"",t("Lista"))}</div>`;
 $("filters").innerHTML=mode==="report"?"":`<label class="search">${icon("Search")}<input type="search" id="query" value="${esc(q)}" aria-label="${t("Buscar")}" placeholder="${t(mode==="packs"?"Buscar por ID ou função":"Buscar por nome ou pasta")}"><kbd>/</kbd></label>`+
    (mode==="packs"?"":`<label class="sort">${icon("ArrowUpDown")}<select id="order" aria-label="${t("Ordem")}">${opt("",t("Destaques"),order)}${opt("az",t("Nome A–Z"),order)}${opt("za",t("Nome Z–A"),order)}</select></label>`)+
    (pack?button("reset","X",pack):"");
 if($("query"))$("query").oninput=e=>{
   q=e.target.value; page=1; clearTimeout(timer);
   timer=setTimeout(()=>mode==="packs"?renderPacks():load(),200);
 };
 if($("order"))$("order").onchange=e=>{order=e.target.value;page=1;load()};
}
async function go(key="all",code=""){
 clearTimeout(timer); pack=code; q=""; page=1; selected=""; picked.clear(); checked.clear();
 role=tool[key]?key:""; mode=role?"all":key;
 document.body.classList.toggle("full",["packs","report"].includes(mode));
 toolbar();
 await load();
}
async function load(){
 const id=++requestId;
 if(mode==="packs"||mode==="report"){
   nav(); $("pages").innerHTML=""; $("detail").innerHTML="";
   if(mode==="packs"){const result=await api("packs");if(id!==requestId)return;packs=result;renderPacks()}
   else {const result=await api("report");if(id===requestId)report(result)}
   return;
 }
 const result=await api("page",{q,role,mode,page,order,pack});
 if(id!==requestId)return;
 data=result; page=data.page; nav();
 updateCount();
 if(!data.items.some(a=>a.path===selected))selected=data.items[0]?.path||"";
 picked.clear(); cards(); details(); pagination();
}
function updateCount(){
 $("count").textContent=fmt(data.found)+(data.found===1?t(" arquivo"):t(" arquivos"));
}
const editable = a=>!a.roles.length && a.state!=="removed" && ext(a.path)!=="WEBM"
  && (!a.native || a.native.primary===a.path);
function cards(){
 if(!data.items.length){
   $("content").innerHTML=blank("Images",!data.total?t("Simule a biblioteca para localizar as imagens."):mode==="pending"&&!q?t("Não há itens para revisar."):mode==="changed"&&!q?t("Nenhuma alteração na última simulação."):t("Nenhum arquivo encontrado."),
    !data.total?button("simulate","ScanSearch",t("Simular"),"primary"):button("reset","ArrowLeft",t("Voltar ao acervo")));
   return;
 }
 $("content").innerHTML=`<div class="cards ${list?"list":""}">`+data.items.map((a,i)=>{
   const status=a.draft?t("Rascunho"):({added:t("Novo"),removed:t("Retirado"),modified:t("Alterado")}[a.state]||"");
   const name=displayName(a.path);
   return `<article class="${a.path===selected?"selected":""}">
    <button class="card" data-index="${i}" title="${esc(a.path)}">
    <span class="art">${a.state==="removed"?icon("ImageOff"):`<img alt="" loading="lazy" src="${esc(src(a))}">`}</span>
    <span class="caption"><strong>${esc(name)}</strong><small>${esc(roles(a).map(label).join(", ")||t("A revisar"))}<em>·</em>${esc(ext(a.path))}</small></span>
    ${status?`<span class="flag">${status}</span>`:""}</button>
    ${editable(a)?`<input type="checkbox" data-pick="${i}" ${picked.has(a.path)?"checked":""} aria-label="${t("Selecionar")} ${esc(name)}">`:""}
    </article>`;
 }).join("")+"</div>";
 $("content").scrollTop=0;
}
function pagination(){
 const max=Math.max(1,Math.ceil(data.found/data.limit));
 $("pages").innerHTML=`<span>${fmt(data.found?(page-1)*data.limit+1:0)}–${fmt(Math.min(page*data.limit,data.found))} ${t("de")} ${fmt(data.found)}</span>
 <div class="spacer"></div>${button("prev","ChevronLeft","","plain",t("Página anterior"))}
 <input id="page" type="number" aria-label="${t("Página")}" min="1" max="${max}" value="${page}"> / ${fmt(max)}
 ${button("next","ChevronRight","","plain",t("Próxima página"))}`;
 document.querySelector('[data-do="prev"]').disabled=page===1;
 document.querySelector('[data-do="next"]').disabled=page===max;
 $("page").onchange=e=>{page=Number(e.target.value)||1;load()};
}
function current(){return data.items.find(r=>r.path===selected)}
function line(k,v){return `<div class="line"><span>${esc(k)}</span><strong>${esc(v)}</strong></div>`}
function suggestComponent(siblings,key){
 return siblings.find(path=>nameOf(path).replace(/\.[^.]+$/,"").toLowerCase()===key)||"";
}
const componentPath = input => input.value.trim().replaceAll("\\","/");
function suggestComponents(siblings){
 if(!$("native-options"))return;
 $("native-options").innerHTML=siblings.map(path=>opt(path,path)).join("");
 for(const input of document.querySelectorAll("#native-fields [data-component]")){
   if(!input.value && !input.dataset.edited && document.activeElement!==input){
     input.value=suggestComponent(siblings,input.dataset.component);
     input.onchange();
   }
 }
}
function componentValues(primary){
 const fields={}, seen=new Set([primary.toLowerCase()]);
 for(const input of document.querySelectorAll("#native-fields [data-component]")){
   const path=componentPath(input);
   if(!path || seen.has(path.toLowerCase())){
     input.focus();
     notice(input.labels[0].textContent+t(" requer uma imagem diferente das demais."),true);
     return null;
   }
   seen.add(path.toLowerCase());
   fields[input.dataset.component]=path;
 }
 return fields;
}
function nativeForm(a, siblings){
 const role=$("assign").value, panel=$("native-fields");
 if(!nativeTools.includes(role)){panel.replaceChildren();return}
 const sourceName=title(a.path);
 const parent=a.path.split("/").at(-2);
 const name=a.native?.name||(/^(piso|wall|portal|tiles?|floor|mask)$/i.test(sourceName)?parent||sourceName:sourceName);
 const help={
   tilesets:t("Imagem quadrada com 4 × 4 peças. O Atlas prepara a malha de 1.024 px."),
   walls:t("Use uma faixa horizontal para a parede e outra imagem para a ponta."),
   portals:t("Porta ou janela de um quadrado. Use uma imagem de 200 × 200 ou 256 × 256 px."),
   materials:t("Use uma textura interna quadrada e opaca. Associe a faixa horizontal da borda."),
   caves:t("Use uma textura de piso quadrada e opaca. Associe a faixa horizontal da parede, sem trechos vazios."),
   lights:t("Use uma máscara quadrada e opaca em tons de cinza. As áreas claras emitem mais luz."),
   roofs:t("Comece pela textura de telhas (tiles). Confira as três faixas horizontais sugeridas na mesma pasta ou escolha outras imagens.")
 };
 panel.innerHTML=`<label for="native-name">${t("Nome da amostra")}</label>
 <input id="native-name" class="stretch" maxlength="60" value="${esc(name)}"><small>${help[role]}</small>`;
 const fields=companionFields[role];
 if(!fields)return;
 panel.insertAdjacentHTML("beforeend",'<datalist id="native-options"></datalist>');
 for(const [key,fieldLabel] of fields){
   const text=t(fieldLabel);
   const suffix=fields.length===1?"":"-"+key;
   const id="native-component"+suffix, preview="native-preview"+suffix;
   const part=a.native?.role===role?a.native[key]:"";
   panel.insertAdjacentHTML("beforeend",`<label for="${id}">${text}</label>
   <input id="${id}" data-component="${key}" class="stretch" list="native-options" placeholder="${t("Caminho relativo da imagem")}" value="${esc(part)}">
   <div id="${preview}" class="component-preview"></div>`);
   const input=$(id);
   input.oninput=()=>{input.dataset.edited="true";input.title="";$(preview).replaceChildren()};
   input.onchange=()=>{
     const path=componentPath(input);
     input.title=path;
     $(preview).innerHTML=path?`<img alt="${t("Prévia")} · ${text}" src="${esc(src({path}))}"><small>${esc(nameOf(path))}</small>`:"";
   };
   if(part)input.onchange();
 }
 suggestComponents(siblings);
}
async function details(draft=null){
 const a=current(),el=$("detail");
 if(!a){el.innerHTML="";return}
 const active=roles(a);
 const methods=picked.size?[...simpleTools]:[...simpleTools,...nativeTools];
 const form=editable(a)||picked.size?`<h4>${t("Classificar")} ${picked.size?fmt(picked.size)+t(" itens"):""}</h4>
   <select id="assign" aria-label="${t("Ferramenta do Dungeondraft")}">${opt("",t("Automático"),a.draft)}${methods.map(k=>opt(k,label(k),a.draft)).join("")}</select>
   <div id="native-fields"></div>
   ${button("assign","Check",t("Salvar rascunho"),"stretch")}<small>${t("Aplicado na próxima simulação. “Automático” remove a escolha manual.")}</small>`:"";
 el.innerHTML=`<div class="heading"><h3>${t("Detalhes")}</h3>${button("copyPath","Copy","","plain",t("Copiar caminho completo"))}</div>
 <div class="preview">${a.state==="removed"?icon("ImageOff"):`<img src="${esc(src(a,true))}" alt="${esc(title(a.path))}">${button("zoom","Maximize2","","float",t("Ampliar imagem"))}`}</div>
 <h2>${esc(displayName(a.path))}</h2>
 <div class="chips">${active.map(r=>`<span>${icon(tool[r]?.[1]||"Box")}${esc(label(r))}</span>`).join("")||`<span>${t("A revisar")}</span>`}</div>
 ${editable(a)&&!picked.size&&roofPart(a.path)&&!/^tiles$/i.test(title(a.path))?`<p>${t("Para montar este telhado, selecione")} <strong>tiles</strong> ${t("da mesma pasta em Revisão.")}</p>`:""}
 ${form}
 ${a.native?.primary && a.native.primary!==a.path?`<p>${t("Componente vinculado a")} <strong>${esc(a.native.name)}</strong>${t(". Edite o rascunho em")} <strong>${esc(displayName(a.native.primary))}</strong>.</p>`:""}
 <h4>${t("Arquivo")}</h4>${line(t("Formato"),ext(a.path))}<div id="dims"></div>
 <div class="path">${esc(a.path)}</div>
 ${a.reason&&!a.draft?`<p>${esc(diagnostic(a.reason))}</p>`:""}
 ${a.packs.length?`<h4>${t("Pacotes vinculados")}</h4>${a.packs.map(c=>button("pack-"+c,"Package",c,"stretch")).join("")}`:""}
 `;
 el.scrollTop=0;
 let siblings=[];
 const assignment=$("assign");
 if(assignment){
   assignment.onchange=()=>nativeForm(a,siblings);
   if(draft)assignment.value=draft.role;
   nativeForm(a,siblings);
   if(draft){
     if($("native-name"))$("native-name").value=draft.name;
     for(const field of draft.components){
       const input=$(field.id);
       input.value=field.value;
       if(field.edited)input.dataset.edited=field.edited;
       input.onchange();
     }
   }
 }
 if(ext(a.path)!=="WEBM"&&a.state!=="removed")try{
   const r=await api("info",{path:a.path});
   if(a===current()&&$("dims")){
     $("dims").innerHTML=line(t("Dimensões"),fmt(r.width)+" × "+fmt(r.height)+" px")+line(t("Tamanho"),size(r.size));
     siblings=r.siblings||[];
     if(assignment&&assignment===$("assign"))suggestComponents(siblings);
   }
 }catch{if(a===current()&&$("dims"))$("dims").textContent=t("Origem indisponível")}
}
function renderPacks(){
 const rows=packs.filter(p=>(p.code+" "+p.roles.map(label).join(" ")).toLowerCase().includes(q.toLowerCase()));
 $("count").textContent=fmt(rows.length)+t(" pacotes");
 $("content").innerHTML=`<table><thead><tr><th><input id="all" title="${t("Selecionar os resultados")}" type="checkbox"></th><th>${t("Pacote")}</th><th>${t("Ferramentas")}</th><th>${t("Texturas")}</th><th>${t("Tamanho")}</th><th>${t("Origem")}</th><th></th></tr></thead><tbody>`+
 rows.map(p=>`<tr><td><input type="checkbox" data-code="${p.code}" aria-label="${p.code}" ${checked.has(p.code)?"checked":""}></td>
 <td><b>${p.code}</b></td><td>${esc(p.roles.map(label).join(", "))}</td><td>${fmt(p.count)}</td><td>${size(p.size)}</td><td>${p.private?t("Privado"):t("Publicado")}</td>
 <td>${button("open-"+p.code,"Images",t("Ver itens"),"plain")}</td></tr>`).join("")+"</tbody></table>"+(!rows.length?blank("Package",t("Nenhum pacote encontrado.")):"");
 $("all").onchange=e=>{rows.forEach(p=>e.target.checked?checked.add(p.code):checked.delete(p.code));renderPacks()};
 $("all").checked=!!rows.length&&rows.every(p=>checked.has(p.code));selection();
}
function selection(){
 $("pages").textContent=fmt(checked.size)+t(" selecionados • ")+size(packs.reduce((n,p)=>n+(checked.has(p.code)?p.size:0),0));
 document.querySelector('[data-do="export"]').disabled=!checked.size;
}
function summary(r){
 return line(t("Arquivos conferidos"),fmt(r.scanned))+line(t("Novos"),fmt(r.added))+line(t("Alterados"),fmt(r.modified))+line(t("Removidos"),fmt(r.removed))+
 line(t("A revisar"),fmt(r.pending_total))+line(t("Texturas a gerar"),fmt(r.render))+line(t("Texturas preservadas por remoção"),fmt(r.retained))+
 line(t("Pacotes a gerar"),fmt(r.rebuild?.length))+line(t("Pacotes intactos"),fmt(r.unchanged));
}
let lastReport;
function report(r){
 lastReport=r;
 $("count").textContent=t("Revisão ")+(data.revision==="empty"?t("inicial"):data.revision);
 const last=r.activity;
 $("content").innerHTML=`<div class="report"><section><h3>${t("Última operação")}</h3>
 <p>${esc(diagnostic(last.error)||last.export?.folder||(last.end?date(last.end*1000):r.status.time?date(r.status.time):t("Sem registros.")))}</p>
 ${r.status.error?`<p class="error">${esc(diagnostic(r.status.error))}</p>`:""}
 ${r.summary.scanned!==undefined?summary(r.summary):last.result?summary(last.result):""}
 <h4>${t("Relatórios e inventário")}</h4><div class="path">${esc(r.folder)}</div>${button("reports","Copy",t("Copiar pasta"))}
 </section><section><h3>${t("Revisões privadas")}</h3>
 ${r.history.map(h=>`<p>${date(h.time)}<br><b>${esc(h.revision)}</b></p>${line(t("Texturas"),fmt(h.render))}${line(t("Pacotes"),fmt(h.packs))}${line(t("Reutilizados"),fmt(h.reused))}`).join("")||`<p>${t("Nenhuma revisão privada gerada.")}</p>`}
 </section></div>`;
}

function libraries(){
 show(t("Bibliotecas"),Object.entries(config.libs).map(([key,item])=>`<button class="lib" data-lib="${esc(key)}">${icon(lib===key?"CircleCheck":"LibraryBig")}<div><b>${esc(item.name)}</b><small>${esc(item.root)}</small></div></button>`).join("")+
 `<form id="add"><h4>${t("Adicionar biblioteca")}</h4><input required id="newName" placeholder="${t("Nome da biblioteca")}" maxlength="60">
 <div class="row"><input required id="folder" placeholder="${t("Caminho da pasta de imagens")}">${button("browse","FolderOpen","","",t("Escolher pasta"))}</div>
 <button type="submit" class="primary stretch">${icon("Plus")} ${t("Adicionar e simular")}</button></form>`);
 $("add").onsubmit=async e=>{
   e.preventDefault();config=await api("add",{name:$("newName").value,root:$("folder").value});lib=config.active;
   modal.close();shell();await go();await run("simulate");
 };
}
function settings(){
 const info=config.libs[lib];
 show(t("Configurações"),`<h4>${t("Nome da biblioteca")}</h4><input id="rename" class="stretch" aria-label="${t("Nome da biblioteca")}" maxlength="60" value="${esc(info.name)}"><div class="path">${esc(info.root)}</div>
 <label class="row"><input id="manual" type="checkbox" ${info.manual?"checked":""}>${t("Revisar novas imagens antes de incluir")}</label>
 <p>${t("Itens sem função vão para Revisão. Vínculos existentes são mantidos.")}</p>
 <label class="row"><input id="strict" type="checkbox" ${info.strict?"checked":""}>${t("Recalcular todas as assinaturas")}</label>
 <p>${t("Ative se uma cópia manteve as datas e os tamanhos. A leitura completa pode demorar.")}</p>
 ${line(t("Empacotador"),"GoPackager") + line(t("Novos lotes"),t("Até 512 texturas")) + line(t("Destino"),t("Revisão privada"))}
 <p>${t("Os originais e os pacotes publicados ficam preservados. Arquivos retirados continuam disponíveis em mapas antigos.")}</p>${button("save","Check",t("Salvar"),"primary stretch")}`);
}
const phases={scanning:"Conferindo arquivos",seeding:"Importando inventário",checking_packs:"Conferindo pacotes",building:"Gerando pacote",verified:"Pacote verificado",complete:"Concluindo",planned:"Organizando catálogo",unchanged:"Sem alterações"};
async function run(action,options={},resume=false){
 if(waiting)return;
 waiting=true;
 const heading={simulate:t("Simulando alterações"),generate:t("Gerando revisão privada"),export:t("Exportando pacotes")}[action];
 show(heading,`<progress></progress><p id="progress">${t("Preparando a operação…")}</p>`);
 try{
   let status=resume?await api("status"):await api(action,options);
   while(status.busy){
     const p=status.progress||{};
     $("progress").textContent=[t(phases[p.state])||heading,p.pack,p.scanned?fmt(p.scanned)+t(" arquivos"):"",p.total?fmt(p.completed)+t(" de ")+fmt(p.total):""].filter(Boolean).join(" · ");
     const bar=modal.querySelector("progress");
     if(p.total){bar.max=p.total;bar.value=p.completed||0}
     await new Promise(resolve=>setTimeout(resolve,600)); status=await api("status");
   }
   waiting=false;
   if(status.error)throw Error(diagnostic(status.error));
   if(status.export){
     show(t("Exportação concluída"),`<p>${fmt(status.export.count)} ${t("pacotes conferidos e copiados para")}</p><div class="path">${esc(status.export.folder)}</div>${button("reports","Copy",t("Copiar caminho"),"stretch")}`);
     return;
   }
   const r=status.result;
   signature=r.signature;
   await go();
   const changes=r.added||r.modified||r.removed||r.render;
   if(action==="simulate"){
     show(t("Resultado da simulação"),summary(r)+`<p>${changes?t("A geração cria uma revisão privada. Os pacotes publicados permanecem intactos."):t("Tudo em dia. Nenhum pacote precisa ser gerado.")}</p>`+
       (changes?button("generate","Play",t("Gerar revisão privada"),"primary stretch")+button("changes","ListFilter",t("Ver alterações"),"stretch"):"")+
       (r.pending_total?button("review","CircleDashed",t("Revisar pendências"),"stretch"):""));
   }else show(t("Revisão concluída"),`<p>${fmt(r.rebuild.length)} ${t("pacotes processados. Nenhuma publicação foi feita.")}</p>`+button("packages","Package",t("Ver pacotes"),"primary stretch"));
 }catch(err){
   waiting=false;
   show(t("Operação interrompida"),`<p class="error">${esc(err.message)}</p><p>${t("Confira o registro em Atividade. Os pacotes anteriores foram preservados.")}</p>`+button("close","X",t("Fechar")));
 }
}
async function action(k){
 switch(k){
 case "addLibrary":libraries();break;
 case "close":modal.close();break;
 case "browse":{const r=await api("browse");if(r.folder)$("folder").value=r.folder;break}
 case "settings":settings();break;
 case "save":config=await api("settings",{strict:$("strict").checked,manual:$("manual").checked,name:$("rename").value});shell();modal.close();notice(t("Configurações salvas. Simule para atualizar o plano."));break;
 case "simulate":await run("simulate");break;
 case "generate":await run("generate",{signature});break;
 case "review":case "changes":case "packages":modal.close();await go({review:"pending",changes:"changed",packages:"packs"}[k]);break;
 case "refresh":await load();break;
 case "reset":await go();break;
 case "grid":case "list":list=k==="list";toolbar();await load();break;
 case "prev":case "next":page+=k==="prev"?-1:1;await load();break;
 case "zoom":show(title(selected),`<img class="zoom" alt="${t("Prévia ampliada")}" src="${esc(src(current(),true))}">`,true);break;
 case "support":
   show(t("Apoiar o Atlas"),`<p>${t("O Atlas é gratuito. Se ele ajudou nos seus mapas, você pode apoiar o desenvolvimento com qualquer valor.")}</p>
     <a class="kofi" href="https://ko-fi.com/vitubeck256" target="_blank" rel="noopener noreferrer">${t("Apoiar no Ko-fi ↗")}</a>
     <h4>${t("Pix · chave aleatória")}</h4>
     <code class="pix-key">${pixKey}</code>
     ${button("copyPix","Copy",t("Copiar chave Pix"),"stretch")}
     <p>${t("Confira o destinatário no aplicativo do banco antes de confirmar.")}</p>`);
   break;
 case "copyPix":
   try{await navigator.clipboard.writeText(pixKey);notice(t("Chave Pix copiada."))}
   catch{notice(t("Selecione a chave acima e copie manualmente."),true)}
   break;
 case "copyPath":case "reports":{
   const path=k==="copyPath"?config.libs[lib].root+"\\"+selected.replaceAll("/","\\"):document.querySelector(modal.open?"dialog .path":".report .path").textContent;
   await navigator.clipboard.writeText(path);notice(t("Caminho copiado."));break}
 case "assign":{
   const paths=picked.size?[...picked]:[selected];
   const role=$("assign").value;
   const name=$("native-name")?.value.trim();
   const fields=componentValues(selected);
   if(!fields)break;
   await api("assign",{paths,role,name,...fields});await load();
   notice(t("Rascunho salvo. Simule para conferir as mudanças."));break}
 case "export": show(t("Exportar seleção"),`<p>${t("Copiar")} ${fmt(checked.size)} ${t("pacotes para uma nova pasta local e verificar as cópias?")}</p><p>${t("Não instale duas versões com o mesmo ID. A exportação não altera o Dungeondraft.")}</p>`+button("confirm","Download",t("Exportar cópias"),"stretch primary"));break;
 case "confirm":await run("export",{codes:[...checked]});break;
 case "quit":show(t("Encerrar o Atlas?"),`<p>${t("O catálogo e os rascunhos ficam salvos.")}</p>`+button("stop","Power",t("Encerrar sessão"),"stretch"));break;
 case "stop":await api("quit");modal.close();document.body.className="closed";document.body.innerHTML=blank("CircleCheck",t("Sessão encerrada. Você pode fechar esta aba."));break;
 default:
   if(k.startsWith("open-"))await go("all",k.slice(5));
   if(k.startsWith("pack-")){await go("packs");q=k.slice(5);$("query").value=q;renderPacks()}
 }
}
document.addEventListener("click",async e=>{
 const b=e.target.closest("button");
 if(!b||waiting)return;
 if(b.dataset.do){e.preventDefault();await action(b.dataset.do)}
 else if(b.dataset.go)await go(b.dataset.go);
 else if(b.dataset.lib){
   config=await api("select",{lib:b.dataset.lib});lib=config.active;modal.close();shell();await go();
 }else if(b.dataset.index!==undefined){
   selected=data.items[b.dataset.index].path;
   document.querySelector("article.selected")?.classList.remove("selected");
   b.closest("article").classList.add("selected");details();
 }
});
document.addEventListener("change",e=>{
 const {pick,code}=e.target.dataset;
 if(pick!==undefined){const path=data.items[pick].path;e.target.checked?picked.add(path):picked.delete(path);details()}
 if(code){e.target.checked?checked.add(code):checked.delete(code);$("all").checked=[...document.querySelectorAll("[data-code]")].every(b=>b.checked);selection()}
});
document.addEventListener("keydown",e=>{
 if(e.key==="/"&&!modal.open&&$("query")&&document.activeElement.tagName!=="INPUT"){e.preventDefault();$("query").focus()}
});
$("library").onclick=libraries;
$("simulate").onclick=()=>run("simulate");
function emptyLibrary(){
 $("title").textContent=t("Acervo");
 $("content").innerHTML=blank("LibraryBig",t("Adicione a pasta de imagens que deseja converter."),
   button("addLibrary","Plus",t("Adicionar biblioteca"),"primary"));
}

function setLocale(value){
 locale=value==="pt-BR"?"pt-BR":"en-US";
 document.documentElement.lang=locale;
 document.title=t("Atlas • Biblioteca para Dungeondraft");
 $("detail").setAttribute("aria-label",t("Detalhes do arquivo"));
 const toggle=$("language");
 toggle.disabled=false;
 toggle.title=locale==="en-US"?"Mudar para português (Brasil)":"Switch to English (US)";
 toggle.setAttribute("aria-label",toggle.title);
 toggle.lang=locale==="en-US"?"pt-BR":"en-US";
}

function redrawLanguage(){
 $("toast").hidden=true;
 shell();
 if(!lib){emptyLibrary();return}
 toolbar();
 if(!data)return;
 nav();
 if(mode==="packs"){renderPacks();return}
 if(mode==="report"){if(lastReport)report(lastReport);return}
 // Preserve unsaved component paths, tool choice, selections and scroll position.
 const scroll=$("content").scrollTop, detailScroll=$("detail").scrollTop;
 const draft=$("assign") && {
   role:$("assign").value, name:$("native-name")?.value,
   components:[...document.querySelectorAll("[data-component]")].map(input=>({
     id:input.id,value:input.value,edited:input.dataset.edited
   }))
 };
 updateCount();
 cards();pagination();details(draft);
 $("content").scrollTop=scroll;
 $("detail").scrollTop=detailScroll;
}

$("language").onclick=async()=>{
 const toggle=$("language");
 if(waiting||!config||toggle.disabled)return;
 toggle.disabled=true;
 try{
   const result=await api("language",{locale:locale==="en-US"?"pt-BR":"en-US"});
   config.locale=result.locale;
   setLocale(config.locale);
   redrawLanguage();
 }finally{toggle.disabled=false}
};

async function start(){
 config=await api("init");lib=config.job.busy?config.job.lib:config.active;
 setLocale(config.locale);shell();
 if(!lib){emptyLibrary();return}
 if(config.job.busy){await run(config.job.action,{},true);if(data)return}
 await go();
}
start().catch(err=>{
 $("content").innerHTML=blank("AlertTriangle",err.message,button("addLibrary","LibraryBig",t("Bibliotecas")));
});
