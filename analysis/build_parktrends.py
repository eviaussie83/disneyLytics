# Per-park weather effects from the 2015-2019 history: how far posted waits ran from what time of day and time of year
# predicted (held-out predictions from the season model in wx/model.py) in rain, cold and heat, and how often rides were closed.
import pandas as pd, numpy as np, json, glob
OUT='/home/claude/out/wdwapp/'; W='/home/claude/wx/'
PARK={'Seven Dwarfs Mine Train':'MK','Pirates of the Caribbean':'MK','Splash Mountain':'MK',"Soarin'":'EP','Spaceship Earth':'EP',"Rock 'n' Roller Coaster":'HS','Toy Story Mania':'HS',
 'Slinky Dog Dash':'HS','Alien Swirling Saucers':'HS','DINOSAUR':'AK','Expedition Everest':'AK','Kilimanjaro Safaris':'AK','Flight of Passage':'AK',"Na'vi River Journey":'AK'}
o=pd.read_parquet(W+'oof.parquet'); o['park']=o.ride.map(PARK); o['res']=o.wait-o.cv_M1
H=pd.concat([pd.read_parquet(x) for x in glob.glob(W+'hourly_*.parquet')]); H['park']=H.ride.map(PARK)
def pct(df): return None if len(df)<300 else round(float(100*df.res.mean()/df.cv_M1.mean()),1)
rows=[]
for pk,name in [('MK','Magic Kingdom'),('EP','EPCOT'),('HS','Hollywood Studios'),('AK','Animal Kingdom')]:
    d=o[o.park==pk]; h=H[H.park==pk]
    rows.append(dict(park=pk,park_name=name,rides=int(d.ride.nunique()),ride_hours=int(len(d)),
        rain_pct=pct(d[d.precip>=0.05]),rain_hours=int((d.precip>=0.05).sum()),
        cold_pct=pct(d[d.feels<55]),cold_hours=int((d.feels<55).sum()),hot_pct=pct(d[d.feels>=95]),hot_hours=int((d.feels>=95).sum()),
        closed_dry_pct=round(float(100*h[h.precip<0.01].closed.mean()),1),closed_heavy_rain_pct=round(float(100*h[h.precip>=0.1].closed.mean()),1)))
meta=[{'label':'Inputs','value':'TouringPlans posted waits for 14 rides, 9:00 to 21:00, 2015 to 2019; hourly Orlando weather from Open-Meteo.com (CC BY 4.0).'},
      {'label':'Method','value':'Each percentage is the average gap between the posted wait and a held-out prediction from time of day, day of week, year and time of year, as a share of that prediction. Rain is an hour with at least 0.05 inch; cold is a feels-like temperature under 55F; hot is 95F or more. Closed shares count hours when the ride reported as down.'}]
json.dump({'rows':rows,'meta':meta,'code':open(__file__).read()},open(OUT+'parktrends.json','w')); json.dump(rows,open(OUT+'parktrends.rows.json','w'))
print(pd.DataFrame(rows).to_string())
