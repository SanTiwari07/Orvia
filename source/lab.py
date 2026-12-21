"""Editable analyst model and supporting evidence pages, all offline."""
import json
from companion import *
def lab():
    data=dict(names=P.names,letters=list(P.letters),weight=list(P.weights),criteria=P.criteria,
              rates=P.rates,official=P.official,shadow=P.shadow,tracks=P.tracks,hours=P.hours)
    body='''<div class="cluster" role="group" aria-label="Scenarios"><button id="base">Reset team case</button><button id="weak">No verified split workflow</button><button id="rubric">Official criteria scenario</button><button id="short">Prioritize a short build</button></div>
    <div class="advice" id="explain"></div>
    <div class="columns">
      <div class="paper"><div class="panelcap"><b id="wtitle">Relative weights</b><span id="wtotal" class="tag"></span></div><div id="weights"></div><small id="hint"></small></div>
      <div class="paper"><div class="panelcap"><b>Ranked concepts</b><span class="tag">Points / 100</span></div><div id="ranking" aria-live="polite"></div></div>
    </div><noscript>Enable JavaScript for the adjustable model. The CSV scores and PDF include the fixed results.</noscript>
    <h2>Change the evidence</h2><p>Edit a mark from 1 to 10. Selecting a scenario replaces those edits. This page stores nothing and sends nothing. The baseline reasoning stays available in the full concept reviews.</p>
    <div class="wrap"><table id="matrix"></table></div><br>
    <div class="cluster"><a class="button" href="Field_Guide.html">Read the reasons</a><a href="../evidence/scores.csv">Scores</a><a href="../evidence/weight_shifts.csv">56 weight changes</a><a href="../evidence/score_reasons.csv">Individual reasons</a></div>
    <section><div class="tag">Planning example &nbsp; / &nbsp; US dollars</div><h2>What the phone line could cost</h2><p>One US local number, inbound voice and Conversation Relay. The defaults allow 150 development minutes and a separate 90-minute judging reserve. They also include paid web hosting and a 1 GB persistent disk. Costs below are planning estimates.</p>
    <div class="columns"><div class="paper" id="binputs"></div><div class="paper" id="costs" aria-live="polite"></div></div>
    <p>'''+cite('Voice $0.0085 plus Relay $0.07 per minute. Rent $1.15 per month. Hosting $7 plus disk $0.25 per month. Per two-minute call assume 8,000 total input and 1,000 output tokens, including repeated context, at $0.25 and $1.50 per million. T07 T08 T12 T17 T20')+'''</p><p class="mute">Includes full rental periods as entered, with no assumed free units. Rates may change. The credit box assumes a usable balance and applies to eligible Twilio minutes only as a conservative case. Verify charge eligibility, currency, tax, carrier charges, caller costs, usage rounding, number availability, model availability and hosting requirements. A credit request is not a credit award.</p></section>
    <section><h2>Read a close result honestly</h2><p>One mark on a 20% criterion changes the total by two points. The 1-point gap between the second and third options is smaller than one such judgment. The software ranks the displayed inputs and does not predict the panel. The first gate is still a working, eligible voice project.</p><p>'''+cite('The five named criteria are equally weighted by the competition. The second model uses independent hypothetical marks, with the official criterion order as a tie-breaker. H02')+'</p></section>'
    script='const d='+json.dumps(data,ensure_ascii=False)+';'+r'''
const $=id=>document.getElementById(id), list=(a,f)=>a.map(f).join("");
let mode='base',marks=[],weights=[],labels=[];
const notes={
 base:'Team case. The score weights in the research brief favor a strong demonstration and a build that fits 64 person-hours. All marks are analyst judgments.',
 weak:'If an operator cannot identify the split or gain time, reduce A’s fit, evidence, novelty, demo and adoption scores. This is a hypothetical stress case. It is enough to change the recommended project.',
 rubric:'Five equally weighted official criteria. Our illustrative marks are independent of the team model. No score comes from a judge. The viability gate still applies.',
 short:'Illustrative delivery pressure. Feasibility rises to 30%. These estimates still assume a dialable account and one approved deployment. An unfunded phone line is a shared blocker.'};
function choose(m){
 mode=m;const off=m==='rubric';marks=(off?d.shadow:d.rates).map(r=>r.slice());weights=off?Array(5).fill(20):m==='short'?[15,10,10,15,30,10,5,5]:d.weight.slice();
 if(m==='weak')marks[0]=[8,6,7,9,8,9,5,8];
 labels=off?d.official:d.criteria;
 $('explain').textContent=notes[m];
 for(const id of Object.keys(notes)) $(id).setAttribute("aria-pressed",String(m===id));
 $('weights').innerHTML=list(labels,(label,i)=>'<label class="weightrow"><span>'+label+'</span><input id="w'+i+'" aria-label="'+label+' weight" type="range" min="0" max="50" value="'+weights[i]+'" '+(off?'disabled':'')+'><output id="v'+i+'"></output></label>');
 $('hint').textContent=off?'Weights fixed by the event. Only the example marks are editable.':'Weights are normalized to 100%. To reproduce the study move five units from one slider to another.';
 $('matrix').innerHTML='<thead><tr><th>Concept</th>'+list(labels,l=>'<th>'+l+'</th>')+'<th>Total</th></tr></thead><tbody>'+list(marks,(row,i)=>'<tr><td><a href="Field_Guide.html#'+d.letters[i]+'">'+d.names[i]+'</a></td>'+list(row,(r,j)=>'<td><input type="number" step="1" min="1" max="10" aria-label="'+d.names[i]+' '+labels[j]+'" value="'+r+'" id="m'+i+'_'+j+'"></td>')+'<td id="total'+i+'"></td></tr>')+'</tbody>';
 labels.forEach((l,i)=>$('w'+i).oninput=e=>{weights[i]=+e.target.value;compute()});
 marks.forEach((r,i)=>r.forEach((v,j)=>$('m'+i+'_'+j).onchange=e=>{let n=+e.target.value;n=Number.isFinite(n)?Math.min(10,Math.max(1,Math.round(n))):v;e.target.value=n;marks[i][j]=n;compute()}));compute();
}
function compare(a,b){
 let diff=b.val-a.val;
 if(diff||mode!=='rubric')return diff;
 for(let i=0;i<labels.length;i++){diff=marks[b.i][i]-marks[a.i][i];if(diff)return diff}
 return 0;
}
function compute(){
 const sum=weights.reduce((a,b)=>a+b,0);
 $('wtotal').textContent=sum+' units';
 weights.forEach((w,i)=>$('v'+i).textContent=sum?(w*100/sum).toFixed(1)+'%':'–');
 const rr=marks.map((r,i)=>({i,val:sum?10*r.reduce((a,n,j)=>a+n*weights[j],0)/sum:0})).sort(compare);
 rr.forEach(t=>$('total'+t.i).textContent=sum?t.val.toFixed(1):'–');
 if(!sum){$('ranking').textContent='Add weight to at least one criterion.';return}
 $('ranking').innerHTML=list(rr,({i,val},ix)=>'<div class="rankrow '+(val===rr[0].val?'leader':'')+'"><span><b>'+d.letters[i]+' &nbsp;'+d.names[i]+'</b> &nbsp; <small>T'+d.tracks[i]+' · '+d.hours[i]+' h</small></span><output>'+val.toFixed(1)+'</output><div class="bar"><b style="width:'+val+'%"></b></div></div>');
}
for(const k of Object.keys(notes))$(k).onclick=()=>choose(k);choose('base');
const params=[['Build minutes',150,1000],['Judging minutes',90,600],['Billing months',2,6],['Usable Twilio promo, USD',0,25]];
$('binputs').innerHTML=list(params,([l,v,m],i)=>'<label class="weightrow"><span>'+l+'</span><input type="range" min="'+(i===2?1:0)+'" max="'+m+'" value="'+v+'" id="p'+i+'"><output id="pv'+i+'"></output></label>');
function budget(){
 const [dev,jud,months,credit]=params.map((p,i)=>{const v=+$('p'+i).value;$('pv'+i).textContent=v;return v});
 const mins=dev+jud,rent=1.15*months,voice=mins*.0785,host=7.25*months,model=Math.ceil(mins/2)*.0035,gross=rent+voice+host+model;
 const lines=[['Metered Twilio minutes',voice],['Number rental',rent],['Compute and disk',host],['Illustrative text model',model],['Gross estimate',gross],['After eligible minutes credit',gross-Math.min(credit,voice)]];
 $('costs').innerHTML=list(lines,([l,v])=>'<div class="rankrow"><b>'+l+'</b><output>$'+(Math.round((v+1e-9)*100)/100).toFixed(2)+'</output></div>')+'<p class="mute">Keep $'+(Math.round((jud*.0785+1e-9)*100)/100).toFixed(2)+' for judging minutes, plus remaining rental and a contingency. No spending cap is implied.</p>';
}
params.forEach((p,i)=>$('p'+i).oninput=budget);budget();
'''
    write(S/'Decision_Lab.html',page('Decision lab','01','Reweight the eight ideas, challenge individual scores and budget the live line. Start with the base case or test a failure of the main assumption.',body,script))
if __name__=='__main__':
    P.exports()
    register()
    judges()
    guide()
    lab()

