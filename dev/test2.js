const E=require('./engine.js'); const ch=E.prepare(require('../food_data.json'));
for (const goal of ['lose','gain']) {
 const prof={sex:'male',age:21,height:172,weight:65,activity:'mid',goal};
 for (const [m,b,flex] of [['breakfast',600,false],['lunch',800,false],['dinner',1000,false],['lunch',800,true]]) {
  const r=E.suggest(ch.mcd,{meal:m,budget:b,profile:prof,flexible:flex});
  console.log(`\n### ${goal} ${m} ${b} flex=${flex} target ${r.target.kcal|0}`); for(const x of r.results) console.log(` ${x.price}円 ${x.kcal|0}kcal P${x.p|0} F${x.f|0} | `+x.items.map(i=>(i.name)+(i.parts?'['+i.parts.join('+')+']':'')+':'+i.price).join(' / '));
 }}
