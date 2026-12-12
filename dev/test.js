const E=require('./engine.js'); const data=require('../food_data.json');
const ch=E.prepare(data);
const prof={sex:'male',age:21,height:172,weight:65,activity:'mid',goal:'lose'};
console.log('daily',E.dailyTarget(prof));
function show(key,meal,budget,pinned=[]){
  const t0=Date.now(); const r=E.suggest(ch[key],{meal,budget,profile:prof,pinned});
  const tg=r.target; console.log(`\n### ${key} ${meal} ${budget}円 target ${tg.kcal|0}kcal P${tg.P|0} F${tg.F|0} C${tg.C|0} (${Date.now()-t0}ms)`);
  for(const x of r.results) console.log(` ${x.price}円 ${x.kcal|0}kcal P${x.p.toFixed(0)} F${x.f.toFixed(0)} C${x.c.toFixed(0)} s=${x.score.toFixed(2)} | `+x.items.map(i=>(i.displayName||i.name)+(i.parts?'['+i.parts.join('+')+']':'')+':'+i.price).join(' / '));
}
show('seven','lunch',800); show('seven','breakfast',500); show('seven','dinner',1000);
show('mcd','lunch',800); show('mcd','breakfast',600); show('mcd','dinner',1000);
show('sukiya','lunch',800); show('sukiya','breakfast',500); show('sukiya','dinner',1200);
show('seven','snack',300);
const oj=ch.mcd.items.find(i=>/オレンジ/.test(i.name)&&/\(M\)/.test(i.name)); show('mcd','lunch',900,[oj.id]);
const prof2={sex:'male',age:21,height:172,weight:65,activity:'mid',goal:'gain'};
for (const [m,b] of [['lunch',1000],['dinner',1200],['lunch',700]]) {
 const r=E.suggest(ch.mcd,{meal:m,budget:b,profile:prof2});
 console.log(`\n### mcd gain ${m} ${b}`); for(const x of r.results) console.log(` ${x.price}円 ${x.kcal|0}kcal P${x.p|0} | `+x.items.map(i=>(i.name)+(i.parts?'['+i.parts.join('+')+']':'')).join(' / '));
}
