import html
import json
import os
from urllib.parse import quote

from app import config  # .env load
from app.config import DATA_DIR

token = os.getenv("CLIP_TOKEN")
port = os.getenv("CLIP_PORT", "8765")
if not token:
    raise SystemExit(".env mein CLIP_TOKEN set karo")

js = """(function(){
var s=String(window.getSelection?window.getSelection():'').trim();
var d=s.length>200?s:(document.body?document.body.innerText:'');
var m=document.querySelector('meta[property="og:site_name"]');
var f=document.createElement('form');
f.method='POST';f.action='http://127.0.0.1:__PORT__/add';f.target='_blank';
var data={token:__TOKEN__,title:document.title,company:(m&&m.content)||location.hostname,url:location.href.split('#')[0],description:d.slice(0,8000)};
for(var k in data){var i=document.createElement('input');i.type='hidden';i.name=k;i.value=data[k];f.appendChild(i);}
document.body.appendChild(f);f.submit();f.remove();
})();"""
js = js.replace("__PORT__", port).replace("__TOKEN__", json.dumps(token))

link = html.escape("javascript:" + quote(js, safe=""))
page = f"""<meta charset="utf-8">
<body style="font-family:sans-serif;max-width:640px;margin:40px auto">
<h2>JobPilot button</h2>
<p>Is button ko <b>drag karke</b> Chrome ki bookmarks bar par chhod do:</p>
<p><a href="{link}" style="padding:10px 18px;background:#1a73e8;color:#fff;
border-radius:6px;text-decoration:none">JobPilot ko bhejo</a></p>
<p>Drag na ho to naya bookmark banao, aur URL mein ye poora code paste karo:</p>
<textarea rows="8" style="width:100%">{html.escape("javascript:" + js)}</textarea>
<p style="color:#b00">Is file mein aap ka secret token hai. Kisi ko mat bhejna.</p>
</body>"""

out = DATA_DIR / "jobpilot_button.html"
out.write_text(page, encoding="utf-8")
print("Ban gaya:", out)
