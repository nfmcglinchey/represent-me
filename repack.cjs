// Run with Node.js after changing public app files. Only the public web bundle is included.
const fs=require('node:fs'),crypto=require('node:crypto'),path=require('node:path');
const out=path.join(__dirname,'docs');
const assets=fs.readdirSync(out).filter(f=>!f.startsWith('.')&&f!=='sw.js'&&fs.statSync(path.join(out,f)).isFile()).sort();
const file=f=>path.join(out,f);
if(!assets.every(f=>/^[a-z0-9.-]+\.(js|json|webmanifest|html|css|svg|png)$/.test(f)))throw Error('Unexpected file in the public directory');
const template=fs.readFileSync(file('sw.js'),'utf8').replace(/^const files=.*;$/m,'const files='+JSON.stringify(assets)+';').replace(/^const current=.*;$/m,"const current=prefix+'BUILD_ID';");
const hash=crypto.createHash('sha256');
for(const name of assets)hash.update(name).update(fs.readFileSync(file(name)));
hash.update(template);
fs.writeFileSync(file('sw.js'),template.replace('BUILD_ID',hash.digest('hex').slice(0,16)));
