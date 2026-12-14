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
