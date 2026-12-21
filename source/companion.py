"""Generate self-contained reference pages, accessible without any external runtime."""
from pathlib import Path
import html,json,re,csv,collections,itertools
import portfolio as P
import panel,ideas,lenses,competitors
from portfolio import ROOT,E
S=ROOT/'strategy'
rows=json.loads((E/'public_sources.json').read_text(encoding='utf8'))
src={r['id']:r for r in rows}
by=lambda s:html.escape(str(s),quote=True)
def anchor(uri,title):
    assert uri.startswith('https://')
    return '<a href="'+by(uri)+'" target="_blank" rel="noreferrer">'+by(title)+'</a>'
def cite(t):
    def sub(m):
        key=m[0]
        if key not in src: return key
        return '<a class="ref" title="'+by(src[key]['title'])+'" target="_blank" rel="noreferrer" href="'+by(src[key]['url'])+'">'+key+'</a>'
    return re.sub(r'\b[HOJWCUTL]\d\d\b',sub,by(t))
def outcsv(path,head,body):
    with path.open('w',encoding='utf-8-sig',newline='') as fd:
        writer=csv.writer(fd)
        writer.writerow(head)
        writer.writerows(body)
def table(columns,rows,widths=None):
    def tr(cells,tag):
        return '<tr>'+''.join('<'+tag+'>'+str(c)+'</'+tag+'>' for c in cells)+'</tr>'
    group=('<colgroup>'+''.join('<col style="width:'+str(t)+'%">' for t in widths)+'</colgroup>') if widths else ''
    return '<div class="wrap"><table>'+group+'<thead>'+tr(columns,'th')+'</thead><tbody>'+''.join(tr(r,'td') for r in rows)+'</tbody></table></div>'
def description(rows):
    return '<dl>'+''.join('<dt>'+by(k)+'</dt><dd>'+cite(v)+'</dd>' for k,v in rows)+'</dl>'
css=r'''
:root{--paper:#f8f7f2;--white:#fff;--ink:#132f3a;--teal:#006957;--muted:#50636a;--rust:#9f3e28;--line:#ccd7d4;--soft:#e3eee8;--pale:#f8e9dc}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:6rem}
body{background:var(--paper);margin:0;font:16px/1.55 "Segoe UI",Arial,sans-serif;color:var(--ink)}
main,header,footer,.nav{width:min(1180px,92%);margin:auto}
header{padding:48px 0 30px}
.eyebrow,.tag,.ref,small,.index,output,.meta{font:600 .8rem/1.4 Consolas,monospace;letter-spacing:.025em}
.eyebrow,.tag,.meta{color:var(--teal);text-transform:uppercase}
.ln{height:6px;background:linear-gradient(90deg,var(--teal) 0 76%,#c45335 76% 86%,var(--ink) 86%)}
h1,h2,h3,p{margin:0 0 .7em}h1,h2{font:normal clamp(2.6rem,5vw,4rem)/1.1 Georgia,serif;letter-spacing:-.03em;margin:.34em 0}h2{font-size:clamp(2rem,4vw,2.7rem);margin-top:.8em}h3{font-size:1.2rem;margin:1.25em 0 .6em}p{max-width:83ch}header p{font-size:1.15rem;color:var(--muted)}
a{color:var(--teal);text-decoration-thickness:1px;text-underline-offset:3px;overflow-wrap:anywhere}
a:hover{color:var(--rust)}a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible,select:focus-visible{outline:3px solid #ac461f;outline-offset:3px}
nav{background:var(--ink);color:white}nav a{color:#f2f7f5;text-decoration:none;font-weight:600;font-size:.92rem;padding:15px 4px}
nav a:hover{color:#9ce7d3}.nav,.cluster{display:flex;gap:.5rem 1.3rem;flex-wrap:wrap;align-items:center}
button[aria-pressed="true"]{color:white;background:var(--teal);border-color:var(--teal)}select{max-width:100%} .controls{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:15px 0;background:var(--paper);border-bottom:2px solid var(--ink);position:sticky;top:0;z-index:2}
input,select,button,.button{background:var(--white);color:var(--ink);padding:10px 13px;font:inherit;border:1px solid #9aadac;border-radius:5px}
button,.button{cursor:pointer;display:inline-block;font-weight:600;text-decoration:none;font-size:.95rem}button:hover,.button:hover{background:var(--soft);border-color:var(--teal)}
input[type=search]{flex:1;min-width:190px}input[type=range]{padding:0;accent-color:var(--teal);min-width:80px;width:100%}input[type=number]{width:64px;font-weight:600;text-align:center;padding:5px}
.paper,article,details{background:white;border:1px solid var(--line);border-radius:6px;margin:14px 0;padding:clamp(16px,2.4vw,28px)}
article{display:grid;grid-template-columns:60px 1fr;gap:10px;padding:23px}article h3{margin:0 0 6px;line-height:1.3}article .meta{margin:5px 0 12px;line-height:1.6}article p{max-width:100ch}
article .index{font-size:1.05rem;color:var(--rust)}article .detail{min-width:0}article .detail p:last-child{margin-bottom:0}
.mute,small{color:var(--muted)}.advice{border-left:5px solid var(--teal);background:var(--soft);padding:18px 22px;margin:20px 0;line-height:1.5}
.caveat{border-left-color:var(--rust);background:var(--pale)}.ref{display:inline-block;padding:2px 5px;margin:0 1px;border-radius:4px;background:var(--soft);font-weight:700;text-decoration:none}
.wrap{overflow:auto}table{width:100%;border-spacing:0;font-size:.93rem;background:var(--white);min-width:570px;line-height:1.44}
th,td{padding:12px;vertical-align:top;text-align:left;border-bottom:1px solid var(--line)}
th{font-size:.86rem;background:var(--ink);color:white}tr:nth-child(even){background:#f1f6f3}tbody td:first-child{font-weight:600}
details{padding:0}summary{cursor:pointer;font-weight:600;list-style-position:inside;padding:17px 22px}
details > div{padding:7px 20px 22px}dl{display:grid;grid-template-columns:minmax(130px,22%) auto;gap:0 20px;margin:0}dt,dd{margin:0;border-bottom:1px solid var(--line);padding:.65em .2em}dt{font-weight:600}
section{padding:16px 0;border-top:2px solid var(--ink);margin-top:32px}.columns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}
.bar{grid-column:1/-1;background:#e8eeec;border-radius:2px;height:9px;overflow:hidden}.bar b{display:block;height:100%;background:#588484}.leader .bar b{background:var(--teal)}
.rankrow,.weightrow{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 12px;margin:8px 0 16px;align-items:center}
.weightrow {grid-template-columns:minmax(115px,1fr) minmax(80px,1fr) 55px}output{font-size:1rem;text-align:right}
.panelcap{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:15px}.chip{border-radius:4px;text-decoration:none;background:var(--soft);padding:6px 10px}
footer{padding:30px 0 55px;font-size:.92rem;color:var(--muted);margin-top:20px;border-top:1px solid #bec9c9}
[hidden]{display:none!important}
@media(max-width:760px){.columns{grid-template-columns:1fr;gap:3px}article{grid-template-columns:1fr;padding:16px}dl{display:block}dt{border:0;padding-bottom:.1em}.controls{position:static}nav a{padding:8px 3px}.nav{gap:.1em .8em;padding:.5em 0}body{font-size:15px}header{padding:28px 0 20px}}
@media(max-width:450px){.weightrow{grid-template-columns:minmax(0,1fr) 54px;gap:5px 10px}.weightrow input{grid-row:2;grid-column:1/-1}.weightrow output{grid-column:2;grid-row:1}.panelcap{flex-wrap:wrap}.tag, .meta{overflow-wrap:anywhere}input[type=search]{width:100%}.rankrow{gap:6px}th,td{padding:9px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{.ln,nav,.controls,button,.cluster,.button{display:none}body,article{background:white;font-size:9pt}header{padding-top:0}header,footer,main{width:100%}.wrap{overflow:visible}table{min-width:0;font-size:8pt}tr,article{break-inside:avoid}section{break-before:page}summary{font-weight:bold}}
'''
def page(title,num,deck,body,script=''):
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+by(title)+' | Twilio Voice AI research</title><style>'+css+'''</style></head><body id="top"><div class="ln"></div>
    <nav aria-label="Research files"><div class="nav"><a href="../START_HERE.html">Home</a><a href="../output/pdf/Twilio_Voice_AI_Research.pdf">Research PDF</a><a href="../strategy/Decision_Lab.html">Decision lab</a><a href="../strategy/Field_Guide.html">Full concept reviews</a><a href="../strategy/Judge_Brief.html">Public judge record</a><a href="../evidence/Source_Register.html">Source register</a><a href="../team/Call_Rehearsal.html">Call rehearsal</a><a href="../team/Build_Playbook.md">Build playbook</a></div></nav>
    <header><div class="eyebrow">Twilio Voice AI Hackathon &nbsp; / &nbsp; Research file '''+num+''' &nbsp; / &nbsp; 21 Dec 2026</div><h1>'''+by(title)+'</h1><p>'+deck+'</p></header><main>'+body+'</main><footer><a href="#top">Back to top</a> &nbsp; / &nbsp; Independent team research. Source links open externally. No tracker or remote script is loaded.</footer><script>'+script+'</script></body></html>'
def write(path,value):path.write_text(value,encoding='utf8')
def register():
    keys=['id','category','title','publisher','url','published','accessed','claim','limitations','method','original','access_note','short']
    outcsv(E/'Source_Register.csv',keys,[[s.get(k,'') for k in keys] for s in rows])
    opts=collections.Counter(x['category'] for x in rows)
    body='<div class="controls"><input type="search" id="term" aria-label="Search the source register" placeholder="Search IDs, titles, people, findings or caveats"><select id="cat" aria-label="Filter by category"><option value="">All categories</option>'+''.join(f'<option value="{by(q)}">{by(q)} ({n})</option>' for q,n in opts.items())+'</select><button id="reset">Reset</button><output aria-live="polite" id="count">'+str(len(rows))+' results</output></div>'
    body+='''<div class="advice">Click a title to open the evidence used. The date is the publication, event, update or snapshot date shown. An undated source has no precise date assigned here. The access date for every entry is <strong>21 December 2026</strong>. Source IDs are stable across the report and companions.</div>
    <p class="mute">A social post without a formal title uses a bracketed description. X evidence comes from public copies or an article embedding the post. Original links are provided for cross-checking and may require sign-in. Product claims remain the publisher’s claims. A marketing page cannot establish missing features or impact. The CSV includes retrieval notes.</p>
    <div class="cluster"><a class="chip" href="Source_Register.csv">Complete CSV register</a><a class="chip" href="search_topics.json">Search topics</a><a class="chip" href="Methods.md">Local analyses A01 to A08</a></div>
    <div id="results">'''
    for v in rows:
        id=v['id']
        extra=' &nbsp; '+anchor(v['original'],'Original post link') if v.get('original') else ''
        body+=f'<article id="{id}" data-cat="{by(v["category"])}"><span class="index">{id}</span><div class="detail"><h3>'+anchor(v['url'],v['title'])+'</h3><div class="meta">'+by(v['publisher'])+' &nbsp; / &nbsp; '+by(v['published'])+'</div><p>'+by(v['claim'])+'</p><p class="mute"><b>Limit.</b> '+by(v['limitations'])+'</p><small>'+by(v['method'])+extra+'</small></div></article>'
    script=r'''const all=Array.from(document.querySelectorAll("article")),term=document.querySelector("#term"),cat=document.querySelector("#cat");
    function filter(){let n=0, words=term.value.trim().toLowerCase().split(/\s+/); for(const item of all){const str=item.textContent.toLowerCase(); const keep=(!cat.value||cat.value===item.dataset.cat)&&words.every(w=>str.includes(w));item.hidden=!keep;n+=+keep;}document.querySelector("#count").textContent=n+" of "+all.length;}
    term.addEventListener("input",filter);cat.addEventListener("change",filter);document.querySelector("#reset").onclick=()=>{term.value=cat.value="";filter();term.focus()};'''
    write(E/'Source_Register.html',page('Source register','04',str(len(rows))+' public sources. Filter for a judge, competing product, exact rule or technical dependency. Each entry explains what the source establishes and where the evidence stops.',body+'</div>',script))
def judges():
    outcsv(E/'judge_alignment.csv',panel.fields,panel.judges)
    conv=panel.conversations(src)
    outcsv(E/'public_conversations.csv',['ID','Venue','Date','Name','Event role','Public topic or reply','Team inference','Cross-check IDs','Reviewed URL','Original URL','Limits'],conv)
    body='<div class="advice">'+cite('All twelve are listed on the competition page H01 at the research cutoff. Rules H02 allow panel changes and multiple methods of review. The questions and proposed demonstrations below are team preparation, never statements by a judge.')+'</div>'
    body+='<div class="cluster"><a class="button" href="../evidence/public_conversations.csv">22 public posts and replies</a><a class="button" href="../evidence/judge_alignment.csv">12-person alignment matrix</a><a href="#practice">Skip to practice questions</a></div>'
    body+='<h2>What surfaced in older posts</h2><p>'+cite('Nine dated Twitter or X items were traceable to four public professional accounts. Eight came from public third-party copies and one from a contemporaneous embedded tweet. X itself could not be read directly in the search environment. Use the linked work to corroborate the topic. A post about the launch does not indicate a preference.')+'</p>'
    body+=table(['Date and speaker','Public evidence','Practical interpretation'],[[by(dt)+'<br>'+by(person),cite(desc)+'<br>'+cite(id)+' &nbsp; '+anchor(src[id]['original'],'X link'),cite(action)+' '+cite(refs)] for id,dt,person,desc,action,refs in panel.social],[20,38,42])
    body+='<h3>Six professional posts on LinkedIn</h3>'+table(['Date and speaker','Public evidence','Practical interpretation'],[[by(r[2])+'<br>'+by(r[3]),cite(r[5])+'<br>'+cite(r[0]),cite(r[6])+' '+cite(r[7])] for r in conv if r[1]=='LinkedIn'],[20,38,42])
    body+='<h3>Public conversations that change the plan</h3>'+description([('Access','A reply under Rishab Kumar’s name accepts a WebRTC demo if it demonstrates Twilio. The manager also asks for a dialable number. Provide the number and treat browser access as a convenience. H10 H09 H12 H02'),('Contact','Nathaniel Okenwa’s public reply rules out sharing judges’ phone numbers. Avoid advance SMS verification. H11'),('Credits','Okenwa explains promotion-based upgrade and the failure at zero funds. The manager distinguishes the redemption deadline from already-redeemed balance. H08 H07'),('Longer interviews','Read Rikki Singh on quality measures, Vanessa Thompson on customer outcomes, and Andy O’Dower on context. These are fuller discussions than a social headline. J20 J21 J17'),('Scope','No private messages or private community histories were accessed. The official update places December 8 material in Discord. No claim here relies on the recording. H04')])
    body+='<details><summary>See the seven event forum replies and their limits</summary><p>Forum dates are shown to the month. Dani Ratner is identified as the event manager. The named judge list is separate. Follow the latest written rules if a reply is unclear.</p>'+table(['Event role and name','Reply summary','Practical interpretation'],[[by(r[4])+'<br>'+by(r[3]),cite(r[5])+'<br>'+cite(r[0]),cite(r[6])+' '+cite(r[7])] for r in conv if r[1]=='Devpost forum'],[20,38,42])+'</details><h2 id="practice">Practice for the panel</h2><p>Only Rikki Singh has a separate judging appointment established by this research. For the other eleven, earlier voting roles remain unverified. Teaching, organizing and attending an event do not establish judging experience.</p>'
    for i,(name,role,refs,evidence,question,a,b,c) in enumerate(panel.judges):
        body+='<article><span class="index">%02d</span><div class="detail">'%(i+1)+'<h3>'+by(name)+'</h3><div class="meta">'+by(role)+'</div><p>'+cite(evidence)+' '+cite(refs)+'</p><p><strong>'+by(question)+'</strong></p>'+description(zip(P.names[:3],[a,b,c]))+'</div></article>'
    body+='<div class="advice caveat"><b>Use the record responsibly.</b> Build evidence a reviewer can inspect. Avoid quoting people as if they had endorsed the project. Do not put judges’ names in the pitch, contact them privately or design around supposed personal biases.</div>'
    write(S/'Judge_Brief.html',page('What the panel has built and said','03','A source-backed briefing for practice. It separates the named roster, older professional posts, event replies and our own questions.',body))
def guide():
    outcsv(E/'competitor_matrix.csv',competitors.fields,competitors.rows)
    outcsv(E/'perspectives.csv',['Concept','Perspective','Focus','Question','Assessment'],[[n,*q,a] for i,n in enumerate(P.names) for q,a in zip(lenses.labels,lenses.assess[i])])
    outcsv(E/'stress_tests.csv',['Concept','Question','Assessment'],[[n,q,a] for i,n in enumerate(P.names) for q,a in zip(lenses.questions,lenses.answers[i])])
    body='<div class="cluster">'+''.join(f'<a class="chip" href="#{k}">{k} &nbsp;{by(n)}</a>' for k,n in zip(P.letters,P.names))+'</div><div class="advice">'+cite('The 12 named perspectives are prompts supplied by the research brief. They do not represent those people’s opinions. Every example is proposed. Only the documented offline checks have been executed. Features described by products or entrants have not been independently tested.')+'</div>'
    body+='<h2>What each prototype would share</h2><p>'+cite('An inbound Twilio call reaches a signed HTTPS handler. Disclose AI and obtain required consent before connecting to Conversation Relay. A FastAPI service receives events over secure WebSockets and asks a text model for structured proposals. Python checks a small SQLite store on one persistent paid instance. A browser reads only the current synthetic case. A laptop, ordinary phone and internet connection suffice. T01 T02 T03 T06 T11 T13 T16 T19 T20 T21 L01')+'</p>'
    body+='<p>'+cite('Use Gemini 3.1 Flash-Lite only if available and permitted. Trust deterministic checks for quantities, timing, membership and holds. No training dataset, sensors, GPS, vision system, ledger, custom device or forecasting stack is needed for these demos. Defer distributed deployment and all external writes. If speech or a model fails, move to an explicit retry or review state and prevent a write. T11 T12 T13')+'</p><p>Effort estimates are planning assumptions. Each is for one concept built on the common design, including core tests and packaging, before reserve. A two-person student team has 64 hours available in this scenario. Only one project will be built.</p>'
    body+='<div class="cluster"><button id="more">Open all comparisons</button><button id="less">Collapse comparisons</button><a href="../evidence/competitor_matrix.csv">Export all alternatives</a></div>'
    for i,n in enumerate(P.names):
        letter=P.letters[i]
        body+='<section id="'+letter+'"><div class="tag">'+letter+' &nbsp; / &nbsp; Track '+str(P.tracks[i])+' &nbsp; / &nbsp; '+str(P.hours[i])+' h &nbsp; / &nbsp; '+str(P.score(P.rates[i]))+' points</div><h2>'+by(n)+'</h2><p><b>'+by(P.traits[i][4])+'</b></p>'+description(zip(ideas.labels,ideas.data[i]))
        subset=[r for r in competitors.rows if r[0]==letter]
        body+='<details><summary>'+str(len(subset))+' existing alternatives and the proposed difference</summary><div>'+table(['Alternative and user','Documented capability and strength','What the evidence covers','Proposed change and value'],[[cite(r[2])+'<br><small>'+by(r[3])+'</small><br>'+cite(r[1]),cite(r[4])+'. '+cite(r[5])+'.',cite(r[6])+'.',cite(r[7])+'. '+cite(r[8])+'.'] for r in subset],[19,29,24,28])+'</div></details>'
        body+='<details><summary>12 perspectives</summary><div>'+table(['Prompt','Question','Assessment'],[[by(person)+'<br><small>'+focus+'</small>',q,a] for (person,focus,q),a in zip(lenses.labels,lenses.assess[i])],[24,30,46])+'</div></details>'
        body+='<details><summary>14 skeptical questions</summary><div>'+table(['Challenge','Practical answer'],[[by(q),cite(a)] for q,a in zip(lenses.questions,lenses.answers[i])],[32,68])+'</div></details>'
        body+='<details><summary>All eight scores with reasons</summary><div>'+table(['Criterion','Mark','Points','Reason'],[[by(c),str(P.rates[i][j])+'/10',f'{P.rates[i][j]*P.weights[j]/10:g} / {P.weights[j]}',cite(P.why[i][j])] for j,c in enumerate(P.criteria)],[19,10,12,59])+'</div></details>'
        body+='<div class="advice"><b>Verdict.</b> '+cite(P.verdict[i])+'</div><a href="#top">Back to concepts</a></section>'
    script='''const list=Array.from(document.querySelectorAll("details"));document.querySelector("#more").onclick=()=>list.forEach(d=>d.open=true);document.querySelector("#less").onclick=()=>list.forEach(d=>d.open=false);
    let state=[];window.addEventListener("beforeprint",()=>{state=list.map(d=>d.open);list.forEach(d=>d.open=true)});window.addEventListener("afterprint",()=>list.forEach((d,i)=>d.open=state[i]));'''
    write(S/'Field_Guide.html',page('Eight concepts under review','02','The working notes behind the shortlist. Expand a concept to compare the alternatives, inspect every score or rehearse skeptical questions.',body,script))

