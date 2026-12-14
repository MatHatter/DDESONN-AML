"""Package the existing overview with a native Tableau comparison dashboard."""
import argparse
import csv
import io
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

parser = argparse.ArgumentParser()
parser.add_argument("--best-only", action="store_true", help="Show the leading models and the matched DDESONN feature comparison.")
args = parser.parse_args()

folder = Path(__file__).resolve().parent
root = ET.parse(folder.parent / "overview-template.xml").getroot()
data = list(csv.DictReader((folder / "model-daily.csv").open()))
with (folder / "usd-daily.csv").open() as usd_file:
    usd = {(r["model"],r["date"]):r for r in csv.DictReader(usd_file)}
models = ["DDESONN · 97 tuned", "Keras · 97 tuned", "XGBoost", "Logistic regression",
          "DDESONN · 80 features", "Keras · 80 features",
          "DDESONN · 99 features", "Keras · 99 features",
          "DDESONN · + XGBoost score", "Keras · + XGBoost score"]
if args.best_only:
    models = ["DDESONN · 97 tuned", "DDESONN · + XGBoost score", "Keras · + XGBoost score"]
data = [row for row in data if row["model"] in models]
assert len(data) == len(models)*10
assert {(r["model"],r["date"]) for r in data} == {key for key in usd if key[0] in models}
with (folder/"anomaly-daily.csv").open() as f:
    anomalies = {r["date"]:int(r["anomaly_count"]) for r in csv.DictReader(f)}
assert len(anomalies)==10
for row in data:
    row["anomaly_count"] = anomalies[row["date"]]
    amounts = usd[row["model"],row["date"]]
    for field in ("usd_labeled","usd_caught","usd_missed"):
        row[field] = amounts[field]
    row["usd_ddesonn"] = usd[models[0],row["date"]]["usd_caught"]
    row["model_id"] = models.index(row["model"]) + 1
    row["day"] = int(row["date"][-2:])
for model in models:
    model_rows = [row for row in data if row["model"] == model]
    assert len({row["date"] for row in model_rows}) == 10
    assert sum(int(row["transactions"]) for row in model_rows) == 863900
    assert sum(int(row["labeled"]) for row in model_rows) == 1611
    assert all(int(row["caught"])+int(row["false_alerts"])==int(row["alerts"]) for row in model_rows)

def add(parent, tag, **attrs):
    return ET.SubElement(parent,tag,{k.replace("_","-"):str(v) for k,v in attrs.items()})

sources = root.find("datasources")
params = add(sources,"datasource",name="Parameters",hasconnection="false",inline="true",version="18.1")
for name,value,limits in [
    ("Model number",1,(1,len(models))),("Start day",9,(9,18)),("End day",18,(9,18)),
]:
    col = add(params,"column",name=f"[{name}]",caption=name,datatype="integer",role="measure",
              type="quantitative",value=value,param_domain_type="range" if limits else "any")
    add(col,"calculation",**{"class":"tableau"},formula=value)
    if limits:
        add(col,"range",min=limits[0],max=limits[1],granularity=1)

source = add(sources,"datasource",name="comparison",caption="AML Model Comparison",inline="true",version="18.1")
filename = "AML-model-daily.csv"
conn = add(source,"connection",**{"class":"textscan"},directory="Data",filename=filename,
           separator=",",header="yes",charset="UTF-8",locale="en_US")
relation = add(conn,"relation",name=filename,table=f"[{filename}]",type="table")
physical = add(relation,"columns",header="yes",separator=",")
for i,field in enumerate(data[0]):
    kind = "string" if field=="model" else "date" if field=="date" else "real" if field.startswith("usd_") else "integer"
    add(physical,"column",name=field,datatype=kind,ordinal=i)
    dim = field in ("model","date","day","model_id")
    add(source,"column",name=f"[{field}]",datatype=kind,role="dimension" if dim else "measure",
        type="nominal" if dim else "quantitative")
window = "([day] >= MIN([Parameters].[Start day], [Parameters].[End day]) AND [day] <= MAX([Parameters].[Start day], [Parameters].[End day]))"
selected = window + " AND [model_id] = [Parameters].[Model number]"
def calc(name,formula,fmt=None,kind="real"):
    attrs = {"default_format":fmt} if fmt else {}
    col = add(source,"column",name=f"[{name}]",datatype=kind,
              role="dimension" if kind=="string" else "measure",
              type="nominal" if kind=="string" else "quantitative",**attrs)
    add(col,"calculation",**{"class":"tableau"},formula=formula)

for label,key in [("Historical laundering","labeled"),("Review alerts","alerts"),("Laundering caught","caught"),("Isolation Forest anomalies","anomaly_count")]:
    calc(label,f"SUM(IF {selected} THEN [{key}] END)","n#,##0")
calc("Selected model",f"MIN(IF {selected} THEN [model] END)",kind="string")
calc("Precision","[Laundering caught] / [Review alerts]","p0.00%")
calc("Recall","[Laundering caught] / [Historical laundering]","p0.00%")
calc("F1","2 * [Laundering caught] / ([Review alerts] + [Historical laundering])","p0.00%")
calc("False alerts selected",f"SUM(IF {selected} THEN [false_alerts] END)","n#,##0")
for label,field in [("Caught","caught"),("Missed","labeled] - [caught"),("False alerts","false_alerts")]:
    calc(label,f"SUM(IF {window} THEN [{field}] END)","n#,##0")

usd_format = "c$#,##0"
calc("F1 by model",f"2 * SUM(IF {window} THEN [caught] END) / SUM(IF {window} THEN [alerts] + [labeled] END)","p0.00%")
calc("USD flagged",f"SUM(IF {window} THEN [usd_caught] END)",usd_format)
calc("USD missed",f"SUM(IF {window} THEN [usd_missed] END)",usd_format)
calc("DDESONN USD difference per day",
     f"SUM(IF {window} THEN [usd_ddesonn] - [usd_caught] END) / COUNTD(IF {window} THEN [date] END)",usd_format)

dashboard = add(root.find("dashboards"),"dashboard",name="AML model comparison")
add(dashboard,"style")
add(dashboard,"size",minwidth=1440,maxwidth=1440,minheight=1730,maxheight=1730)
zones = add(dashboard,"zones")
dashwindow = add(root.find("windows"),"window",**{"class":"dashboard"},name="AML model comparison")
views = add(dashwindow,"viewpoints")
def zone(x,y,w,h,**attrs):
    return add(zones,"zone",id=len(zones)+1,x=x,y=y,w=w,h=h,**attrs)
def note(value,x,y,w,h,color="#183b60",size=11):
    node = zone(x,y,w,h,type_v2="text")
    add(add(node,"formatted-text"),"run",fontcolor=color,fontsize=size).text=value

def sheet(name,field,color,x,y,w,h,axis=None,kind="Text"):
    from copy import deepcopy
    ws = add(root.find("worksheets"),"worksheet",name=name)
    table = add(ws,"table")
    view = add(table,"view")
    declarations = add(view,"datasources")
    add(declarations,"datasource",name="comparison",caption="AML Model Comparison")
    add(declarations,"datasource",name="Parameters")
    pd = add(view,"datasource-dependencies",datasource="Parameters")
    pd.extend(deepcopy(list(params)))
    dep = add(view,"datasource-dependencies",datasource="comparison")
    dep.extend(deepcopy(source.findall("column")))
    datatype = "nominal" if field=="Selected model" else "quantitative"
    suffix = "nk" if datatype=="nominal" else "qk"
    instance = f"[usr:{field}:{suffix}]"
    add(dep,"column-instance",column=f"[{field}]",derivation="User",name=instance,pivot="key",type=datatype)
    val = "[comparison]."+instance
    axis_ref = None
    if axis:
        add(dep,"column-instance",column=f"[{axis}]",derivation="None",name=f"[none:{axis}:nk]",pivot="key",type="nominal")
        axis_ref = f"[comparison].[none:{axis}:nk]"
    add(view,"aggregation",value="true")
    add(table,"style")
    pane = add(add(table,"panes"),"pane")
    add(add(pane,"view"),"breakdown",value="auto")
    add(pane,"mark",**{"class":kind})
    if kind=="Text":
        add(add(pane,"encodings"),"text",column=val)
    rule = add(add(pane,"style"),"style-rule",element="mark")
    add(rule,"format",attr="color",value=color)
    if kind=="Text":
        add(rule,"format",attr="font-size",value=18)
    add(table,"rows").text = axis_ref if axis=="model" else val if axis else None
    add(table,"cols").text = val if axis=="model" else axis_ref
    window_node = add(root.find("windows"),"window",**{"class":"worksheet"},name=name)
    strip=add(add(add(window_node,"cards"),"edge",name="top"),"strip",size=2147483647)
    for card in ("columns","rows","title"):
        add(strip,"card",type=card)
    zoom=add(views,"viewpoint",name=name)
    add(zoom,"zoom",type="entire-view")
    zone(x,y,w,h,name=name,show_title="true")

note("DDESONN F1  /  70.20% BASE  •  69.55% WITH XGBOOST SCORE" if args.best_only else "AML MODEL COMPARISON  /  HI-SMALL TEST",1800,1100,96000,4500,size=22)
for i,name in enumerate(("Model number","Start day","End day")):
    zone(1800+i*32500,5900,31000,6900,type_v2="paramctrl",param=f"[Parameters].[{name}]")
note("Model numbers  •  "+"  /  ".join(f"{i} {m}" for i,m in enumerate(models,1)),
     1800,12800,96500,6500,size=10)
for i,(label,color) in enumerate([
    ("Selected model","#183b60"),("Precision","#2162a5"),("Recall","#2162a5"),
    ("F1","#183b60"),("False alerts selected","#ad4b05"),
]):
    x,w=[(1800,25000),(28300,16000),(45800,16000),(63300,15000),(79800,18400)][i]
    sheet(label,label,color,x,19600,w,9500)
for i,(label,color) in enumerate([
    ("Historical laundering","#2162a5"),("Isolation Forest anomalies","#7442a8"),
    ("Review alerts","#ad4b05"),("Laundering caught","#b52936"),
]):
    x = 1800+i*24400
    note("■ "+label,x,29200,22800,2500,color=color,size=12)
    sheet(label,label,color,x,32000,22800,21500,axis="date",kind="Bar")
note("MODEL TRADE-OFF  /  SAME TEST TRANSACTIONS",1800,54500,96000,3700,size=14)
for i,(label,color) in enumerate([("Caught","#b52936"),("F1 by model","#2162a5"),("False alerts","#ad4b05")]):
    sheet(label if label=="F1 by model" else label+" by model",label,color,1800+i*32500,58500,31000,30000,axis="model",kind="Bar")
note("Blue = historical labels. Purple = Isolation Forest scores at or above the training 99th percentile. Orange = review alerts. Red = alerted transactions with a laundering label. Groups can overlap.",1800,89400,96000,4300)
note("Data provenance  •  We used the authors’ linked HI-Small download. We attempted to obtain the historical release and used the best available file. The paper reports a different label rate.",1800,94000,96000,5000,size=10)

for existing_zone in zones:
    for dimension in ("y","h"):
        existing_zone.set(dimension,str(round(int(existing_zone.get(dimension))*0.75)))
note("USD PAYMENT VALUE  /  LABELED LAUNDERING",1800,75100,96000,3000,size=14)
for i,(title,field,color) in enumerate([
    ("USD flagged by model","USD flagged","#b52936"),
    ("USD missed by model","USD missed","#2162a5"),
    ("Tuned DDESONN minus model · USD flagged per day","DDESONN USD difference per day","#183b60"),
]):
    sheet(title,field,color,1800+i*32500,78500,31000,17100,axis="model",kind="Bar")
note("Uses USD payment amounts from the synthetic test file. Other currencies are excluded. Payment value does not measure losses prevented or money recovered.",
     1800,96200,96000,3600,size=10)

for existing_zone in zones:
    for dimension in ("y","h"):
        existing_zone.set(dimension,str(round(int(existing_zone.get(dimension))*0.88)))
note("PUBLISHED RESEARCH REFERENCE  /  SMALL HI F1",1800,88500,96000,2600,size=14)
note("GIN 28.70%   •   Multi-PNA 64.59%   •   Multi-PNA + Edge Updates 68.16%  |  arXiv:2306.11586, Table 2",
     1800,91100,96000,2200)
note("The two DDESONN runs share training settings. Adding the XGBoost score reduced F1 by 0.65 points, caught 14 fewer labeled payments, and added one false alert. IBM’s published F1 is a research reference. We attempted to request the exact split and row-level predictions, but could not obtain them." if args.best_only else "We attempted to contact the developers for the exact dataset version, split IDs and test predictions. Posting was blocked and the artifacts remain unavailable to us. The published scores use the paper’s evaluation. Row-level predictions would let others verify the metrics and compare on identical test transactions without retraining.",
     1800,93700,96000,6100,size=11)

add(dashwindow,"active",id="-1")
add(dashwindow,"device-preview")
ET.indent(root)
xml = ET.tostring(root,encoding="utf-8",xml_declaration=True)
target = Path("artifacts/tableau") / ("AML-Best-Models-XGBoost-Comparison.twbx" if args.best_only else "AML-Model-Benchmarks-Color.twbx")
csv_buffer = io.StringIO()
writer = csv.DictWriter(csv_buffer,fieldnames=list(data[0]))
writer.writeheader()
writer.writerows(data)
with ZipFile(target,"w",ZIP_DEFLATED) as package:
    package.writestr("AML-Overview.twb",xml)
    package.write(folder.parent/"Data/HI-Small_daily.csv","Data/HI-Small_daily.csv")
    package.writestr(f"Data/{filename}",csv_buffer.getvalue())
with ZipFile(target) as package:
    assert package.testzip() is None
    verified=ET.fromstring(package.read("AML-Overview.twb"))
    assert [d.get("name") for d in verified.findall("./dashboards/dashboard")] == ["AML overview","AML model comparison"]
print(target)
