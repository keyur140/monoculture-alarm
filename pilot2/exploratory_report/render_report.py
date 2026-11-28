import markdown, base64, re, sys, os
os.chdir(sys.argv[1])
s=open('EXPLORATORY_PILOT_REPORT.md').read()
body=markdown.markdown(s, extensions=['tables'])
body=re.sub(r'src="([^"]+\.png)"',lambda m:'src="data:image/png;base64,'+base64.b64encode(open(m.group(1),'rb').read()).decode()+'"',body)
css=""":root{--bg:#fcfcfb;--fg:#0b0b0b;--muted:#52514e;--line:#e6e5e0;--accent:#2a78d6;--warnbg:#fff4e0;--warnfg:#7a4a00;--code:#f1f0ec}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--line:#3a3a37;--accent:#3987e5;--warnbg:#3a2c10;--warnfg:#f3d08a;--code:#2a2a28}}
:root[data-theme="dark"]{--bg:#1a1a19;--fg:#f0efec;--muted:#c3c2b7;--line:#3a3a37;--accent:#3987e5;--warnbg:#3a2c10;--warnfg:#f3d08a;--code:#2a2a28}
body{background:var(--bg);color:var(--fg);font:16px/1.6 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;margin:0}
main{max-width:920px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:1.9em;line-height:1.2;margin:.2em 0}h2{margin-top:2em;border-bottom:1px solid var(--line);padding-bottom:.2em}h3{margin-top:1.5em}
a{color:var(--accent)}code{background:var(--code);padding:1px 4px;border-radius:4px;font-size:.88em;word-break:break-all}
table{border-collapse:collapse;display:block;overflow-x:auto;margin:1em 0;font-size:.9em}th,td{border-bottom:1px solid var(--line);padding:6px 10px;text-align:left;vertical-align:top}th{color:var(--muted);font-weight:600}
img{max-width:100%;height:auto;border-radius:6px;border:1px solid var(--line);background:#fcfcfb}
hr{border:0;border-top:1px solid var(--line);margin:2em 0}
.banner{background:var(--warnbg);color:var(--warnfg);padding:10px 14px;border-radius:8px;font-weight:600;margin-bottom:1em}
em{color:var(--muted)}"""
open('EXPLORATORY_PILOT_REPORT.html','w').write(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Monoculture Alarm Pilot Run 2</title><meta name="author" content="KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)"><style>{css}</style></head>
<body><main><div class="banner">EXPLORATORY PILOT, run 2 of 2 (the only reported run), before preregistration. Pilot fields are excluded from the confirmatory study.</div>{body}</main></body></html>""")
