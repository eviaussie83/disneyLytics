# Time-of-year factors for the rides with 2015-2021 history: how the usual wait at each hour in a given week of the
# year compares with that ride's year-round usual, and how much it varies from day to day at that time of year.
import pandas as pd, numpy as np, json
R='/home/claude/data/raw/'; OUT='/home/claude/out/wdwapp/'
rides=json.load(open(OUT+'rides.rows.json')); SLUG={'mk-sevendwarfsminet':'7_dwarfs_train','mk-piratesofthecari':'pirates_of_caribbean','ep-soarin':'soarin','ep-spaceshipearth':'spaceship_earth',
 'hs-rocknrollercoast':'rock_n_rollercoaster','hs-toystorymania':'toy_story_mania','hs-slinkydogdash':'slinky_dog','hs-alienswirlingsau':'alien_saucers','ak-flightofpassage':'flight_of_passage',
 'ak-naviriverjourney':'navi_river','ak-expeditioneveres':'expedition_everest','ak-kilimanjarosafar':'kilimanjaro_safaris'}
H0,H1,WIN=8,22,10; rows=[]
for r in rides:
    if r['basis']!='history' or not r['open']: continue
    d=pd.read_csv(R+SLUG[r['id']]+'.csv',usecols=['datetime','SPOSTMIN']); d=d[d.SPOSTMIN.notna()&(d.SPOSTMIN>=0)]
    ts=pd.to_datetime(d.datetime); d['date']=ts.dt.normalize(); d['hour']=ts.dt.hour
    g=d[(d.hour>=H0)&(d.hour<=H1)].groupby(['date','hour']).SPOSTMIN.mean().reset_index(); g['year']=g.date.dt.year; g['doy']=g.date.dt.dayofyear
    # full calendar years only, and not 2020 (closure and reopening)
    cover=g.groupby('year').date.agg(lambda s:(s.min().dayofyear<=20)&(s.max().dayofyear>=345)); years=[y for y,ok in cover.items() if ok and y!=2020]
    g=g[g.year.isin(years)]; g['rel']=g.SPOSTMIN/g.groupby(['year','hour']).SPOSTMIN.transform('mean')
    for wk in range(1,54):
        c=(wk-1)*7+4; dist=np.abs(g.doy-c); dist=np.minimum(dist,365-dist); s=g[dist<=WIN]
        a=s.groupby('hour').rel.agg(['mean','std','count']).reindex(range(H0,H1+1))
        f=a['mean'].where(a['count']>=20).interpolate(limit_direction='both'); sd=a['std'].where(a['count']>=20).interpolate(limit_direction='both')
        rows.append(dict(key=f"{r['id']}-{wk}",ride_id=r['id'],week=wk,first_hour=H0,days=int(s.date.nunique()),years=len(years),
            factors=','.join(f'{v:.3f}' for v in f),rel_sd=','.join(f'{v:.3f}' for v in sd)))
S=pd.DataFrame(rows)
meta=[{'label':'Inputs','value':'TouringPlans public datasets, posted waits, full calendar years from 2015 to 2021 except 2020.'},
      {'label':'Method','value':'Each hourly wait is divided by that ride\'s average for the same hour and year. A factor is the mean of those ratios over days within 10 days of the middle of the week of the year; rel_sd is their standard deviation.'}]
json.dump({'rows':rows,'meta':meta,'code':open(__file__).read()},open(OUT+'season.json','w')); json.dump(rows,open(OUT+'season.rows.json','w'))
print(len(S), S.groupby('ride_id').agg(years=('years','first'),days=('days','median')).to_string())
for rid in ['mk-sevendwarfsminet','ak-flightofpassage','hs-slinkydogdash']:
    x=S[S.ride_id==rid].set_index('week'); print(rid,{w:round(np.mean([float(v) for v in x.loc[w,'factors'].split(',')[2:12]]),2) for w in [2,6,12,16,22,27,32,36,40,45,48,52,53]}, 'rel_sd wk53', x.loc[53,'rel_sd'].split(',')[5])
import os; print(os.path.getsize(OUT+'season.json'), os.path.getsize(OUT+'season.rows.json'))
