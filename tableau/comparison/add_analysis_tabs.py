"""Append four presentation dashboards to the packaged color workbook."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import duckdb
import numpy as np

parser=argparse.ArgumentParser()
parser.add_argument("source",type=Path)
parser.add_argument("output",type=Path)
args=parser.parse_args()
assert args.source.resolve()!=args.output.resolve()
artifacts=Path("artifacts/tune97")
ids,_,labels=np.fromfile(artifacts/"test.meta","<f8").reshape(3,-1)
_,days,valid_labels=np.fromfile(artifacts/"valid.meta","<f8").reshape(3,-1)
assert len(labels)==863900 and int(labels.sum())==1611
assert len(valid_labels)==482773 and int(valid_labels.sum())==539
with open("research/tune97/test.csv") as f:
    rows=list(csv.DictReader(f))
configs=[("Tuned DDESONN", "DDESONN", "h24-r0.125-e128"),
         ("Tuned Keras","Keras","h12-r0.060-e128")]
scores={}
alert={}
for name,method,key in configs:
    for split,n in [("test",len(labels)),("valid",len(valid_labels))]:
        parts=[np.fromfile(artifacts/f"{key}-{seed}-{method}-{split}.bin","<f8") for seed in (42,43,44)]
        assert all(len(p)==n and np.isfinite(p).all() for p in parts)
        scores[name,split]=np.mean(parts,axis=0)
    ref=next(r for r in rows if r["key"]==key and r["method"]==method)
    alert[name]=scores[name,"test"]>=float(ref["threshold"])
    assert labels[alert[name]].sum()==int(ref["tp"])
    assert alert[name].sum()-labels[alert[name]].sum()==int(ref["fp"])
base="Original DDESONN"
control=Path("artifacts/payment")
assert (control/"test.meta").read_bytes()==(artifacts/"test.meta").read_bytes()
with open("benchmark/payment_test.csv") as f:
    ref=next(r for r in csv.DictReader(f) if r["method"]=="DDESONN"
             and r["chosen"]=="TRUE" and r["window"]=="full")
p=np.mean([np.fromfile(control/f'{ref["key"]}-{seed}-DDESONN-test.bin',"<f8")
           for seed in (42,43,44)],axis=0)
alert[base]=p>=float(ref["threshold"])
assert labels[alert[base]].sum()==int(ref["tp"])
assert alert[base].sum()-labels[alert[base]].sum()==int(ref["fp"])
with duckdb.connect("data/processed/hi.duckdb",read_only=True) as db:
    usd={i:Decimal(str(a)) for i,a in db.execute("""
        SELECT id, paid FROM tx WHERE y=1 AND ts >= '2022-09-09' AND currency='US Dollar'
    """).fetchall()}
assert usd.keys() <= set(ids[labels==1])
d,k=[x[0] for x in configs]

navy,blue,purple,orange,red="#143456","#2162a5","#7442a8","#ad4b05","#b52936"

def add(parent,tag,**attrs):
    return ET.SubElement(parent,tag,{k.replace("_","-"):str(v) for k,v in attrs.items()})

with ZipFile(args.source) as original:
    members={name:original.read(name) for name in original.namelist()}
xml_name=next(name for name in members if name.endswith(".twb"))
root=ET.fromstring(members[xml_name])
preserved={tag:[ET.tostring(x) for x in root.findall(f"./{tag}/*")]
           for tag in ("dashboards","worksheets","windows")}

def dashboard(name,headline,subtitle):
    dash=add(root.find("dashboards"),"dashboard",name=name)
    add(dash,"style")
    add(dash,"size",minwidth=1320,maxwidth=1320,minheight=760,maxheight=760)
    zones=add(dash,"zones")
    window=add(root.find("windows"),"window",**{"class":"dashboard"},name=name)
    add(window,"viewpoints")
    add(window,"active",id="-1")
    add(window,"device-preview")
    def text(value,x,y,w,h,color=navy,size=13,bold=False):
        z=add(zones,"zone",id=len(zones)+1,x=x,y=y,w=w,h=h,type_v2="text")
        rich=add(z,"formatted-text")
        add(rich,"run",fontcolor=color,fontsize=size,bold=str(bold).lower()).text=value
    text(headline,3000,2800,94000,8200,size=26,bold=True)
    text(subtitle,3000,12300,94000,8200,size=14)
    return text

def grid(text,headers,body,widths,row_height=6500):
    x=3000
    for title,width in zip(headers,widths):
        text(title,x,32000,width-700,5600,navy,12,True)
        x+=width
    for i,row in enumerate(body):
        x=3000
        for (value,color),width in zip(row,widths):
            text(value,x,39000+i*row_height,width-700,row_height-600,color,13,i==0)
            x+=width

def dollars(amount):
    return f"${amount:,.0f}"

workload=[]
metrics={}
for budget in (50,100,200):
    for name in (d,k):
        # Freeze a validation cutoff at the largest whole score group within capacity.
        score=scores[name,"valid"]
        order=np.sort(score)[::-1]
        count=budget*len(np.unique(days))
        ends=np.flatnonzero(np.r_[order[:-1]!=order[1:],True])+1
        eligible=ends[ends<=count]
        cut=order[eligible[-1]-1] if len(eligible) else np.inf
        validation_alerts=int((score>=cut).sum())
        assert validation_alerts<=count
        selected=scores[name,"test"]>=cut
        caught=int(labels[selected].sum())
        reviewed=int(selected.sum())
        metrics[budget,name]=(caught,reviewed)
        workload.append([(f"{budget}/day",purple),(name,navy),(f"{reviewed:,}",orange),
                         (f"{caught:,}",red),(f"{reviewed-caught:,}",orange),
                         (f"{caught/reviewed:.1%}" if reviewed else "—",navy)])
text=dashboard("Review workload","What can we catch with a limited review team?",
               "Each model gets a cutoff chosen on September 8 validation. We then apply that cutoff to September 9–18.")
a,b=metrics[100,d],metrics[100,k]
text(f"At the 100-alert validation setting, tuned DDESONN caught {a[0]:,} labeled payments with {a[1]:,} test alerts. Tuned Keras caught {b[0]:,} with {b[1]:,} alerts.",3000,22500,94000,7200,purple,15,True)
grid(text,["Validation target","Model","Test alerts","Laundering caught","False alerts","Precision"],workload,[15000,22000,13000,18000,14000,12000])
text("The capacity setting is a validation target. The number of alerts can change in the test period.",3000,86500,94000,5500,size=12)

test_groups=[
    ("Both models","Both",alert[d]&alert[k],red),
    ("Tuned DDESONN only","DDESONN only",alert[d]&~alert[k],purple),
    ("Tuned Keras only","Keras only",~alert[d]&alert[k],purple),
    ("Neither model","Neither",~alert[d]&~alert[k],blue),
]
body=[]
for name,_,mask,color in test_groups:
    hits=int(labels[mask].sum())
    amount=sum((usd[i] for i in ids[mask & (labels==1)] if i in usd),Decimal(0))
    body.append([(name,color),(f"{hits:,}",color),(dollars(amount),color)])
assert sum(int(row[1][0].replace(",","")) for row in body)==1611
text=dashboard("Model disagreements","Did both models catch the same payments?",
               "Tuned DDESONN and tuned Keras use their original validation-selected thresholds on the same test rows.")
text(f"DDESONN caught {body[1][1][0]} labeled payments that Keras missed. Keras caught {body[2][1][0]} that DDESONN missed.",3000,22500,94000,7200,purple,15,True)
grid(text,["Alert decisions","Labeled payments","USD payment value"],body,[42000,23000,29000],10500)
text("Blue shows historical labels missed by both models. Purple highlights disagreements. The dollar column includes USD payments only.",3000,86500,94000,6500,size=12)

concentration=[]
totals={}
for name in (d,k,base):
    amounts=sorted((usd[i] for i in ids[alert[name]&(labels==1)] if i in usd),reverse=True)
    total=sum(amounts)
    totals[name]=total
    concentration.append([(name,navy),(dollars(total),red),*( (f"{sum(amounts[:n])/total:.1%}",purple) for n in (1,5,10))])
text=dashboard("Dollar concentration","How much of the flagged value comes from large payments?",
               "Each percentage shows the share of a model’s flagged USD value accounted for by its largest labeled payments.")
text(f"The original DDESONN flagged {dollars(totals[base])} in labeled USD payments, versus {dollars(totals[d])} for tuned DDESONN.",3000,22500,94000,7200,purple,15,True)
grid(text,["Model","USD value flagged","Largest payment","Largest 5","Largest 10"],concentration,[27000,24000,16000,13000,14000],11000)
text("The amounts come from the synthetic transaction file and represent payment value flagged for review. The test file contains no recovery or loss-prevention outcomes.",3000,80500,94000,9000,size=12)

text=dashboard("How DDESONN improved","From 67.72% to 70.20% F1",
               "Original and tuned refer to two versions of DDESONN evaluated on the same held-out AML test transactions.")
stages=[
    ("Original benchmark","67.72% F1","80 features. This is Original DDESONN in the other tabs.",blue),
    ("All four feature groups","68.87% F1","99 features. We tried all four graph-inspired groups together.",purple),
    ("Three feature groups","69.85% F1","97 features. The highest observed test result dropped the extra reverse-direction group.",purple),
    ("Tuned DDESONN","70.20% F1","Same 97 features. Validation selected 128 training epochs, up from 64.",red),
]
for i,(title,score,caption,color) in enumerate(stages):
    x=3000+i*23900
    text(title,x,28000,21500,6500,color,15,True)
    text(score,x,35000,21500,8500,color,24,True)
    text(caption,x,44500,21500,13500,navy,13)
    if i<3:
        text("→",x+21500,35000,2400,6500,navy,14,True)
text("The three feature ideas",3000,63500,94000,4600,navy,16,True)
text("Multi-aggregation summarizes nearby accounts. Edge Updates inspired features that track payment history between two accounts. Degree scaling adjusts signals for how connected an account is.",
     3000,68700,94000,11000,purple,14)
text("69.85% was the highest observed test result in the feature comparison. The final result still needs confirmation on fresh transactions.",
     3000,84400,94000,8000,navy,12)

for tag,expected in preserved.items():
    assert [ET.tostring(x) for x in root.findall(f"./{tag}/*")][:len(expected)]==expected
for z in root.findall("./dashboards/dashboard/zones/zone"):
    assert int(z.get("x"))+int(z.get("w"))<=100000
    assert int(z.get("y"))+int(z.get("h"))<=100000
members[xml_name]=ET.tostring(root,encoding="utf-8",xml_declaration=True)
with ZipFile(args.output,"w",ZIP_DEFLATED) as dest:
    for name,content in members.items():
        dest.writestr(name,content)
with ZipFile(args.output) as check:
    assert check.testzip() is None
    verified=ET.fromstring(check.read(xml_name))
    assert len(verified.findall("./dashboards/dashboard"))==6
    for window in verified.findall("./windows/window"):
        assert [x.tag for x in window] in (["cards"],["cards","viewpoint"],["viewpoints","active","device-preview"])
print(args.output)
print("Workload at 100/day:",a,b)
print("Disagreements:",body)
print("Concentration:",concentration)
