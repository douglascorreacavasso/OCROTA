"use strict";
const G=require("./cain24/R17/motores/grafo_aprendizado.js");
let s="";process.stdin.setEncoding("utf8");
process.stdin.on("data",x=>{s+=x;if(s.length>10000000)process.exit(2)});
process.stdin.on("end",()=>{const events=JSON.parse(s);
const g=new G("ocrota-cain-document",{armazenamento:null,tarefa:"ocr-document-review"});
const filters=new Set(["identity","autocontrast","contrast","sharp"]);
for(const e of events){
if(!/^[0-9a-f]{64}$/.test(e.id)||!Array.isArray(e.path)||e.path.length!==2||
!filters.has(e.path[0])||!["psm6","psm11"].includes(e.path[1])||typeof e.ok!=="boolean")throw Error("Invalid feedback");
g.registrar("document-approved",e.path[0],"filtered-document",e.ok,1,null,e.id+"-filter");
g.registrar("filtered-document",e.path[1],"reviewed-text",e.ok,1,null,e.id+"-psm");
}console.log(JSON.stringify(g.exportarJson()));});
