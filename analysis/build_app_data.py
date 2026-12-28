import pandas as pd, numpy as np, json, glob, os, re
R='/home/claude/data/'; OUT='/home/claude/out/wdwapp/'; os.makedirs(OUT,exist_ok=True)
M0,M1=7*60,23*60; NM=M1-M0
co=pd.read_csv(R+'coords_all_entities.csv'); co=co[co.park.isin(['MK','EP','HS','AK'])]
PARKN={'MK':'Magic Kingdom','EP':'EPCOT','HS':'Hollywood Studios','AK':'Animal Kingdom'}
TP={'7_dwarfs_train':('MK','Seven Dwarfs Mine Train',1),'pirates_of_caribbean':('MK','Pirates of the Caribbean',1),'splash_mountain':('MK','Splash Mountain',0),
    'soarin':('EP',"Soarin' Across America",1),'spaceship_earth':('EP','Spaceship Earth',1),
    'rock_n_rollercoaster':('HS','Rock ’n’ Roller Coaster Starring The Muppets',1),'toy_story_mania':('HS','Toy Story Mania!',1),'slinky_dog':('HS','Slinky Dog Dash',1),'alien_saucers':('HS','Alien Swirling Saucers',1),
    'flight_of_passage':('AK','Avatar Flight of Passage',1),'navi_river':('AK',"Na'vi River Journey",1),'expedition_everest':('AK','Expedition Everest - Legend of the Forbidden Mountain',1),'kilimanjaro_safaris':('AK','Kilimanjaro Safaris',1),'dinosaur':('AK','DINOSAUR',0)}
CLOSED_AT={'Splash Mountain':"Tiana's Bayou Adventure"}
SHORT={'Living with the Land – Glimmering Greenhouses':'Living with the Land','Vacation Fun - An Original Animated Short with Mickey & Minnie':'Vacation Fun','Kilimanjaro Safaris: Twilight Tales — Limited Time Offering':'Safaris: Twilight Tales',"Bluey's Wild World at Conservation Station":"Bluey's Wild World",'Avatar Flight of Passage':'Flight of Passage',
 'Expedition Everest - Legend of the Forbidden Mountain':'Expedition Everest','Zootopia: Better Zoogether!':'Zootopia: Better Zoogether','Meet Favorite Disney Pals at Adventurers Outpost':'Adventurers Outpost meet',
 'Rock ’n’ Roller Coaster Starring The Muppets':"Rock 'n' Roller Coaster","Soarin' Across America":"Soarin'",'Guardians of the Galaxy: Cosmic Rewind':'Cosmic Rewind','Gran Fiesta Tour Starring The Three Caballeros':'Gran Fiesta Tour',
 'Journey Into Imagination With Figment':'Journey Into Imagination','Meet Anna and Elsa at Royal Sommerhus':'Meet Anna & Elsa','Meet Beloved Disney Pals at Mickey & Friends':'Mickey & Friends meet',"Remy's Ratatouille Adventure":"Remy's Ratatouille",
 'The Seas with Nemo & Friends':'The Seas with Nemo','Canada Far and Wide in Circle-Vision 360':'Canada Far and Wide','Meet Edna Mode at the Edna Mode Experience':'Meet Edna Mode','Meet Olaf at Celebrity Spotlight':'Meet Olaf',
 'Meet Disney Stars at Red Carpet Dreams':'Red Carpet Dreams','Star Wars: Rise of the Resistance':'Rise of the Resistance',"Mickey & Minnie's Runaway Railway":'Runaway Railway','Millennium Falcon: Smugglers Run':'Smugglers Run',
 'Star Tours – The Adventures Continue':'Star Tours','The Twilight Zone™ Tower of Terror':'Tower of Terror','Big Thunder Mountain Railroad':'Big Thunder Mountain','Buzz Lightyear’s Space Ranger Spin':'Buzz Lightyear',
 'Dumbo the Flying Elephant':'Dumbo','The Magic Carpets of Aladdin':'Magic Carpets of Aladdin','Tomorrowland Transit Authority PeopleMover':'PeopleMover','Prince Charming Regal Carrousel':'Regal Carrousel',
 'Under the Sea - Journey of The Little Mermaid':'Under the Sea (Little Mermaid)','The Many Adventures of Winnie the Pooh':'Winnie the Pooh','"it\'s a small world"':"it's a small world",'Walt Disney\'s Carousel of Progress':'Carousel of Progress',
 'Walt Disney World Railroad - Frontierland':'Railroad, Frontierland','Walt Disney World Railroad - Fantasyland':'Railroad, Fantasyland','Walt Disney World Railroad - Main Street, U.S.A.':'Railroad, Main Street',
 'Monsters Inc. Laugh Floor':'Monsters Inc. Laugh Floor',"Mickey's PhilharMagic":'PhilharMagic','Walt Disney\'s Enchanted Tiki Room':'Enchanted Tiki Room','A Pirate\'s Adventure ~ Treasures of the Seven Seas':"A Pirate's Adventure"}
def tp_matrix(f):
    d=pd.read_csv(R+f'raw/{f}.csv',usecols=['datetime','SPOSTMIN']); d=d[d.SPOSTMIN.notna()&(d.SPOSTMIN>=0)]
    t=pd.to_datetime(d.datetime); d=d.assign(date=t.dt.strftime('%Y-%m-%d').values,m=(t.dt.hour*60+t.dt.minute).values); d=d[(d.m>=M0)&(d.m<M1)]
    g=d.groupby('date').m; ok=(g.size()>=40)&(g.apply(lambda s:s.diff().median())<=7.5); d=d[d.date.isin(ok.index[ok])]
    dates=np.sort(d.date.unique()); A=np.full((len(dates),NM),np.nan); A[np.searchsorted(dates,d.date.values),d.m.values-M0]=d.SPOSTMIN.values
    return dates,pd.DataFrame(A).ffill(axis=1,limit=20).values
def tpw_matrices():
    out={}
    for f in sorted(glob.glob(R+'tpw/hist_??_2026-12-2[2-7].json')):
        pk=os.path.basename(f)[5:7]; j=json.load(open(f)); day=j['range']['from']; base=pd.Timestamp(day,tz='America/New_York')
        for e in j['entities']:
            if e.get('entityType')!='ATTRACTION': continue
            op=e.get('opening') or {}; rows=[]
            for r in [dict(op,time=op.get('time'))]+e.get('history',[]):
                if not r.get('time'): continue
                m=(pd.Timestamp(r['time']).tz_convert('America/New_York')-base).total_seconds()/60
                w=((r.get('queue') or {}).get('STANDBY') or {}).get('waitTime')
                rows.append((m, w if (r.get('status')=='OPERATING' and w is not None) else np.nan))
            a=np.full(NM,np.nan); rows.sort(key=lambda x:x[0])
            for i,(m,w) in enumerate(rows):
                end=rows[i+1][0] if i+1<len(rows) else 24*60
                lo,hi=int(max(np.ceil(m),M0))-M0,int(min(np.ceil(end),M1))-M0
                if hi>lo: a[lo:hi]=w
            out.setdefault((pk,e['name'],e['id']),{})[day]=a
    return out
def stats(A,min_days):
    rows=[]
    for s in range(0,NM,15):
        w=A[:,s]; ok=~np.isnan(w)
        if ok.sum()<min_days: continue
        r=dict(slot=f'{(M0+s)//60}:{(M0+s)%60:02d}',minute=M0+s,days=int(ok.sum()),median_wait=float(np.median(w[ok])),mean_wait=round(float(w[ok].mean()),1))
        if s+60<NM:
            v=A[:,s+60]; b=ok&~np.isnan(v)
            if b.sum()>=min_days: r.update(days_60=int(b.sum()),lower_60_days=int((v[b]<w[b]).sum()),pct_lower_60=round(100*float((v[b]<w[b]).mean())),pct_higher_60=round(100*float((v[b]>w[b]).mean())),median_change_60=float(np.median(v[b]-w[b])))
        rows.append(r)
    return rows
def day_components(A):
    # the ride's usual operating window: 5-minute slots where at least half the days (and at least 3) have a posted wait,
    # with breaks of up to 30 minutes bridged
    G=A[:,::5]; have=(~np.isnan(G)).sum(0); fin=have>=max(3,int(np.ceil(len(G)/2))); idx=np.where(fin)[0]
    if not len(idx): return []
    runs=[]; st=idx[0]; pv=idx[0]
    for q in idx[1:]:
        if q-pv>7: runs.append((st,pv+1)); st=q
        pv=q
    runs.append((st,pv+1)); off,end=max(runs,key=lambda r:r[1]-r[0]); N=end-off
    if N<36: return []
    X=G[:,off:end]; cov=(~np.isnan(X)).mean(1)
    keep=cov>=0.95 if (len(A)>30 or (cov>=0.95).sum()>=4) else cov>=0.8      # days that cover that window
    X=X[keep]
    if len(X)<3: return []
    mean=pd.Series(np.nanmean(X,0)).interpolate(limit_area='inside').values
    if not np.isfinite(mean).all(): return []
    sd=pd.Series(np.nanstd(X,0,ddof=1)).interpolate(limit_direction='both').fillna(0).values      # spread across days at each time of day
    x=np.arange(N); mu=mean.mean(); sl=((mean-mu)*(x-x.mean())).sum()/((x-x.mean())**2).sum(); tr=mu+sl*(x-x.mean()); Y=mean-tr
    F=np.fft.rfft(np.r_[Y,Y[::-1]]); k=np.arange(N+1); per=np.divide(2*N*5,k,out=np.full(N+1,np.inf),where=k>0)
    def rec(m): G2=F.copy(); G2[~m]=0; return np.fft.irfft(G2,n=2*N)[:N]
    c1=tr+rec(per>120); c2=rec((per>40)&(per<=120)); c3=rec((per>=15)&(per<=40))
    t=lambda i: M0+(i+off)*5
    return [dict(time=f'{t(i)//60}:{t(i)%60:02d}',minute=t(i),average_wait=round(float(mean[i]),1),over_2h=round(float(c1[i]),1),from_40_to_120=round(float(c2[i]),2),from_15_to_40=round(float(c3[i]),2),sd_wait=round(float(sd[i]),1),days=int(len(X))) for i in range(N)]
def components(A):
    rows=day_components(A); a,b=9*60-M0,17*60-M0
    if len(A[(~np.isnan(A[:,a:b:5])).mean(1)>=0.95])<3: return rows,None
    Z=A[:,a:b]; Z=Z[(~np.isnan(Z)).mean(1)>=0.95]; Z=pd.DataFrame(Z).ffill(axis=1).bfill(axis=1).values; n=Z.shape[1]; xx=np.arange(n)
    D=Z-Z.mean(1,keepdims=True); D=D-((D*(xx-xx.mean())).sum(1,keepdims=True)/((xx-xx.mean())**2).sum())*(xx-xx.mean())
    w=np.hanning(n); Fd=np.fft.rfft(D*w,axis=1); P=2*np.abs(Fd)**2/(n*(w**2).sum()); kk=np.arange(n//2+1); pp=np.divide(n,kk,out=np.full(len(kk),np.inf),where=kk>0); keep=(pp>=15)&(pp<=480); tot=P[:,keep].sum(1)
    if not (tot>0).any(): return rows,None
    sh=lambda lo,hi: round(100*float(np.nanmedian(P[:,(pp>=lo)&(pp<hi)].sum(1)/np.where(tot>0,tot,np.nan))),1)
    lk=lambda lo,hi: round(100*float((np.abs(Fd.mean(0))[(pp>=lo)&(pp<hi)]**2).sum()/max((np.abs(Fd)**2).mean(0)[(pp>=lo)&(pp<hi)].sum(),1e-9)),1)
    return rows,dict(days=int(len(Z)),pct_over_2h=sh(120,481),pct_40_to_120=sh(40,120),pct_15_to_40=sh(15,40.01),typical_size_15_to_40=round(float(np.median(np.sqrt(P[:,(pp>=15)&(pp<=40)].sum(1)))),1),pct_same_time_over_2h=lk(120,481))
tpw=tpw_matrices(); byname={(pk,n):(eid,days) for (pk,n,eid),days in tpw.items()}
rides=[]; prof=[]; comp=[]; bands=[]; used=set()
def add(pk,name,feed,eid,lat,lon,is_open,hist,week):
    rid=pk.lower()+'-'+re.sub(r'[^a-z0-9]','',name.lower())[:16]; assert rid not in used, rid; used.add(rid)
    basis='history' if hist is not None else 'week'; shape=None; src=None
    if hist is not None:
        dates,A=hist; src=f'{dates[0][:4]}–2021, {len(dates)} days'
        for r in stats(A,150): prof.append(dict(key=f"{rid}-history-{r['minute']}",ride_id=rid,source='history',**r))
        if week is not None:
            sl=slice(9*60-M0,19*60-M0,15); old=np.nanmedian(A[:,sl],0); new=np.nanmedian(week[:,sl],0); ok=np.isfinite(old)&np.isfinite(new)
            if ok.sum()>=12 and np.std(new[ok])>0: shape=round(float(np.corrcoef(old[ok],new[ok])[0,1]),2)
    if week is not None:
        for r in stats(week,4): prof.append(dict(key=f"{rid}-week-{r['minute']}",ride_id=rid,source='week',**r))
        if hist is None: src=f'Dec 22–27, 2026, {len(week)} days'
    c,b=components(hist[1] if hist is not None else week)
    for r in c: comp.append(dict(key=f"{rid}-{r['minute']}",ride_id=rid,**r))
    if b: bands.append(dict(ride_id=rid,park=pk,ride=name,source=src,shape_match_last_week=shape,**b))
    rides.append(dict(id=rid,park=pk,ride=name,feed_name=feed,entity_id=eid or '',lat=round(lat,6),lon=round(lon,6),open=is_open,basis=basis,data='Posted waits '+src,shape_match_last_week=shape,has_components=int(bool(c))))
done=set()
for f,(pk,feed,is_open) in TP.items():
    hist=tp_matrix(f); name=SHORT.get(feed,feed); eid=None; week=None
    if (pk,feed) in byname:
        eid,days=byname[(pk,feed)]; ds=sorted(days); week=np.array([days[d] for d in ds]); done.add((pk,feed))
    cname=CLOSED_AT.get(feed,feed); row=co[(co.park==pk)&(co.name==cname)]
    lat,lon=(float(row.lat.iloc[0]),float(row.lon.iloc[0])) if len(row) else (28.3549,-81.5879)
    add(pk,name+('' if is_open else ''),feed,eid,lat,lon,is_open,hist,week if is_open else None)
for (pk,feed,eid),days in sorted(tpw.items()):
    if (pk,feed) in done: continue
    ds=sorted(days); A=np.array([days[d] for d in ds])
    if (np.isfinite(A).sum(1)>=120).sum()<4: continue
    row=co[(co.park==pk)&(co.entity_id==eid)]
    if not len(row): row=co[(co.park==pk)&(co.name==feed)]
    if not len(row): print('no coords',pk,feed); continue
    add(pk,SHORT.get(feed,feed),feed,eid,float(row.lat.iloc[0]),float(row.lon.iloc[0]),1,None,A)
Rd=pd.DataFrame(rides); P=pd.DataFrame(prof); C=pd.DataFrame(comp); B=pd.DataFrame(bands)
for c in ['days_60','lower_60_days','pct_lower_60','pct_higher_60']: P[c]=P[c].astype('Int64')
pd.set_option('display.width',250); pd.set_option('display.max_rows',200)
print(Rd.groupby(['park','basis']).agg(rides=('id','size'),open=('open','sum'),with_components=('has_components','sum')).to_string())
print(Rd[Rd.basis=='history'][['park','ride','open','data','shape_match_last_week']].to_string())
print('rows',len(Rd),len(P),len(C),len(B), 'longest name',Rd.ride.str.len().max(), Rd[Rd.ride.str.len()>26].ride.tolist())
places=co[['entity_id','park','name','entity_type','lat','lon']].copy(); places['lat']=places.lat.round(6); places['lon']=places.lon.round(6); places=places.sort_values(['park','name'])
code=[{'label':'16_wdw_app_data.py','value':open('/home/claude/scripts/16_wdw_app_data.py').read(),'type':'code','lang':'python'}]
src=[{'label':'Inputs','value':'TouringPlans public datasets (posted waits, 2015 to 2021) for 14 rides; ThemeParks.wiki history endpoint for Dec 22 to 27, 2026 for every ride; coordinates from ThemeParks.wiki and, for DINOSAUR, Queue-Times.'}]
def dump(n,df,meta):
    rows=json.loads(df.to_json(orient='records'))
    json.dump({'rows':rows,'meta':meta+code},open(OUT+n+'.json','w'),separators=(',',':'),allow_nan=False); json.dump(rows,open(OUT+n+'.rows.json','w'),separators=(',',':'),allow_nan=False)
    print(n,len(df),os.path.getsize(OUT+n+'.json'))
dump('rides',Rd,src); dump('profile',P,src); dump('components',C,src); dump('bands',B,src); dump('places',places,[{'label':'Source','value':'ThemeParks.wiki API, fetched 2026-12-27'}])
