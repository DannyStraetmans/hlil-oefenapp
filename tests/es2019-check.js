// ES2019 syntax check of the app scripts: node tests/es2019-check.js app/index.html app/sw.js (needs acorn)
const acorn = require(process.env.ACORN || 'acorn');
const fs = require('fs');
for (const f of process.argv.slice(2)) {
  let src = fs.readFileSync(f, 'utf8');
  const parts = f.endsWith('.html') ? [...src.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]) : [src];
  for (const p of parts) { acorn.parse(p, {ecmaVersion: 2019, sourceType: 'script'}); }
  // forbidden runtime APIs
  const bad = src.match(/\.at\(|structuredClone|Object\.hasOwn|<dialog|replaceAll\(|\?\.|\?\?/g);
  console.log(f, 'ES2019 OK', bad ? 'SUSPECT: ' + bad.join(',') : '');
}
