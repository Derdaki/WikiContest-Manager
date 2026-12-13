const root=document.documentElement;
root.classList.toggle("dark",localStorage.getItem("theme")==="dark"||(!localStorage.getItem("theme")&&matchMedia("(prefers-color-scheme:dark)").matches));
document.querySelector("#theme").onclick=()=>localStorage.setItem("theme",root.classList.toggle("dark")?"dark":"light");
for(const btn of document.querySelectorAll("button:not(.primary)"))btn.classList.add("cdx-button");
document.querySelector("#print")?.addEventListener("click",()=>window.print());
document.querySelector("#find")?.addEventListener("input",e=>{
 for(const row of document.querySelectorAll(".branch"))row.hidden=!row.dataset.title.toLowerCase().includes(e.target.value.toLowerCase());
});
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
