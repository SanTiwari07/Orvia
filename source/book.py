"""Editorial PDF layout. Coordinates are in points from top left, on A4."""
from pathlib import Path
import os, csv, json, re, math, textwrap, unicodedata
from functools import lru_cache
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from portfolio import ROOT, E
import portfolio as P, panel, ideas, lenses, competitors
FONT=Path(os.environ.get('HACKATHON_FONTS',r'C:\Windows\Fonts'))
for name,path in [('UI','segoeui'),('Med','seguisb'),('Bold','segoeuib'),('Ser','georgia'),('It','georgiai'),('SerBold','georgiab'),('Mono','consola'),('Code','consolab')]:
    pdfmetrics.registerFont(TTFont(name,str(FONT/(path+'.ttf'))))
OUTPUT=ROOT/'output'/'pdf'/'Twilio_Voice_AI_Research.pdf'
TMP=ROOT/'tmp'/'pdfs'
TMP.mkdir(exist_ok=True,parents=True)
RAW=TMP/'typeset.pdf'
W,H=A4
M=42
WID=W-2*M
R=W-M
G=17
HALF=(WID-G)/2
NAVY='#112E38'; INK='#19323B'; GRAY='#50636B'; PALE='#E3EEE9'; CANVAS='#FBFAF6'; WHITE='#FFFFFF'
TEAL='#006754'; GREEN='#005848'; MINT='#A8E3CD'; RUST='#A23E28'; ROSE='#F6E6DB'; LINE='#C9D5D1'; FAINT='#EEF2EF'; MUTED='#586D70'
GOLD='#F2B35F'; PEACH='#FFAE89'; BLUE='#2A5C7B'; SKY='#DDEBF0'; DIM='#B8CFCC'; SLATE='#244650'
sources={r['id']:r for r in json.loads((E/'public_sources.json').read_text(encoding='utf8'))}
extras={'CREDIT':'https://forms.gle/ovVrkQKSnznaJCSC8','CHAT':'https://discord.com/channels/620675927365517314/1572216817529659513','JAN7':'https://luma.com/0ggin59h','TRIAL':'https://www.twilio.com/try-twilio'}
amap={'A01':15,'A02':24,'A03':25,'A04':39,'A05':37,'A06':38,'A07':14,'A08':39}
refs=re.compile(r'^([HOJWCUTLA][0-9][0-9])([.,)]?)$')
def fmt(s):
    return str(s).replace('\u2013','-').replace('\u2014','-').replace('\u2011','-').replace('\u00a0',' ').replace('\u200b','').replace('→','>').replace('−','-')
@lru_cache(maxsize=32768)
def sw(t,font='UI',size=10):
    return pdfmetrics.stringWidth(t,font,size)
@lru_cache(maxsize=90)
def color(c):return HexColor(c)
def rows(s):return [t.replace('\\n','\n').split('|') for t in s.strip().split('\n')]
def rc(s):
    return s.strip().split(' ')
def source_title(k):
    return sources[k]['short'] if k in sources else k
class Book:
    def __init__(self):
        self.doc=canvas.Canvas(str(RAW),pagesize=A4,bottomup=1,invariant=1,pageCompression=1,lang='en')
        self.doc.setTitle('Twilio Voice AI Hackathon | Research and build decision')
        self.doc.setAuthor('Independent research for the project team')
        self.doc.setSubject('Public judge evidence, opportunity assessment and a build plan for Second Pickup')
        self.doc.setKeywords('Twilio, hackathon, Voice AI, Conversation Relay, Devpost, 2026-2027')
        self.n=0;self.issues=[];self.depth={};self.bands=[];self.cited=set();self.linkcount=0;self.sections={}
    def issue(self,message):
        self.issues.append(str(self.n)+' '+message)
    def rect(self,x,y,w,h,fill,stroke=None,lw=.6):
        c=self.doc
        if fill:c.setFillColor(color(fill))
        if stroke:c.setStrokeColor(color(stroke));c.setLineWidth(lw)
        c.rect(x,H-y-h,w,h,stroke=bool(stroke),fill=bool(fill))
    def line(self,x1,y1,x2,y2,c=LINE,lw=.65):
        d=self.doc;d.setStrokeColor(color(c));d.setLineWidth(lw);d.line(x1,H-y1,x2,H-y2)
    def dot(self,x,y,r,c=TEAL):
        self.doc.setFillColor(color(c));self.doc.circle(x,H-y,r,fill=1,stroke=0)
    def link(self,link,x,y,w,h):
        r=(x,H-y-h,x+w,H-y)
        if isinstance(link,int): self.doc.linkRect('',f'pg{link}',r,relative=0,thickness=0)
        elif link in amap:self.doc.linkRect('',f'pg{amap[link]}',r,relative=0,thickness=0)
        else:
            if link in sources:
                self.cited.add(link)
                uri=sources[link]['url']
            elif link in extras:uri=extras[link]
            else:uri=link
            assert uri.startswith('https://'),uri
            self.doc.linkURL(uri,r,relative=0,thickness=0)
        self.linkcount+=1
    def txt(self,x,y,t,font='UI',size=10,c=INK,align='left',maxw=0,link=None):
        t=fmt(t)
        width=sw(t,font,size)
        if maxw and width>maxw+.6: self.issue(f'wide {width-maxw:.1f} at {y:.1f} {t[:56]}')
        if align=='right':x-=width
        elif align=='center':x-=width*.5
        if (x<-.5 or x+width>W+.4 or y<0 or y+size>H+.1):self.issue(f'outside {x:.1f},{y:.1f} '+t[:80])
        d=self.doc;d.setFillColor(color(c));d.setFont(font,size)
        d.drawString(x,H-y-size*.86,t)
        if link is not None:self.link(link,x-1.0,y-.8,width+2,size*1.24)
        return width
    def fit(self,x,y,t,w,font='UI',size=10,c=INK,align='left',minimum=8,link=None):
        sz=min(size,w*size/max(.01,sw(fmt(t),font,size)))
        if sz<minimum-.01:self.issue(f'small {sz:.2f} for {t[:45]}')
        return self.txt(x,y,t,font,sz,c,align,maxw=w,link=link)
    def parts(self,s,w,font='UI',size=10.5,c=INK):
        s=fmt(s)
        for paragraph in s.split('\n'):
            items=[];wid=0;space=sw(' ',font,size)
            for word in paragraph.split():
                a=refs.match(word)
                link=None;f=font;tin=c;sz=size
                if a and (a[1] in sources or a[1] in amap):
                    f='Code';sz=size*.88
                    link=a[1];tin=MINT if c in {WHITE,DIM,MINT} else TEAL
                elif word.startswith('*') and word.endswith('*'):
                    f='Bold';word=word[1:-1]
                z=sw(word,f,sz)
                if wid+z+(space if items else 0)>w+.04 and items:
                    yield items,wid
                    items=[];wid=0
                if z>w+.45:self.issue(f'token over {word[:45]} {z:.1f}/{w:.1f}')
                offset=space if items else 0
                items.append((word,f,sz,tin,link,offset,z))
                wid+=offset+z
            yield items,wid
    def height(self,s,w,font='UI',size=10.5,lh=None):
        return (lh or size*1.39)*len(list(self.parts(s,w,font,size)))
    def p(self,x,y,w,s,font='UI',size=10.5,lh=None,c=INK,maxh=None,align='left'):
        start=y;lh=lh or size*1.39
        for items,wid in self.parts(s,w,font,size,c):
            u=x if align=='left' else x+w-wid if align=='right' else x+(w-wid)/2
            group=None;pending=''
            def flush():
                if group is not None:
                    f,sz,tin,ln,ux=group
                    self.txt(ux,y+(size-sz)*.84,pending,f,sz,tin,link=ln)
            for word,f,sz,tin,ln,sp,wd in items:
                u+=sp
                if group is not None and not ln and group[:4]==(f,sz,tin,ln):
                    pending+=' '+word
                else:
                    flush();group=(f,sz,tin,ln,u);pending=word
                u+=wd
            flush();y+=lh
        if maxh is not None and y-start>maxh+.15:self.issue(f'block overflow {y-start-maxh:.1f} at {start:.1f}: {str(s)[:70]}')
        return y
    def tag(self,x,y,t,clr=TEAL,size=9.1,link=None):
        return self.txt(x,y,fmt(t).upper(),'Code',size,clr,link=link)
    def h3(self,x,y,w,s,size=13.2,c=NAVY):
        self.fit(x,y,s,w,'Bold',size,c,minimum=11.2);return y+size+7
    def rule(self,y,x=M,w=WID,clr=LINE):
        self.line(x,y,x+w,y,clr)
    def paragraph(self,y,t,**kw):return self.p(M,y,WID,t,**kw)
    def _start(self,title,group,subtitle='',band='',bg=CANVAS):
        if self.n:self.doc.showPage()
        self.n+=1
        n=self.n
        self.doc.bookmarkPage('pg'+str(self.n))
        self.sections[n]=title
        self.doc.addOutlineEntry(f'{n:02}  {title}', 'pg'+str(n),level=0,closed=False)
        self.rect(0,0,W,H,bg)
        if n==1:return 0
        self.rect(M,28,5,10,TEAL)
        self.tag(M+12,28,'TWILIO   /   VOICE AI',NAVY,9.0)
        self.txt(R,28,group.upper(),'Code',8.9,GRAY,'right',maxw=320)
        self.rule(48)
        self.rule(789)
        self.txt(M,803,'CONTENTS','Code',8.5,TEAL,link=3)
        self.txt(M+65,803,'/','Mono',8.7,GRAY)
        self.txt(M+82,803,'SOURCE INDEX','Code',8.5,TEAL,link=41)
        self.txt(R-40,803,'21 DEC 2026    /    RESEARCH EDITION','Mono',8.3,GRAY,'right')
        self.txt(R,799.8,f'{self.n:02}','SerBold',12.5,TEAL,'right')
        if band:self.tag(M,63,band,RUST,9.2)
        y=82 if band else 65
        self.fit(M,y,title,WID,'Ser',27.2,NAVY,minimum=23.1)
        y+=40
        if subtitle:y=self.p(M,y,WID,subtitle,'UI',11.2,15.9,GRAY)+16
        return y
    def page(self,n,*args,**kwargs):
        y=self._start(*args,**kwargs);assert self.n==n,(self.n,n)
        return y
    def end(self,y,maxy=777):
        self.depth[self.n]=round(y,1)
        if y>maxy+.3:self.issue(f'page depth {y:.1f} exceeds {maxy}')
    def band(self,y,title,body,theme='light',x=M,w=WID,size=10.45,pad=14,lh=None):
        bg,ttl,fg={'light':(PALE,GREEN,INK),'warn':(ROSE,RUST,INK),'dark':(NAVY,MINT,WHITE),'white':(WHITE,TEAL,INK),'blue':(SKY,BLUE,INK)}[theme]
        lh=lh or size*1.4
        hh=self.height(body,w-2*pad,'UI',size,lh)
        h=pad+17+hh+pad-2
        self.rect(x,y,w,h,bg)
        self.tag(x+pad,y+pad-1,title,ttl,9.1)
        self.p(x+pad,y+pad+16,w-pad*2,body,'UI',size,lh,fg)
        return y+h
    def note(self,y,body,x=M,w=WID,size=9.25):
        return self.p(x,y,w,body,'UI',size,size*1.36,GRAY)
    def pair(self,y,a,b,size=10.3,sep=18):
        ends=[]
        for x,(head,body) in zip([M,M+(WID+sep)*.5],[a,b]):
            w=(WID-sep)*.5
            top=self.h3(x,y,w,head)
            ends.append(self.p(x,top,w,body,'UI',size,size*1.4))
        return max(ends)
    def items(self,y,items,lab=110,size=10.35,gap=9,x=M,w=WID,lh=None,rule=True):
        for t,s in items:
            if rule:self.rule(y,x,w)
            y+=gap
            a=self.p(x,y,lab-8,t,'Med',size,lh or size*1.4,TEAL)
            b=self.p(x+lab,y,w-lab,s,'UI',size,lh or size*1.4,INK)
            y=max(a,b)+gap
        return y
    def table(self,y,header,body,widths,x=M,w=WID,size=9.6,lh=None,pad=7,minrow=0,highlight=(),aligns=(),headsize=8.7,zebra=True):
        assert len(header)==len(widths)
        assert abs(sum(widths)-100)<.02, (sum(widths),self.n)
        widths=[z/100*w for z in widths]
        lh=lh or size*1.33
        for i,row in enumerate([header]+body):
            assert len(row)==len(widths),(self.n,row)
            fs=size if i else headsize
            lead=lh if i else headsize*1.25
            fonts=['Med' if j==0 or i==0 else 'UI' for j in range(len(widths))]
            if i in highlight:fonts[0]='Bold'
            hy=max(self.height(t,ww-2*pad,ff,fs,lead) for t,ww,ff in zip(row,widths,fonts))
            py=(pad+.6 if i else 6.8)
            h=max(hy+2*py-1,minrow if i else 0)
            bg=NAVY if not i else PALE if i in highlight else WHITE if (i%2 or not zebra) else FAINT
            self.rect(x,y,w,h,bg)
            xx=x
            for j,(t,ww,ff) in enumerate(zip(row,widths,fonts)):
                align=aligns[j] if j<len(aligns) else 'left'
                self.p(xx+pad,y+py-.3,ww-2*pad,str(t),ff,fs,lead,WHITE if not i else GREEN if i in highlight and not j else INK,align=align)
                xx+=ww
            y+=h
            self.line(x,y,x+w,y,LINE,.45)
        return y
    def nums(self,y,data):
        step=WID/len(data)
        for j,(val,cap) in enumerate(data):
            x=M+j*step
            if j:self.line(x-8,y+4,x-8,y+54,LINE,.65)
            self.fit(x,y,val,step-14,'Ser',23.5,TEAL,minimum=18)
            self.p(x,y+32,step-14,cap,'Med',9.35,12.1,GRAY,maxh=25)
        return y+57.5
    def chartbar(self,x,y,width,frac,fill=TEAL,h=9,bg=LINE):
        self.rect(x,y,width,h,bg);self.rect(x,y,frac*width,h,fill)
    def connects(self,x1,x2,y,c=TEAL):
        self.line(x1,y,x2,y,c,1)
        self.line(x2-3,y-2,x2,y,c,1);self.line(x2-3,y+2,x2,y,c,1)
    def steps(self,y,items,h=80):
        space=15;w=(WID-(len(items)-1)*space)/len(items)
        for j,(title,detail) in enumerate(items):
            x=M+(w+space)*j
            self.rect(x,y,w,h,PALE if j==len(items)-1 else WHITE,LINE)
            self.fit(x+9,y+10,title,w-18,'Bold',10.1,NAVY,minimum=9.2)
            self.p(x+9,y+28,w-18,detail,'UI',9.35,12.4,INK,maxh=h-30)
            if j<len(items)-1:self.connects(x+w+2,x+w+space-2,y+h/2)
        return y+h
    def save(self):
        self.doc.save()
        info={'page_depths':self.depth,'issues':self.issues,'cited':sorted(self.cited),'links':self.linkcount,'titles':self.sections}
        (TMP/'layout.json').write_text(json.dumps(info,ensure_ascii=False,indent=1),encoding='utf8')
        print('pages',self.n,'URI and page links',self.linkcount,'unique evidence',len(self.cited))
        print('bottom y by page',self.depth)
        if self.issues:print('Issues to check:\n'+'\n'.join(self.issues[:110]))

