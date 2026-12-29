// Optional Node.js check of the embedded form logic, without a DOM dependency.
const fs = require("node:fs"), vm=require("node:vm"), path=require("node:path");
const assert = require("node:assert/strict");
const html = fs.readFileSync(path.join(__dirname, "..", "BRIEF.html"), "utf8");
const elements={};
let blob, copied;
const doc = {
 getElementById(id){return elements[id]},
 createElement(){return {value:"", children:[],append(...items){this.children.push(...items)},
   addEventListener(e,fn){this[e]=fn},remove(){},click(){},focus(){},select(){},
   querySelectorAll(){return this.children.map(x=>x.children[0]).filter(n=>n.checked)}}},
 body:{append(x){assert.ok(x.download.endsWith(".md"))}}
};
for (let [,id] of html.matchAll(/ id="([^"]+)"/g))elements[id]=doc.createElement();
for(let [,id,value] of html.matchAll(/<select id="([^"]+)"><option>([^<]+)/g))elements[id].value=value;
const env={document:doc,Blob, navigator:{clipboard:{writeText(text){copied=text}}},
 URL:{createObjectURL(data){blob=data;return "blob:test"}},setTimeout(){}};
vm.runInNewContext(html.split("<script>")[1].split("</script>")[0],env);
async function run(){
 assert.ok(elements.copy.disabled);
 elements.story.value="雨 <b> & 机械臂"; elements.fps.value="60 fps";
 elements.duration.value="15 秒";elements.extra.value="只做环境音";
 const chips=elements.mods.children.map(x=>x.children[0]);
 assert.equal(chips.length,12);
 for(const c of chips)c.checked=["industrial","scifi"].includes(c.value);
 elements.fields.input();
 assert.equal(elements.copy.disabled,false);
 await elements.copy.click();
 elements.save.click();
 assert.equal(await blob.text(),copied);
 for(const term of ["15 秒","60 fps","只做环境音","雨 <b> & 机械臂","工业机械与机器人","## 科幻设备与基地","G5"])assert.ok(copied.includes(term));
 assert.ok(!copied.includes("## 航空、座舱"));
 elements.story.value="";elements.fields.change();assert.ok(elements.save.disabled);
 console.log("OK: 12 modules, selection, copy/save payload and empty-state checks.");
}
run().catch(e=>{console.error(e);process.exitCode=1});
