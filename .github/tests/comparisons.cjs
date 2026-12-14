// Run with node .github/tests/comparisons.cjs from the repository.
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const read=f=>fs.readFileSync(path.resolve(__dirname,'../../exams',f),'utf8');
const script=read('index.html').split('<script>')[1].split('</script>')[0];
new vm.Script(script);
const ctx=vm.createContext({});
const get=(a,b)=>script.slice(script.indexOf(a),script.indexOf(b,script.indexOf(a)+1));
vm.runInContext(get('const esc=','\n')+get('const signs97=','function sceneResult96'),ctx);
const lessons=new Map();
let total=0, pairs=0;
for(const [grade,subjects] of Object.entries(JSON.parse(read('data/index.json')))){
 for(const {s} of subjects){
  const d=JSON.parse(read('data/'+grade+'-'+s+'.json'));
  for(const group of [...d.lessons,...d.exams]){
   const questions=group.q||group.sec.flatMap(sec=>sec.q);
   lessons.set(group.id,questions);
   for(const q of questions){
    const ids=ctx.choiceIndexes99(q),pair=ctx.relation99(q);
    total++;
    assert(ids.length>=2,q.q);
    if(!pair)continue;
    pairs++;
    const opts=ids.map(i=>q.o[i]);
    assert(!opts.includes('≠')||opts.every(x=>['=','≠'].includes(x)),q.q);
    assert.match(ctx.prompt99(q),/class="pair99" dir="ltr"/);
    assert.equal((ctx.prompt99(q).match(/<bdo dir="ltr">/g)||[]).length,1,q.q);
    for(const i of ids)assert(ctx.correction99(q,i).startsWith(ctx.comparison97(q.o[i],true)));
   }
  }
 }
}
function check(id,index,choices,answer){
 const q=lessons.get(id)[index],ids=Array.from(ctx.choiceIndexes99(q));
 assert.deepEqual(ids,choices);
 assert(ids.includes(answer));
 assert(ctx.correction99(q,answer).includes('class="sign97"'));
}
check('b6-math-2',0,[2,3],3);
check('b6-math-2',2,[2,3],3);
check('b7-math-13',11,[1,2],1);
check('b10-math-2',25,[0,1,2,3],0);
const q=lessons.get('b6-math-2')[0];
assert.match(ctx.prompt99(q),/٥٢٠\u202f٠٣١ □ ٥٢١\u202f٠٣١/);
assert.match(ctx.correction99(q,3),/٥٢٠\u202f٠٣١ &lt; ٥٢١\u202f٠٣١/);
assert.match(ctx.spoken99(q),/٥٢٠٠٣١، فراغ، ٥٢١٠٣١/);
assert(!ctx.comparison97('<img src=x>').includes('<img'));
assert(ctx.verifiedFive99(Array(5).fill(['?', ['a','b']]),[0,0],[0,1,0,0,0],1));
assert(!ctx.verifiedFive99(Array(5).fill(['?', ['a','b']]),[0,0],[0,1,0,0,0],2));
console.log({total,pairs});
// Numeric distractors must remain distinct even when written as decimals.
function uniqueValues(options){
 const values=options.map(s=>{
  const [n,d='1']=s.replace(/[٠-٩]/g,x=>String(x.charCodeAt(0)-1632)).replace(/[٫,]/g,'.').split(/[/⁄]/);
  return Number(n)/Number(d);
 });
 assert(values.every(Number.isFinite),options.join(' '));
 assert.equal(new Set(values).size,values.length,options.join(' '));
}
for(const [id,indices] of Object.entries({
 'b11-basicmath-1':[6,9],'b11-basicmath-6':[8],'b11-basicmath-12':[6,10,17],
 'b11-advmath-4':[4],'b11-advmath-5':[8],'b11-advmath-6':[10],'b11-advmath-21':[4,9],
 'b11-advmath-23':[12],'b11-advmath-26':[14],'b10-math-19':[4],'b9-math-14':[14],
 'b9-math-37':[25],'b7-math-14':[7,11],'b7-math-17':[81],'b7-math-20':[55],'b8-math-30':[30,37]
})) for(const i of indices) uniqueValues(lessons.get(id)[i].o);
for(const [id,start,end] of [['b9-math-13',25,27],['b8-math-12',29,33]]){
 for(let i=start;i<=end;i++)assert.match(lessons.get(id)[i].q,/أبسط صورة/);
}
const scenes=JSON.parse(read('data/studio/8-math.json'));
uniqueValues(scenes['8-math-14'].q[2][1]);
uniqueValues(scenes['8-math-16'].q[3][1]);
