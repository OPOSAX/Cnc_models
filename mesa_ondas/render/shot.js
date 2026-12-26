const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const root = __dirname;
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); 
  if (!fs.existsSync(f)) { s.statusCode = 404; return s.end(); }
  const ext = path.extname(f); s.setHeader('Content-Type', ext === '.js' ? 'text/javascript' : ext === '.json' ? 'application/json' : 'text/html'); s.end(fs.readFileSync(f)); }).listen(8765);
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  p.on('console', m => console.log('console:', m.text())); p.on('pageerror', e => console.log('err:', e.message));
  for (const [mode, view] of process.argv.slice(2).map(a => a.split(':'))) {
    await p.goto(`http://localhost:8765/index.html?mode=${mode}&view=${view}`);
    await p.waitForFunction(() => window.__done === true, null, { timeout: 300000 });
    await p.screenshot({ path: `mesa_${mode}_${view}.png` });
    console.log('ok', mode, view);
  }
  await b.close(); srv.close();
})();
