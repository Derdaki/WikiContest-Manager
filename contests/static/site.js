const root=document.documentElement;
root.classList.toggle("dark",localStorage.getItem("theme")==="dark"||(!localStorage.getItem("theme")&&matchMedia("(prefers-color-scheme:dark)").matches));
document.querySelector("#theme").onclick=()=>localStorage.setItem("theme",root.classList.toggle("dark")?"dark":"light");
for(const btn of document.querySelectorAll("button:not(.primary)"))btn.classList.add("cdx-button");
document.querySelector("#print")?.addEventListener("click",()=>window.print());
let expandedForPrint=[];
window.addEventListener("beforeprint",()=>{
 expandedForPrint=Array.from(document.querySelectorAll(".evidence:not([open]),.timeline details:not([open])"));
 for(const panel of expandedForPrint)panel.open=true;
});
window.addEventListener("afterprint",()=>{
 for(const panel of expandedForPrint)panel.open=false;
 expandedForPrint=[];
});
const find=document.querySelector("#find");
const excluded=document.querySelector("#show-hidden");
const selectAll=document.querySelector("#select-visible");
function filterSources(){
 const term=find.value.trim().toLocaleLowerCase();
 for(const row of document.querySelectorAll(".branch")){
    row.hidden=(!excluded.checked && !!row.dataset.excluded) || !row.dataset.title.toLocaleLowerCase().includes(term);
    if(row.hidden)row.querySelector("input").checked=false;
 }
 if(selectAll)selectAll.checked=false;
}
find?.addEventListener("input",filterSources);
excluded?.addEventListener("change",filterSources);
selectAll?.addEventListener("change",()=>{
 for(const box of document.querySelectorAll(".branch:not([hidden]) input[type=checkbox]"))box.checked=selectAll.checked;
});
const queue=document.querySelector("[data-poll]");
if(queue){
 let checking=false;
 const check=async()=>{
    if(document.hidden || checking)return;
    checking=true;
    try{
      const response=await fetch(queue.dataset.poll,{credentials:"same-origin",redirect:"error",cache:"no-store"});
      if(!response.ok)return;
      const work=await response.json();
      if(work.state!==queue.dataset.state || work.phase!==queue.dataset.phase){
          if(!document.querySelector("form:focus-within") && !document.querySelector("#find"))location.reload();
          else if(!document.querySelector("#find"))return;
          else queue.dataset.changed="true";
      }
      for(const el of queue.querySelectorAll("[data-progress]"))el.textContent=work[el.dataset.progress];
      const bar=queue.querySelector("progress");
      if(bar && work.total){bar.max=work.total;bar.value=work.checked;}
    }catch{/* Keep the last complete snapshot on connection loss. */}
    finally{checking=false;}
 };
 setInterval(check,12000);
}
const editor=document.querySelector("#rule-editor");
if(editor){
 const ltr=value=>"\u2066"+value+"\u2069";
 const name=el=>el.selectedOptions[0]?.textContent||"";
 const preview=()=>{
  const form=editor.elements;
  const scope=form.scope.value;
  editor.querySelectorAll("[data-level]").forEach(box=>box.hidden=box.dataset.level!==scope);
  const cap=editor.querySelector("[data-cap]");
  cap.hidden=scope==="article";
  const parts=[];
  for(const pair of editor.querySelectorAll(".criterion")){
    const m=pair.querySelector("select"), n=pair.querySelector("input");
    const numeric=m.value && !["manual","marker"].includes(m.value);
    n.disabled=!numeric;
    n.required=!!numeric;
    n.parentElement.hidden=!numeric;
    if(m.value)parts.push(name(m)+(numeric?" "+ltr("≥ "+(n.value||"…")):""));
  }
  const title=scope==="article"?form.article.value:scope==="type"?name(form.category):scope==="section"?name(form.section):name(form.scope);
  document.getElementById("rule-preview").textContent=[title,form.limit.value&&!cap.hidden?ltr("≤ "+form.limit.value):"",name(form.logic),...parts,form.hours.value?form.hours.labels[0].textContent+" "+form.hours.value:"",form.auto.checked?form.auto.labels[0].textContent:editor.dataset.held,form.expire_release.checked&&form.hours.value?form.expire_release.labels[0].textContent:""].filter(Boolean).join(" · ");
 };
 editor.addEventListener("input",preview);
 editor.addEventListener("change",preview);
 preview();
}
const calc=document.querySelector(".calc");
if(calc){
 const update=()=>{
  const [a,b,n]=Array.from(calc.querySelectorAll("input"),x=>x.validity.valid?x.valueAsNumber:NaN);
  document.querySelector("#sum").textContent=Number.isFinite(a+b+n)?a+" + "+b+" = "+(a+b)+(a+b>n?" > ":" ≤ ")+n:"…";
 };
 calc.addEventListener("input",update);update();
}
document.addEventListener("submit",()=>document.querySelector("#busy").hidden=false);
window.addEventListener("pageshow",()=>document.querySelector("#busy").hidden=true);
