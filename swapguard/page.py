PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Swap Guard: check a Solana swap before an agent signs it</title>
<style>
:root{--bg:#0f1115;--card:#171a20;--line:#272c35;--ink:#e8eaed;--mute:#8d95a1;--ok:#3fb67f;--warn:#e0a63a;--bad:#e5614f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:36px 20px 64px}h1{font-size:28px;margin:0 0 6px}.lede{color:var(--mute);margin:0 0 24px;max-width:66ch}
form{display:grid;grid-template-columns:1fr 1fr 140px auto;gap:10px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
label{font-size:12px;color:var(--mute);display:block;margin-bottom:4px}input,select{width:100%;background:#0f1115;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:9px 10px;font:inherit}
button{align-self:end;background:var(--ink);color:#111;border:0;border-radius:6px;padding:10px 16px;font-weight:600;cursor:pointer}
.presets{margin:10px 0 0;color:var(--mute);font-size:13px}.presets a{margin-right:12px;cursor:pointer}
#out{margin-top:20px}.dec{font-size:30px;font-weight:700;text-transform:uppercase;letter-spacing:.03em}
.allow{color:var(--ok)}.warn{color:var(--warn)}.block{color:var(--bad)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-top:12px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}.k{color:var(--mute);font-size:12px}.v{font-variant-numeric:tabular-nums}
ul{margin:8px 0 0;padding-left:18px}pre{background:#0b0d10;border:1px solid var(--line);border-radius:8px;padding:12px;overflow-x:auto;font-size:12.5px}
a{color:#7fb3ff}h2{font-size:18px;margin:34px 0 6px}.note{color:var(--mute);max-width:70ch}
@media (max-width:700px){form{grid-template-columns:1fr}}
</style></head><body><main>
<h1>Swap Guard</h1>
<p class="lede">An MCP tool and API that an AI agent calls before it signs a Solana swap. It takes the Jupiter quote,
values both sides at CoinGecko onchain market prices, reads the output token's mint on Solana, and answers
<b class="allow">allow</b>, <b class="warn">warn</b> or <b class="block">block</b>, with the number behind every reason.</p>
<form id="f"><div><label>Pay with (mint)</label><input id="in" value="So11111111111111111111111111111111111111112"></div>
<div><label>Receive (mint)</label><input id="out" value="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN"></div>
<div><label>Amount (input tokens)</label><input id="amt" type="number" step="any" min="0" value="1"></div><button>Check swap</button></form>
<div class="presets">Try: <a data-o="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN" data-a="1">1 SOL → JUP</a><a data-o="JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN" data-a="20000">20,000 SOL → JUP</a><a data-o="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v" data-a="2">2 SOL → USDC</a><a data-o="XsoCS1TfEyfFhfvj8EtZ528L3CaKBDBRqRapnBbDF2W" data-a="1">1 SOL → SPYx</a></div>
<div id="result"></div>
<h2>Use it from an agent</h2>
<p class="note">MCP (Claude Desktop, Claude Code, Cursor and others), from a clone of the repository:</p>
<pre>{ "mcpServers": { "swap-guard": { "command": "python", "args": ["-m", "swapguard.mcp_server"],
  "env": { "COINGECKO_PRO_API_KEY": "your key" } } } }</pre>
<p class="note">Or plain HTTP: <a href="/api/check?in=So11111111111111111111111111111111111111112&out=JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN&amount=1">/api/check?in=…&amp;out=…&amp;amount=1</a>.
If the check itself fails, the answer is <b class="block">block</b>: an agent should never sign a swap it could not check.
Source: <a href="https://github.com/nurettebayosa/swap-guard">github.com/nurettebayosa/swap-guard</a>. Not financial advice.</p>
</main><script>
const $=s=>document.querySelector(s);const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const usd=v=>v==null?"–":"$"+Number(v).toLocaleString("en-US",{maximumFractionDigits:2});
async function run(){const q=new URLSearchParams({in:$("#in").value.trim(),out:$("#out").value.trim(),amount:$("#amt").value});
 $("#result").innerHTML='<div class="card">Checking…</div>';
 const r=await fetch("/api/check?"+q);const d=await r.json();
 if(d.error){$("#result").innerHTML=`<div class="card block">${esc(d.error)}</div>`;return}
 const i=d.input||{},o=d.output||{},qq=d.quote||{};
 $("#result").innerHTML=`<div class="card"><div class="dec ${esc(d.decision)}">${esc(d.decision)}</div>
 <ul>${(d.reasons||[]).map(x=>`<li class="${x.level==="info"?"":esc(x.level)}">${esc(x.reason)}</li>`).join("")}</ul></div>
 ${o.mint?`<div class="card grid"><div><div class="k">You pay</div><div class="v">${i.amount} ${esc(i.symbol)} · ${usd(i.value_usd)}</div></div>
 <div><div class="k">Quote gives</div><div class="v">${Number(o.quoted_amount).toLocaleString("en-US",{maximumFractionDigits:6})} ${esc(o.symbol)} · ${usd(o.value_usd)}</div></div>
 <div><div class="k">Gap to market</div><div class="v">${d.gap_pct==null?"–":d.gap_pct.toFixed(2)+"%"}</div></div>
 <div><div class="k">Price impact</div><div class="v">${qq.price_impact_pct==null?"–":qq.price_impact_pct.toFixed(2)+"%"}</div></div>
 <div><div class="k">${esc(o.symbol)} liquidity</div><div class="v">${usd(o.liquidity_usd)}</div></div>
 <div><div class="k">Freeze authority</div><div class="v">${o.freeze_authority?"live":"none"}</div></div>
 <div><div class="k">Permanent delegate</div><div class="v">${o.permanent_delegate?"yes":"no"}</div></div>
 <div><div class="k">Route</div><div class="v">${esc((qq.route||[]).join(" → "))}</div></div></div>`:""}`}
$("#f").onsubmit=e=>{e.preventDefault();run()};
document.querySelectorAll(".presets a").forEach(a=>a.onclick=()=>{$("#in").value="So11111111111111111111111111111111111111112";$("#out").value=a.dataset.o;$("#amt").value=a.dataset.a;run()});
</script></body></html>"""
