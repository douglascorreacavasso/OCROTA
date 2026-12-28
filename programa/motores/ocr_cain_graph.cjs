"use strict";
const G=require("./cain24/R17/motores/grafo_aprendizado.js");
let s="";process.stdin.setEncoding("utf8");
process.stdin.on("data",x=>{s+=x;if(s.length>10000000)process.exit(2)});
process.stdin.on("end",()=>{const events=JSON.parse(s);
const g=new G("ocrota-cain-document",{armazenamento:null,tarefa:"ocr-document-review"});
const filters=new Set(["identity","autocontrast","contrast","sharp","median"]);
for(const e of events){
if(!/^[0-9a-f]{64}$/.test(e.id)||!Array.isArray(e.path)||![2,3].includes(e.path.length)||
!e.path.slice(0,-1).every(x=>filters.has(x))||!["psm6","psm11"].includes(e.path.at(-1))||typeof e.ok!=="boolean")throw Error("Invalid feedback");
g.registrar("document-approved",e.path[0],"filtered-document",e.ok,1,null,e.id+"-filter");
if(e.path.length===3)g.registrar("filtered-document",e.path[1],"combined-document",e.ok,1,null,e.id+"-second");
g.registrar(e.path.length===3?"combined-document":"filtered-document",e.path.at(-1),"reviewed-text",e.ok,1,null,e.id+"-psm");
}console.log(JSON.stringify(g.exportarJson()));});
