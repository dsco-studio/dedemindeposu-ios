"""D&S Co. App Store yayin araci. istek.json: {"oyun":"ucteuc|vizir|pati|cayocagi|pirilhali|hepsi","islem":"durum|hazirla|gonder"}
durum   : yalnizca okur.
hazirla : metinler, kategori, ekran goruntuleri, onizleme videosu, uygulama ici urunler, inceleme iletisimi, ucretsiz fiyat, en yeni derleme. INCELEMEYE GONDERMEZ.
gonder  : hazir surumu incelemeye yollar. Yalnizca Serkan o oyun icin acikca 'gonder' dediginde istek.json'a yazilir.
API'nin yapamadiklari (web'den, elle): uygulama kaydi acma, gizlilik (App Privacy) formu. Yas ve icerik beyanlari Serkan'in onayiyla."""
import os,sys,time,json,re,hashlib,glob,jwt,requests
API='https://api.appstoreconnect.apple.com'; J=json.load(open('oyunlar.json')); I=json.load(open('istek.json')); S=requests.Session()
def call(m,p,body=None,params=None,sert=True):
    n=int(time.time()); S.headers['Authorization']='Bearer '+jwt.encode({'iss':os.environ['ISSUER_ID'],'iat':n,'exp':n+1000,'aud':'appstoreconnect-v1'},os.environ['P8'],algorithm='ES256',headers={'kid':os.environ['KEY_ID'],'typ':'JWT'})
    r=S.request(m,p if p.startswith('http') else API+p,json=body,params=params)
    if r.status_code>=300:
        e='; '.join(x.get('detail','') for x in r.json().get('errors',[])) if r.text[:1]=='{' else r.text[:200]; print('  HATA' if sert else '  uyari',m,p.split('?')[0],r.status_code,e[:500])
        if sert: sys.exit(1)
        return None
    return r.json() if r.text else {}
def ref(t,i): return {'data':{'type':t,'id':i}}
def yeni(t,a,rel=None,p='/v1/',sert=True,**ek): return call('POST',p+t,{'data':dict({'type':t,'attributes':a},**({'relationships':rel} if rel else {})),**ek},sert=sert)
def yaz(t,i,a,rel=None,sert=True): return call('PATCH',f'/v1/{t}/{i}',{'data':dict({'type':t,'id':i,'attributes':a},**({'relationships':rel} if rel else {}))},sert=sert)
def yukle(t,dosya,rel,a=None):
    d=open(dosya,'rb').read(); x=yeni(t,dict(fileName=os.path.basename(dosya),fileSize=len(d),**(a or {})),rel)['data']
    for o in x['attributes']['uploadOperations']: requests.request(o['method'],o['url'],headers={h['name']:h['value'] for h in o.get('requestHeaders',[])},data=d[o['offset']:o['offset']+o['length']]).raise_for_status()
    yaz(t,x['id'],{'uploaded':True,'sourceFileChecksum':hashlib.md5(d).hexdigest()})
def app(bid): return next((x for x in call('GET','/v1/apps',params={'filter[bundleId]':bid})['data'] if x['attributes']['bundleId']==bid),None)
BAS={'ad':r'(?:Ad|Name) \(','alt':r'(App Store alt başlığı|Alt başlık|Subtitle|Untertitel)','tan':r'(App Store tanıtım metni|Tanıtım metni|Promotional text|Werbetext)','ank':r'(Anahtar kelimeler|Keywords)','ack':r'(?:Açıklama|Description|Beschreibung)'}
def metin(yol,kod):
    """metinler.md: her dil bolumunden ad / alt baslik / tanitim / anahtar / aciklama"""
    b=re.split(r'\n## ',open(yol).read()); s=next(x for x in b if x.startswith(kod)); r={}
    for k in ('ad','alt','tan','ank'): m=re.search(r'\*\*'+BAS[k]+r'[^*]*\*\*[ ]*(.+)',s); r[k]=re.split(r':\*\*',m.group(0),maxsplit=1)[1].strip()
    r['ack']=re.search(r'\*\*'+BAS['ack']+r':\*\*\s*\n(.*?)(?=\n\*\*|\Z)',s,re.S).group(1).strip()
    for k,l in (('ad',30),('alt',30),('tan',170),('ank',100),('ack',4000)):
        if len(r[k])>l: print('  UZUN',kod,k,len(r[k])); sys.exit(1)
    return r
def durum(o):
    a=app(o['paket'])
    if not a: print('  KAYIT YOK: App Store Connect web sitesinde uygulama kaydi acilmali'); return None
    print('  uygulama',a['id'],a['attributes']['name'],'| ana dil',a['attributes'].get('primaryLocale'))
    for v in call('GET',f"/v1/apps/{a['id']}/appStoreVersions",params={'limit':3})['data']: print('  surum',v['attributes']['versionString'],v['attributes']['appStoreState'])
    for b in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':2})['data']: print('  derleme',b['attributes']['version'],b['attributes']['processingState'],b['attributes']['uploadedDate'])
    beyanlar(a); u=call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':20},sert=False)
    for p in (u or {}).get('data',[]): print('  urun',p['attributes']['productId'],p['attributes']['state'])
    return a
def duzenlenir(a):
    v=next((x for x in call('GET',f"/v1/apps/{a['id']}/appStoreVersions",params={'limit':5})['data'] if x['attributes']['appStoreState'] in ('PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED')),None)
    if not v: print('  duzenlenebilir surum yok'); sys.exit(1)
    return v
def ulkeler():
    """Cay Ocagi'nda acik olan ulkeler (AB/Birlesik Krallik ve Cin kapali: kullanici karari); yeni oyunlar ayni listeyi kullanir."""
    c=app(J['cayocagi']['paket']); v=call('GET',f"/v1/apps/{c['id']}/appAvailabilityV2")['data']['id']; u=f'/v2/appAvailabilities/{v}/territoryAvailabilities?include=territory&limit=200'; r={}
    while u:
        d=call('GET',u)
        for x in d['data']: r[x['relationships']['territory']['data']['id']]=x['attributes']['available']
        u=d.get('links',{}).get('next')
    return r
def beyanlar(a):
    print('  icerik haklari',a['attributes'].get('contentRightsDeclaration'))
    for i in call('GET',f"/v1/apps/{a['id']}/appInfos")['data']:
        y=(call('GET',f"/v1/appInfos/{i['id']}/ageRatingDeclaration",sert=False) or {}).get('data')
        if y: print('  yas beyani',i['attributes'].get('appStoreState'),{k:v for k,v in y['attributes'].items() if v not in (None,False,'NONE')},'bos:',[k for k,v in y['attributes'].items() if v is None])
def yasbak(o):
    """Yalniz okur: yas ve icerik beyani, bos kalan sorular (Apple: 12 Ocak 2027'ye kadar yeni sorular yanitlanmali)."""
    a=app(o['paket']); beyanlar(a) if a else print('  kayit yok')
def hazirla(o):
    a=durum(o)
    if not a: sys.exit(1)
    k='kaynak/'+o['ad']; v=duzenlenir(a); yaz('appStoreVersions',v['id'],{'versionString':o['surum'],'copyright':'2026 D&S Co.','releaseType':'AFTER_APPROVAL'}); T=json.load(open(f"metin/{o['ad']}.json")) if o.get('ilk_json') else {l:metin(k+'/magaza/metinler.md',d['bolum']) for l,d in o['diller'].items()}
    if o.get('ilk_json'):
        import subprocess
        for l,t in T.items():
            for z,m in (('ad',30),('alt',30),('tan',170),('ank',100),('ack',4000)): assert len(t[z])<=m,('UZUN',l,z,len(t[z]))
        os.path.isdir(k) or subprocess.run(['git','clone','-q','--depth','1','-b',o['gorsel'][1],f"https://github.com/dsco-studio/{o['gorsel'][0]}.git",k],check=True)      # magaza/out, magaza/video
    inf=next(x for x in call('GET',f"/v1/apps/{a['id']}/appInfos")['data'] if x['attributes'].get('appStoreState')!='READY_FOR_SALE'); c=o['kategori']; cat=lambda x:ref('appCategories',x)
    yaz('appInfos',inf['id'],{},{'primaryCategory':cat('GAMES'),'primarySubcategoryOne':cat(c[0]),'primarySubcategoryTwo':cat(c[1])}); print('  kategori',c)
    il={x['attributes']['locale']:x['id'] for x in call('GET',f"/v1/appInfos/{inf['id']}/appInfoLocalizations")['data']}; vl={x['attributes']['locale']:x['id'] for x in call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']}
    for l,d in o['diller'].items():
        t=T[l]; q={'name':t['ad'],'subtitle':t['alt'],'privacyPolicyUrl':o['site']+d['gizlilik']}; w={'description':t['ack'],'keywords':t['ank'],'promotionalText':t['tan'],'supportUrl':o['site']+d['destek'],'marketingUrl':o['site']}
        yaz('appInfoLocalizations',il[l],q) if l in il else yeni('appInfoLocalizations',dict(q,locale=l),{'appInfo':ref('appInfos',inf['id'])})
        if l not in vl: vl={x['attributes']['locale']:x['id'] for x in call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']}   # Apple ad eklenince surum dilini kendi aciyor
        if l in vl: yaz('appStoreVersionLocalizations',vl[l],w)
        else: vl[l]=yeni('appStoreVersionLocalizations',dict(w,locale=l),{'appStoreVersion':ref('appStoreVersions',v['id'])})['data']['id']
        for tur,kume,oge,alan,tip,dosyalar in (('gorsel','appScreenshotSets','appScreenshots','screenshotDisplayType','APP_IPHONE_67',sorted(glob.glob(f"{k}/magaza/out/ios69_{d['kisa']}_*.jpg"))),('video','appPreviewSets','appPreviews','previewType','IPHONE_67',glob.glob(f"{k}/magaza/video/{o['ad']}_{d['video']}_appstore.mp4")),('ipad','appScreenshotSets','appScreenshots','screenshotDisplayType','APP_IPAD_PRO_3GEN_129',sorted(glob.glob(f"{k}/magaza/out/ipad_{d['kisa']}_*.jpg")))):
            if not dosyalar: print('  UYARI dosya yok',l,tur); continue
            m={x['attributes'][alan]:x['id'] for x in call('GET',f'/v1/appStoreVersionLocalizations/{vl[l]}/{kume}')['data']}; st=m.get(tip) or yeni(kume,{alan:tip},{'appStoreVersionLocalization':ref('appStoreVersionLocalizations',vl[l])})['data']['id']; var=call('GET',f'/v1/{kume}/{st}/{oge}')['data']
            if len(var)==len(dosyalar) and all(x['attributes']['fileSize']==os.path.getsize(f) for x,f in zip(var,dosyalar)): print('  ayni',l,tur); continue
            for x in var: call('DELETE',f"/v1/{oge}/{x['id']}")
            for f in dosyalar: yukle(oge,f,{kume[:-1]:ref(kume,st)},{'mimeType':'video/mp4','previewFrameTimeCode':'00:00:03:00'} if tur=='video' else None)
            print('  yuklendi',l,tur,len(dosyalar))
    # inceleme iletisimi: yayindaki oyundan kopyalanir (ekrana yazilmaz)
    rd=(call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail",sert=False) or {}).get('data')
    if rd: yaz('appStoreReviewDetails',rd['id'],{'notes':o['not']}); print('  inceleme notu guncel')
    else:
        for e in call('GET',f"/v1/apps/{app(J['cayocagi']['paket'])['id']}/appStoreVersions",params={'limit':5})['data']:
            r=(call('GET',f"/v1/appStoreVersions/{e['id']}/appStoreReviewDetail",sert=False) or {}).get('data')
            if r: x=r['attributes']; yeni('appStoreReviewDetails',{z:x[z] for z in ('contactFirstName','contactLastName','contactPhone','contactEmail')}|{'demoAccountRequired':False,'notes':o['not']},{'appStoreVersion':ref('appStoreVersions',v['id'])}); print('  inceleme iletisimi eklendi'); break
    if not (call('GET',f"/v1/appPriceSchedules/{a['id']}/manualPrices",sert=False) or {}).get('data'):
        pp=next(x for x in call('GET',f"/v1/apps/{a['id']}/appPricePoints",params={'filter[territory]':'USA','limit':200})['data'] if float(x['attributes']['customerPrice'])==0)
        call('POST','/v1/appPriceSchedules',{'data':{'type':'appPriceSchedules','relationships':{'app':ref('apps',a['id']),'baseTerritory':ref('territories','USA'),'manualPrices':{'data':[{'type':'appPrices','id':'${p}'}]}}},'included':[{'type':'appPrices','id':'${p}','attributes':{'startDate':None},'relationships':{'appPricePoint':ref('appPricePoints',pp['id'])}}]},sert=False); print('  fiyat: ucretsiz')
    U=ulkeler(); acik=[k for k,x in U.items() if x]
    if not (call('GET',f"/v1/apps/{a['id']}/appAvailabilityV2",sert=False) or {}).get('data'):
        call('POST','/v2/appAvailabilities',{'data':{'type':'appAvailabilities','attributes':{'availableInNewTerritories':False},'relationships':{'app':ref('apps',a['id']),'territoryAvailabilities':{'data':[{'type':'territoryAvailabilities','id':'${%s}'%k} for k in U]}}},'included':[{'type':'territoryAvailabilities','id':'${%s}'%k,'attributes':{'available':x},'relationships':{'territory':ref('territories',k)}} for k,x in U.items()]},sert=False)
    print('  ulke',len(acik),'acik /',len(U))
    var={x['attributes']['productId'] for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']}
    for u in o['urunler']:
        pid=o['paket']+'.'+u['id']
        if pid in var: continue
        x=yeni('inAppPurchases',{'name':u['tr'][0],'productId':pid,'inAppPurchaseType':u['tip']},{'app':ref('apps',a['id'])},p='/v2/')['data']['id']
        for l in o['diller']: n=u.get(o['diller'][l]['kisa'],u['en']); yeni('inAppPurchaseLocalizations',{'locale':l,'name':n[0],'description':n[1]},{'inAppPurchaseV2':ref('inAppPurchases',x)},sert=False)
        pp=next(y for y in call('GET',f'/v2/inAppPurchases/{x}/pricePoints',params={'filter[territory]':'USA','limit':2000})['data'] if y['attributes']['customerPrice']==u['usd'])
        call('POST','/v1/inAppPurchasePriceSchedules',{'data':{'type':'inAppPurchasePriceSchedules','relationships':{'inAppPurchase':ref('inAppPurchases',x),'baseTerritory':ref('territories','USA'),'manualPrices':{'data':[{'type':'inAppPurchasePrices','id':'${p}'}]}}},'included':[{'type':'inAppPurchasePrices','id':'${p}','attributes':{'startDate':None},'relationships':{'inAppPurchaseV2':ref('inAppPurchases',x),'inAppPurchasePricePoint':ref('inAppPurchasePricePoints',pp['id'])}}]},sert=False); print('  urun acildi',pid,u['usd'])
    for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']:
        i=x['id']
        if not (call('GET',f'/v2/inAppPurchases/{i}/inAppPurchaseAvailability',sert=False) or {}).get('data'): call('POST','/v1/inAppPurchaseAvailabilities',{'data':{'type':'inAppPurchaseAvailabilities','attributes':{'availableInNewTerritories':False},'relationships':{'inAppPurchase':ref('inAppPurchases',i),'availableTerritories':{'data':[{'type':'territories','id':k} for k in acik]}}}},sert=False)
        urun_goruntu(i,k+'/magaza/out/iap.jpg')
        yaz2=call('PATCH',f'/v2/inAppPurchases/{i}',{'data':{'type':'inAppPurchases','id':i,'attributes':{'reviewNote':'Prices on the screenshot come from the editor test store; real prices are loaded from the App Store.'}}},sert=False)
    for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']: print('  urun',x['attributes']['productId'],x['attributes']['state'])
    b=next((x for x in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':10})['data'] if x['attributes']['processingState']=='VALID'),None)
    if b: call('PATCH',f"/v1/appStoreVersions/{v['id']}/relationships/build",ref('builds',b['id'])); print('  derleme baglandi',b['attributes']['version'])
    else: print('  UYARI: gecerli derleme yok')
    print('  HAZIR (incelemeye gonderilmedi)')
def derleme(o):
    """Yalniz son gecerli derlemeyi duzenlenen surume baglar (gorsel/metin deposu gerekmez)."""
    a=app(o['paket']); v=duzenlenir(a)
    for x in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':3})['data']: print('  derleme',x['attributes']['version'],x['attributes']['processingState'],x['attributes']['uploadedDate'])
    b=next((x for x in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':10})['data'] if x['attributes']['processingState']=='VALID'),None)
    if not b: print('  UYARI: gecerli derleme yok'); return
    call('PATCH',f"/v1/appStoreVersions/{v['id']}/relationships/build",ref('builds',b['id'])); print('  derleme baglandi',v['attributes']['versionString'],b['attributes']['version'])
def beyan(o):
    """Yas ve icerik haklari beyani Cay Ocagi ile ayni (Serkan onayladi, 22 Ara 2026 10:56)."""
    inf=lambda x,c:next(i for i in call('GET',f"/v1/apps/{x['id']}/appInfos")['data'] if c(i['attributes'].get('appStoreState')))
    yb=lambda i:call('GET',f"/v1/appInfos/{i['id']}/ageRatingDeclaration")['data']
    c=app(J['cayocagi']['paket']); a=app(o['paket']); k=yb(inf(c,lambda z:z=='READY_FOR_SALE'))['attributes']; h=yb(inf(a,lambda z:z!='READY_FOR_SALE'))
    yaz('ageRatingDeclarations',h['id'],{x:v for x,v in k.items() if v is not None and x in h['attributes'] and x!='ageRatingOverride'}); yaz('apps',a['id'],{'contentRightsDeclaration':c['attributes']['contentRightsDeclaration']}); beyanlar(app(o['paket']))
def kimlik(o):
    """Paket kimligini Apple'a kaydeder (varsa dokunmaz) + bildirim yetenegi. Kayit acmadan once bir kez."""
    b=next((x for x in call('GET','/v1/bundleIds',params={'filter[identifier]':o['paket']})['data'] if x['attributes']['identifier']==o['paket']),None)
    if b: print('  kimlik zaten kayitli')
    else: b=yeni('bundleIds',{'identifier':o['paket'],'name':o['paketAd'],'platform':'IOS'})['data']; print('  kimlik kaydedildi',b['id'])
    if not any(x['attributes']['capabilityType']=='PUSH_NOTIFICATIONS' for x in call('GET',f"/v1/bundleIds/{b['id']}/bundleIdCapabilities")['data']): yeni('bundleIdCapabilities',{'capabilityType':'PUSH_NOTIFICATIONS'},{'bundleId':ref('bundleIds',b['id'])},sert=False); print('  bildirim yetenegi eklendi')
def icloud(o):
    """Paket kimliginde iCloud (anahtar-deger yedegi) yetenegini acar (varsa dokunmaz)."""
    b=next(x for x in call('GET','/v1/bundleIds',params={'filter[identifier]':o['paket']})['data'] if x['attributes']['identifier']==o['paket'])
    y=[x['attributes']['capabilityType'] for x in call('GET',f"/v1/bundleIds/{b['id']}/bundleIdCapabilities")['data']]; print('  yetenekler',y)
    if 'ICLOUD' in y: print('  iCloud zaten acik'); return
    yeni('bundleIdCapabilities',{'capabilityType':'ICLOUD','settings':[{'key':'ICLOUD_VERSION','options':[{'key':'XCODE_6','enabled':True}]}]},{'bundleId':ref('bundleIds',b['id'])}); print('  iCloud acildi')
def oku(o):
    """Yayindaki ve duzenlenen surumun butun magaza metinleri, gorsel/video sayilari, fiyatlar (yalnizca okur)."""
    a=app(o['paket']); print('  ana dil',a['attributes']['primaryLocale'])
    for i in call('GET',f"/v1/apps/{a['id']}/appInfos")['data']:
        print('  BILGI',i['id'],i['attributes'].get('appStoreState')); 
        for x in call('GET',f"/v1/appInfos/{i['id']}/appInfoLocalizations")['data']: y=x['attributes']; print('   ',y['locale'],'|',y['name'],'|',y.get('subtitle'),'|',y.get('privacyPolicyUrl'))
    for v in call('GET',f"/v1/apps/{a['id']}/appStoreVersions",params={'limit':2})['data']:
        print('  SURUM',v['id'],v['attributes']['versionString'],v['attributes']['appStoreState'],v['attributes'].get('releaseType'))
        for x in call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
            y=x['attributes']; print('   DIL',y['locale'],'|',y.get('keywords'),'|',y.get('supportUrl'),'|',y.get('marketingUrl')); print('   YENILIK',repr(y.get('whatsNew'))); print('   TANITIM',repr(y.get('promotionalText'))); print('   ACIKLAMA',repr(y.get('description')))
            for z in call('GET',f"/v1/appStoreVersionLocalizations/{x['id']}/appScreenshotSets",params={'include':'appScreenshots'})['data']: print('   GORSEL',z['attributes']['screenshotDisplayType'],len(z['relationships']['appScreenshots'].get('data',[])))
            for z in call('GET',f"/v1/appStoreVersionLocalizations/{x['id']}/appPreviewSets",params={'include':'appPreviews'})['data']: print('   VIDEO',z['attributes']['previewType'],len(z['relationships']['appPreviews'].get('data',[])))
        break
def fiyat(o):
    """istek: "fiyatlar":{"<urun kimligi>":{"TUR":"99.99"}} -> yalniz o ulkede elle fiyat; ana ulke (USA) fiyati ve digerleri ayni kalir. "fiyatlar" yoksa yalniz okur."""
    a=app(o['paket']); F=I.get('fiyatlar') or {}
    for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']:
        i=x['id']; pid=x['attributes']['productId']; sc=call('GET',f'/v2/inAppPurchases/{i}/iapPriceSchedule',params={'include':'baseTerritory'},sert=False)
        if not sc: continue
        el=[]
        for tur in ('manualPrices','automaticPrices'):
            d=call('GET',f"/v1/inAppPurchasePriceSchedules/{sc['data']['id']}/{tur}",params={'include':'inAppPurchasePricePoint,territory','limit':200,**({'filter[territory]':'TUR,USA'} if tur=='automaticPrices' else {})},sert=False) or {'data':[]}
            pp={y['id']:y for y in d.get('included',[]) if y['type']=='inAppPurchasePricePoints'}
            for y in d['data']:
                t=y['relationships']['territory']['data']['id']; z=pp.get(y['relationships']['inAppPurchasePricePoint']['data']['id']); el.append((tur[:3],t,z and z['attributes']['customerPrice'],y['attributes'].get('startDate'),y['attributes'].get('endDate'),z and z['id']))
        print('  ',pid,[e[:5] for e in el if e[1] in ('TUR','USA') or e[0]=='man'])
        if pid not in F: continue
        man={e[1]:e[5] for e in el if e[0]=='man' and e[4] is None}
        for ulke,tl in F[pid].items():
            y=next((y for y in call('GET',f'/v2/inAppPurchases/{i}/pricePoints',params={'filter[territory]':ulke,'limit':2000})['data'] if float(y['attributes']['customerPrice'])==float(tl)),None)
            if not y: print('   BU FIYAT NOKTASI YOK',ulke,tl); continue
            man[ulke]=y['id']
        if 'USA' not in man: print('   ana ulke fiyati okunamadi, dokunulmadi'); continue
        inc=[{'type':'inAppPurchasePrices','id':'${p%d}'%n,'attributes':{'startDate':None},'relationships':{'inAppPurchasePricePoint':ref('inAppPurchasePricePoints',v),'inAppPurchaseV2':ref('inAppPurchases',i)}} for n,v in enumerate(man.values())]
        call('POST','/v1/inAppPurchasePriceSchedules',{'data':{'type':'inAppPurchasePriceSchedules','relationships':{'inAppPurchase':ref('inAppPurchases',i),'baseTerritory':ref('territories','USA'),'manualPrices':{'data':[{'type':'inAppPurchasePrices','id':q['id']} for q in inc]}}},'included':inc}); print('   yazildi',pid,F[pid])
def guncelle(o):
    """YAYINDAKI oyuna yeni surum hazirlar: metinler (metin/<oyun>.json), gorseller + onizleme (acik depo dali), derleme, kademeli yayin. INCELEMEYE GONDERMEZ."""
    import subprocess
    o=dict(o,**o.get('sonraki',{}))      # ilk surumu incelemede olan oyunlarda bir sonraki surumun ayarlari
    a=app(o['paket']); D=json.load(open(f"metin/{o['ad']}.json")); K=o['kisa']; A=o['adres']; VL=call('GET',f"/v1/apps/{a['id']}/appStoreVersions",params={'limit':5})['data']
    if not any(x['attributes']['appStoreState']=='READY_FOR_SALE' for x in VL): print('  DUR: ilk surum henuz yayinda degil, guncelleme hazirlanmaz'); sys.exit(1)
    v=next((x for x in VL if x['attributes']['appStoreState'] in ('PREPARE_FOR_SUBMISSION','DEVELOPER_REJECTED','REJECTED','METADATA_REJECTED')),None)
    if v: yaz('appStoreVersions',v['id'],{'versionString':o['surum'],'releaseType':'AFTER_APPROVAL','copyright':'2026 D&S Co.'})
    elif any(x['attributes']['appStoreState'] in ('WAITING_FOR_REVIEW','IN_REVIEW','PENDING_DEVELOPER_RELEASE') for x in VL): print('  incelemede bekleyen surum var, dokunulmadi'); sys.exit(1)
    else: v=yeni('appStoreVersions',{'platform':'IOS','versionString':o['surum'],'releaseType':'AFTER_APPROVAL','copyright':'2026 D&S Co.'},{'app':ref('apps',a['id'])})['data']; print('  surum acildi',o['surum'])
    inf=next(x for x in call('GET',f"/v1/apps/{a['id']}/appInfos")['data'] if x['attributes'].get('appStoreState')!='READY_FOR_SALE')
    il={x['attributes']['locale']:x['id'] for x in call('GET',f"/v1/appInfos/{inf['id']}/appInfoLocalizations")['data']}
    for l,t in D.items():
        tr='_tr' if l=='tr' else ''; q={'name':t['ad'],'subtitle':t['alt'],'privacyPolicyUrl':A.get('gizlilik'+tr) or A['gizlilik']}
        yaz('appInfoLocalizations',il[l],q) if l in il else yeni('appInfoLocalizations',dict(q,locale=l),{'appInfo':ref('appInfos',inf['id'])}); print('  ad',l,t['ad'],'|',t['alt'])
    vl={x['attributes']['locale']:x['id'] for x in call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']}
    for l,t in D.items():
        tr='_tr' if l=='tr' else ''; w={'description':t['ack'],'keywords':t['ank'],'promotionalText':t['tan'],'whatsNew':t['yeni'],'supportUrl':A.get('destek'+tr) or A['destek'],'marketingUrl':A['site']}
        if l in vl: yaz('appStoreVersionLocalizations',vl[l],w)
        else: vl[l]=yeni('appStoreVersionLocalizations',dict(w,locale=l),{'appStoreVersion':ref('appStoreVersions',v['id'])})['data']['id']
    print('  metinler yazildi',len(D)); gv=subprocess.run(['git','clone','-q','--depth','1','-b',o['gorsel'][1],f"https://github.com/dsco-studio/{o['gorsel'][0]}.git",'gorsel'],env=dict(os.environ,GIT_TERMINAL_PROMPT='0')).returncode==0
    if not gv:      # depo gizliyse (28 Ara 2026'dan beri is yokken gizli): Apple yeni surume onceki surumun gorsellerini kendisi kopyalar; eksik dil varsa dur
        n={l:sum(len(call('GET',f"/v1/appScreenshotSets/{x['id']}/appScreenshots")['data']) for x in call('GET',f'/v1/appStoreVersionLocalizations/{vl[l]}/appScreenshotSets')['data']) for l in D if l in K}; print('  gorsel dali okunamadi (depo gizli), onceki gorseller kaliyor:',n)
        if not all(n.values()): print('  DUR: gorselsiz dil var'); sys.exit(1)
    for l in (D if gv else []):
        if l not in K: print('  gorselsiz dil (ana dilin gorselleri gorunur)',l); continue      # 31 Ara 2026: yalniz metni cevrilen diller
        k=K[l]; S_={x['attributes']['screenshotDisplayType']:x['id'] for x in call('GET',f'/v1/appStoreVersionLocalizations/{vl[l]}/appScreenshotSets')['data']}; P_={x['attributes']['previewType']:x['id'] for x in call('GET',f'/v1/appStoreVersionLocalizations/{vl[l]}/appPreviewSets')['data']}
        for kume,oge,alan,tip,dosyalar,m in (('appScreenshotSets','appScreenshots','screenshotDisplayType','APP_IPHONE_67',sorted(glob.glob(f'gorsel/ios69_{k}_*.jpg')),S_),('appScreenshotSets','appScreenshots','screenshotDisplayType','APP_IPAD_PRO_3GEN_129',sorted(glob.glob(f'gorsel/ipad_{k}_*.jpg')),S_),('appPreviewSets','appPreviews','previewType','IPHONE_67',glob.glob(f'gorsel/onizleme_{k}.mp4') or glob.glob('gorsel/onizleme_en.mp4'),P_)):
            if not dosyalar: continue
            st=m.get(tip) or yeni(kume,{alan:tip},{'appStoreVersionLocalization':ref('appStoreVersionLocalizations',vl[l])})['data']['id']; var=call('GET',f'/v1/{kume}/{st}/{oge}')['data']
            if len(var)==len(dosyalar) and all(x['attributes']['fileSize']==os.path.getsize(f) for x,f in zip(var,dosyalar)): print('  ayni',l,tip); continue
            for x in var: call('DELETE',f"/v1/{oge}/{x['id']}")
            for f in dosyalar: yukle(oge,f,{kume[:-1]:ref(kume,st)},{'mimeType':'video/mp4','previewFrameTimeCode':'00:00:04:00'} if oge=='appPreviews' else None)
            print('  yuklendi',l,tip,len(dosyalar))
        # eski boy (6.1) kumeleri kaldir: yoksa o telefonlarda eski gorseller gorunur
        for tip,i in S_.items():
            if tip.startswith('APP_IPHONE') and tip!='APP_IPHONE_67': call('DELETE',f'/v1/appScreenshotSets/{i}'); print('  eski gorsel kumesi silindi',l,tip)
        for tip,i in P_.items():
            if tip.startswith('IPHONE') and tip!='IPHONE_67' and glob.glob('gorsel/onizleme_*.mp4'): call('DELETE',f'/v1/appPreviewSets/{i}'); print('  eski onizleme kumesi silindi',l,tip)
    b=next((x for x in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':10})['data'] if x['attributes']['processingState']=='VALID'),None)
    if int(b['attributes']['version'])<o['enaz_derleme']: print('  DUR: derleme eski',b['attributes']['version']); sys.exit(1)
    call('PATCH',f"/v1/appStoreVersions/{v['id']}/relationships/build",ref('builds',b['id'])); print('  derleme baglandi',b['attributes']['version'])
    if not (call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreVersionPhasedRelease",sert=False) or {}).get('data'): yeni('appStoreVersionPhasedReleases',{'phasedReleaseState':'INACTIVE'},{'appStoreVersion':ref('appStoreVersions',v['id'])}); print('  kademeli yayin acik (7 gun)')
    v['attributes']['versionString']=o['surum']; not_yaz(o,v); print('  HAZIR (incelemeye gonderilmedi)')
def not_yaz(o,v):
    """metin/not/<oyun>_<surum>.txt varsa o surumun inceleme notuna yazar (baska surume asla yazmaz)."""
    s=v['attributes']['versionString']; f=f"metin/not/{o['ad']}_{s}.txt"; rd=(call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail",sert=False) or {}).get('data')
    if not rd: print('  inceleme iletisimi YOK'); return
    n=(rd['attributes'].get('notes') or '').strip(); t=open(f,encoding='utf-8').read().strip() if os.path.exists(f) else None
    if t and t!=n: assert len(t)<=4000; q=call('PATCH',f"/v1/appStoreReviewDetails/{rd['id']}",{'data':{'type':'appStoreReviewDetails','id':rd['id'],'attributes':{'notes':t}}},sert=False); print('  inceleme notu yazildi' if q else '  NOT YAZILAMADI (surum kilitli)'); n=t if q else n
    print('  surum',s,v['attributes']['appStoreState'],'| not',len(n),'| dosyayla ayni' if t and n==t else '| dosya yok ya da farkli')
def notu(o):
    """En yeni (yayinda olmayan) surumun inceleme notunu denetler / dosyasindaki notu yazar."""
    v=next((x for x in call('GET',f"/v1/apps/{app(o['paket'])['id']}/appStoreVersions",params={'limit':5})['data'] if x['attributes']['appStoreState']!='READY_FOR_SALE'),None)
    if v: not_yaz(o,v)
    else: print('  yayinda olmayan surum yok')
def onizdurum(o):
    """Yuklenen gorsel/video isleme durumu."""
    a=app(o['paket']); v=duzenlenir(a)
    for x in call('GET',f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")['data']:
        r=[]
        for y in call('GET',f"/v1/appStoreVersionLocalizations/{x['id']}/appScreenshotSets")['data']: z=call('GET',f"/v1/appScreenshotSets/{y['id']}/appScreenshots")['data']; r.append((y['attributes']['screenshotDisplayType'],[q['attributes']['assetDeliveryState']['state'][:4] for q in z]))
        for y in call('GET',f"/v1/appStoreVersionLocalizations/{x['id']}/appPreviewSets")['data']: z=call('GET',f"/v1/appPreviewSets/{y['id']}/appPreviews")['data']; r.append((y['attributes']['previewType'],[(q['attributes'].get('assetDeliveryState') or {}).get('state') for q in z]))
        print('  ',x['attributes']['locale'],r)
def geri(o):
    """Bekleyen gonderimi incelemeden geri ceker."""
    a=app(o['paket'])
    for x in call('GET','/v1/reviewSubmissions',params={'filter[app]':a['id'],'filter[platform]':'IOS'})['data']:
        st=x['attributes']['state']; print('  gonderim',x['id'],st)
        if st in ('WAITING_FOR_REVIEW','UNRESOLVED_ISSUES'): yaz('reviewSubmissions',x['id'],{'canceled':True}); print('  geri cekildi')
def aday(o):
    """App Store one cikarma basvurusu (metin/aday/<oyun>.json): taslagi acar ya da var olan taslagi gunceller. Yalniz istek.json'da "aday_gonder":true ise Apple editorlerine GONDERIR (Serkan'in onayi gerekir; 31 Ara 2026 12:36'da butun oyunlar icin verdi)."""
    f=f"metin/aday/{o['ad']}.json"
    if not os.path.exists(f): print('  basvuru metni yok'); return
    a=app(o['paket']); t=json.load(open(f,encoding='utf-8')); assert len(t['name'])<=60 and len(t['description'])<=1000 and len(t['notes'])<=500 and len(t['uris'])<=5,(len(t['name']),len(t['description']),len(t['notes']))
    var=[]
    for st in ('DRAFT','SUBMITTED'):
        for x in (call('GET','/v1/nominations',params={'filter[state]':st,'filter[relatedApps]':a['id'],'limit':50},sert=False) or {}).get('data',[]): var.append((st,x)); print('  var',st,x['id'],x['attributes'].get('name'),x['attributes'].get('publishStartDate'))
    if any(st=='SUBMITTED' and x['attributes'].get('name')==t['name'] for st,x in var): print('  ZATEN GONDERILMIS, dokunulmadi'); return
    at={'name':t['name'],'type':t['type'],'description':t['description'],'publishStartDate':t['start'],'deviceFamilies':t.get('devices',['IPHONE','IPAD']),'locales':t['locales'],'hasInAppEvents':False,'launchInSelectMarketsFirst':False,'preOrderEnabled':False,'notes':t['notes'],'supplementalMaterialsUris':t['uris']}
    if t.get('end'): at['publishEndDate']=t['end']
    T=[x for st,x in var if st=='DRAFT']; x=next((x for x in T if x['attributes'].get('name')==t['name']),None) or (T[0] if T and t.get('eski_taslak') else None)
    if x: yaz('nominations',x['id'],dict(at,submitted=False)); n=x['id']; print('  taslak guncellendi',n)
    else: n=yeni('nominations',dict(at,submitted=False),{'relatedApps':{'data':[{'type':'apps','id':a['id']}]}})['data']['id']; print('  taslak acildi',n)
    if I.get('aday_gonder'): yaz('nominations',n,dict(at,submitted=True)); print('  APPLE EDITORLERINE GONDERILDI')
    d=call('GET',f'/v1/nominations/{n}')['data']['attributes']; print('  SONUC',d.get('state'),'|',d.get('name'),'|',d.get('type'),d.get('publishStartDate'),d.get('publishEndDate'),'| gonderim',d.get('submittedDate'),'|',d.get('deviceFamilies'),d.get('locales'),len(d.get('supplementalMaterialsUris') or []),'baglanti')
def ulkekapat(o):
    """istek: "ulkeler":["RUS",...] ya da "TUR_HARIC" / "CAY_GIBI", "acik":false -> yalniz bu ulkelerde satisi kapatir/acar; digerlerine dokunmaz."""
    a=app(o['paket']); v=call('GET',f"/v1/apps/{a['id']}/appAvailabilityV2")['data']['id']; u=f'/v2/appAvailabilities/{v}/territoryAvailabilities?include=territory&limit=200'; T={}
    while u:
        d=call('GET',u)
        for x in d['data']: T[x['relationships']['territory']['data']['id']]=(x['id'],x['attributes']['available'])
        u=d.get('links',{}).get('next')
    print('  once acik',sum(x[1] for x in T.values()),'/',len(T))
    U=I['ulkeler']
    if U=='TUR_HARIC': U=sorted(k for k,x in T.items() if k!='TUR' and x[1]!=bool(I.get('acik')))      # Turkiye disindaki hepsi
    elif U=='CAY_GIBI': acikL=ulkeler(); U=sorted(k for k,x in T.items() if x[1]!=bool(acikL.get(k)) and bool(acikL.get(k))==bool(I.get('acik')))   # Cay Ocagi'ndaki listeye getir
    print('  islenecek',len(U))
    for k in U:
        i,ac=T[k]
        if ac==bool(I.get('acik')): print('  ',k,'zaten','acik' if ac else 'kapali'); continue
        q=call('PATCH',f'/v1/territoryAvailabilities/{i}',{'data':{'type':'territoryAvailabilities','id':i,'attributes':{'available':bool(I.get('acik'))}}},sert=False); print('  ',k,'->',q and q['data']['attributes']['available'])
def urunleri_ekle(a,r):
    """Ilk surumle birlikte incelenecek urunler: her urunun taslak 'surum' kaydi ayni gonderime eklenir (App Store Connect API 4.4.1)."""
    for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']:
        st=x['attributes']['state']
        if st!='READY_TO_SUBMIT': print('  urun atlandi',x['attributes']['productId'],st); continue
        V=(call('GET',f"/v2/inAppPurchases/{x['id']}/versions",sert=False) or {}).get('data') or []; print('  urun',x['attributes']['productId'],[(v['id'][:8],v['attributes'].get('version'),v['attributes'].get('state')) for v in V])
        v=next((v for v in V if v['attributes'].get('state') in ('PREPARE_FOR_SUBMISSION','READY_TO_SUBMIT')),None)
        if v: q=yeni('reviewSubmissionItems',{},{'reviewSubmission':ref('reviewSubmissions',r),'inAppPurchaseVersion':ref('inAppPurchaseVersions',v['id'])},sert=False); print('    eklendi' if q else '    EKLENEMEDI')
def ogeler(r):
    d=call('GET',f'/v1/reviewSubmissions/{r}/items',params={'limit':50})['data']; print('  gonderimdeki oge',len(d)); 
    for x in d: print('   ',x['attributes'].get('state'),[k for k,z in x.get('relationships',{}).items() if (z or {}).get('data')])
    return d
def taslak(o):
    """Gonderim taslagi: surum + urunler eklenir, INCELEMEYE YOLLANMAZ."""
    a=app(o['paket']); v=duzenlenir(a)
    ac=call('GET','/v1/reviewSubmissions',params={'filter[app]':a['id'],'filter[platform]':'IOS','filter[state]':'READY_FOR_REVIEW'})['data']
    r=ac[0]['id'] if ac else yeni('reviewSubmissions',{'platform':'IOS'},{'app':ref('apps',a['id'])})['data']['id']; print('  gonderim',r)
    var=call('GET',f'/v1/reviewSubmissions/{r}/items',params={'limit':50})['data']; print('  mevcut oge',len(var))
    if not var: q=yeni('reviewSubmissionItems',{},{'reviewSubmission':ref('reviewSubmissions',r),'appStoreVersion':ref('appStoreVersions',v['id'])},sert=False); print('  surum eklendi' if q else '  SURUM EKLENEMEDI')
    urunleri_ekle(a,r); ogeler(r)
def gonder(o):
    """Surum + (ilk kez) uygulama ici urunler ayni gonderime eklenir, sonra incelemeye yollanir."""
    a=app(o['paket']); hz=next((x for x in call('GET',f"/v1/apps/{a['id']}/appStoreVersions",params={'limit':5})['data'] if x['attributes']['appStoreState']=='READY_FOR_REVIEW'),None); v=hz or duzenlenir(a)   # hz: 'taslak' ile gonderime eklenmis surum
    bd=(call('GET',f"/v1/appStoreVersions/{v['id']}/build",sert=False) or {}).get('data'); no=bd and bd['attributes']['version']; print('  bagli derleme',no)
    if o.get('sonraki',{}).get('surum')==v['attributes']['versionString']: o=dict(o,**o['sonraki'])
    if int(no or 0)<int(o.get('enaz_derleme',0)): print('  DUR: derleme eski, en az',o['enaz_derleme']); sys.exit(1)
    ac=[x for x in call('GET','/v1/reviewSubmissions',params={'filter[app]':a['id'],'filter[platform]':'IOS','filter[state]':'READY_FOR_REVIEW'})['data']]
    r=ac[0]['id'] if ac else yeni('reviewSubmissions',{'platform':'IOS'},{'app':ref('apps',a['id'])})['data']['id']; print('  gonderim',r)
    var=call('GET',f'/v1/reviewSubmissions/{r}/items',params={'limit':50})['data']; print('  mevcut oge',len(var))
    if not var: yeni('reviewSubmissionItems',{},{'reviewSubmission':ref('reviewSubmissions',r),'appStoreVersion':ref('appStoreVersions',v['id'])}); print('  surum eklendi')
    if I.get('yalniz_ekle'): return
    yaz('reviewSubmissions',r,{'submitted':True}); print('  INCELEMEYE GONDERILDI')
def tf(o):
    """TestFlight: ic test gruplari ve son derlemenin durumu (yalniz okur)."""
    a=app(o['paket'])
    for g in call('GET',f"/v1/apps/{a['id']}/betaGroups",params={'limit':20})['data']:
        t=g['attributes']; n=len(call('GET',f"/v1/betaGroups/{g['id']}/betaTesters",params={'limit':50})['data']); print('  grup',t['name'],'ic' if t['isInternalGroup'] else 'dis','tum derlemeler' if t.get('hasAccessToAllBuilds') else 'secilen derlemeler','kisi',n)
    for b in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':2})['data']:
        d=call('GET',f"/v1/builds/{b['id']}/buildBetaDetail")['data']['attributes']; print('  derleme',b['attributes']['version'],b['attributes']['processingState'],'ic:',d.get('internalBuildState'),'dis:',d.get('externalBuildState'))
def tfgrup(o):
    """TestFlight ic test grubu "Ben" (tum derlemeler) yoksa acar, Lokum'daki "Ben" grubunun kisisini ekler. E-posta yazdirilmaz."""
    a=app(o['paket']); G=lambda x:next((g for g in call('GET',f"/v1/apps/{x['id']}/betaGroups",params={'limit':20})['data'] if g['attributes']['isInternalGroup']),None)
    g=G(a) or yeni('betaGroups',{'name':'Ben','isInternalGroup':True,'hasAccessToAllBuilds':True},{'app':ref('apps',a['id'])})['data']; print('  grup',g['id'],g['attributes']['name'],'tum derlemeler' if g['attributes'].get('hasAccessToAllBuilds') else 'secilen')
    K=[t['attributes'] for t in call('GET',f"/v1/betaGroups/{G(app(J['lokum']['paket']))['id']}/betaTesters",params={'limit':50})['data']]; V=[t['attributes'].get('email') for t in call('GET',f"/v1/betaGroups/{g['id']}/betaTesters",params={'limit':50})['data']]
    for t in K:
        if t.get('email') and t['email'] not in V: q=call('POST','/v1/betaTesters',{'data':{'type':'betaTesters','attributes':{z:t[z] for z in ('email','firstName','lastName') if t.get(z)},'relationships':{'betaGroups':{'data':[ref('betaGroups',g['id'])['data']]}}}},sert=False); print('  kisi eklendi' if q else '  KISI EKLENEMEDI')
    print('  kisi',len(call('GET',f"/v1/betaGroups/{g['id']}/betaTesters",params={'limit':50})['data']))
def urun_goruntu(i,dosya):
    """Urunun inceleme goruntusu: yoksa ya da Apple reddettiyse (FAILED, or. IMAGE_INCORRECT_DIMENSIONS) yukler. Boy bir iPhone ekran boyu olmali (1170x2532)."""
    s=(call('GET',f'/v2/inAppPurchases/{i}/appStoreReviewScreenshot',sert=False) or {}).get('data')
    if s and ((s['attributes'].get('assetDeliveryState') or {}).get('state')=='FAILED'): call('DELETE',f"/v1/inAppPurchaseAppStoreReviewScreenshots/{s['id']}",sert=False); s=None
    if not s: yukle('inAppPurchaseAppStoreReviewScreenshots',dosya,{'inAppPurchaseV2':ref('inAppPurchases',i)}); print('    inceleme goruntusu yuklendi',i)
def urungorsel(o):
    """Yalniz urunlerin inceleme goruntusunu onarir, sonra urunleri okur."""
    import subprocess
    a=app(o['paket']); k='kaynak/'+o['ad']; os.path.isdir(k) or subprocess.run(['git','clone','-q','--depth','1','-b',o['gorsel'][1],f"https://github.com/dsco-studio/{o['gorsel'][0]}.git",k],check=True)
    for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']: urun_goruntu(x['id'],k+'/magaza/out/iap.jpg')
    time.sleep(60); urunbak(o)
def urunbak(o):
    """Uygulama ici urunlerin eksigi: dil, fiyat, ulke, inceleme goruntusu (yalnizca okur)."""
    a=app(o['paket'])
    for x in call('GET',f"/v1/apps/{a['id']}/inAppPurchasesV2",params={'limit':50})['data']:
        i=x['id']; y=x['attributes']; print('  URUN',y['productId'],y['state'],y.get('inAppPurchaseType'),'| ad',y.get('name'),'| not',bool(y.get('reviewNote')),'| aile',y.get('familySharable'))
        L=(call('GET',f'/v2/inAppPurchases/{i}/inAppPurchaseLocalizations',params={'limit':50},sert=False) or {}).get('data') or []; print('    diller',[(z['attributes']['locale'],z['attributes'].get('state'),z['attributes'].get('name')) for z in L])
        s=(call('GET',f'/v2/inAppPurchases/{i}/appStoreReviewScreenshot',sert=False) or {}).get('data'); print('    goruntu',s and (s['attributes'].get('assetDeliveryState'),s['attributes'].get('fileName')))
        f=(call('GET',f'/v2/inAppPurchases/{i}/iapPriceSchedule',sert=False) or {}).get('data'); print('    fiyat',f and f['id'], f and len((call('GET',f"/v1/inAppPurchasePriceSchedules/{f['id']}/manualPrices",sert=False) or {}).get('data') or []))
        u=(call('GET',f'/v2/inAppPurchases/{i}/inAppPurchaseAvailability',sert=False) or {}).get('data'); print('    ulke',u and (u['attributes'], len((call('GET',f"/v1/inAppPurchaseAvailabilities/{u['id']}/availableTerritories",params={'limit':200},sert=False) or {}).get('data') or [])))
def anadil(o):
    """Ana dil = magazada cevirisi olmayan ulkelerde (or. Hollanda, Japonya) gorunen dil. istek "anadil":"en-US" varsa degistirir (Serkan'in onayi sart), yoksa yalniz okur. Geri almak: "anadil":"tr"."""
    a=app(o['paket']); h=I.get('anadil'); print('  ana dil',a['attributes']['primaryLocale'],'| istenen',h or '(yalniz okuma)'); tam=True
    for i in call('GET',f"/v1/apps/{a['id']}/appInfos")['data']:
        L=[x['attributes']['locale'] for x in call('GET',f"/v1/appInfos/{i['id']}/appInfoLocalizations")['data']]; print('  bilgi',i['attributes'].get('appStoreState'),sorted(L)); tam&=(h or 'en-US') in L
    print('  dil butun kayitlarda var' if tam else '  DIL EKSIK')
    if h and tam and a['attributes']['primaryLocale']!=h: yaz('apps',a['id'],{'primaryLocale':h}); print('  yeni ana dil',app(o['paket'])['attributes']['primaryLocale'])
def tfolcu(o):
    """TestFlight kullanimi: son derlemelerin yukleme / oturum / cokme sayilari (yalniz okur, kisi bilgisi yazdirmaz)."""
    a=app(o['paket'])
    for b in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':3})['data']:
        r=call('GET',f"/v1/builds/{b['id']}/metrics/betaBuildUsages",sert=False) or {}
        print('  derleme',b['attributes']['version'],[p['values'] for d in r.get('data',[]) for p in d.get('dataPoints',[])])
    c=call('GET',f"/v1/apps/{a['id']}/betaFeedbackCrashSubmissions",params={'limit':5},sert=False) or {}; print('  cokme bildirimi',len(c.get('data',[])),[ (x['attributes'].get('createdDate'),x['attributes'].get('deviceModel'),x['attributes'].get('osVersion')) for x in c.get('data',[])])
    c=call('GET',f"/v1/apps/{a['id']}/betaFeedbackScreenshotSubmissions",params={'limit':5},sert=False) or {}; print('  ekran geri bildirimi',len(c.get('data',[])),[(x['attributes'].get('createdDate'),x['attributes'].get('comment')) for x in c.get('data',[])])
def yorum(o):
    """Magazadaki yazili yorumlar (herkese acik bilgi, yalniz okur)."""
    a=app(o['paket'])
    if not a: return
    r=call('GET',f"/v1/apps/{a['id']}/customerReviews",params={'limit':20,'sort':'-createdDate'},sert=False) or {}; print('  yorum',len(r.get('data',[])))
    for x in r.get('data',[]): t=x['attributes']; print('   ',t.get('createdDate','')[:10],t.get('territory'),t.get('rating'),'|',t.get('title'),'|',(t.get('body') or '').replace('\n',' ')[:400])
def cokme(o):
    """Apple'in topladigi cokme/donma imzalari (son 4 derleme) ve TestFlight cokme bildirimleri (yalniz okur; magaza verisi azsa Apple bos dondurur)."""
    a=app(o['paket'])
    if not a: return
    for b in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':4})['data']:
        r=call('GET',f"/v1/builds/{b['id']}/diagnosticSignatures",params={'limit':20},sert=False) or {}; print('  derleme',b['attributes']['version'],'imza',len(r.get('data',[])))
        for x in r.get('data',[]): t=x['attributes']; print('    ',t.get('diagnosticType'),t.get('weight'),(t.get('signature') or '')[:200])
    for yol in ('betaFeedbackCrashSubmissions','betaFeedbackScreenshotSubmissions'):
        r=call('GET',f"/v1/apps/{a['id']}/{yol}",params={'limit':20},sert=False) or {}; print('  ',yol,len(r.get('data',[])))
        for x in r.get('data',[]): t=x['attributes']; print('    ',(t.get('createdDate') or '')[:16],t.get('deviceModel'),t.get('osVersion'),(t.get('comment') or '')[:200].replace('\n',' '))
def surumler(o):
    """Yalniz surum durumlari (hizli)."""
    a=app(o['paket'])
    for v in (call('GET',f"/v1/apps/{a['id']}/appStoreVersions",params={'limit':3})['data'] if a else []): print('  surum',v['attributes']['versionString'],v['attributes']['appStoreState'])
def rapbak(o):
    """yalnizca okur: anahtar indirme/satis raporlarini okuyabiliyor mu (rakam yazdirmaz)"""
    a=app(o['paket']); r=call('GET',f"/v1/apps/{a['id']}/analyticsReportRequests",sert=False)
    print('  analiz raporu izni', 'var' if r is not None else 'yok','| acik istek',len((r or {}).get('data',[])))
    call('GET','/v1/salesReports',params={'filter[frequency]':'DAILY','filter[reportType]':'SALES','filter[reportSubType]':'SUMMARY'},sert=False)
def _kutu():
    """istek ve cevap sifresi: kayit herkese acik oldugundan satici no ve rakamlar acik yazilmaz"""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey as OZ,X25519PublicKey as AC
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    import zlib
    oz=OZ.from_private_bytes(hashlib.sha256(b'dsco-istek'+os.environ['P8'].encode()).digest()); tur=lambda s: HKDF(algorithm=hashes.SHA256(),length=32,salt=None,info=b'dsco-rapor').derive(s)
    def coz(h): r=bytes.fromhex(h); return json.loads(zlib.decompress(AESGCM(tur(oz.exchange(AC.from_public_bytes(r[:32])))).decrypt(r[32:44],r[44:],None)))
    def muhurle(acik,d):
        e=OZ.generate(); n=os.urandom(12); return (e.public_key().public_bytes_raw()+n+AESGCM(tur(e.exchange(AC.from_public_bytes(bytes.fromhex(acik))))).encrypt(n,zlib.compress(json.dumps(d).encode(),9),None)).hex()
    return oz.public_key().public_bytes_raw().hex(),coz,muhurle
def satisanahtar(o): print('  ARAC ACIK ANAHTAR',_kutu()[0])
def satis(o):
    """gunluk satis raporlari (yalniz okur); cevap yalniz sifreli basilir"""
    import gzip,datetime as D
    _,coz,muhurle=_kutu(); q=coz(I['gizli']); g=D.date.fromisoformat(q['bas']); son=D.date.fromisoformat(q['son']); c={'son':q['son'],'gunler':[]}
    while g<=son:
        call('GET','/v1/apps',params={'limit':1})      # taze anahtar basligi
        r=S.get(API+'/v1/salesReports',params={'filter[frequency]':'DAILY','filter[reportType]':'SALES','filter[reportSubType]':'SUMMARY','filter[vendorNumber]':q['no'],'filter[reportDate]':str(g)},headers={'Accept':'application/a-gzip, application/json'})
        t={'gun':str(g),'durum':r.status_code}
        if r.status_code==200:
            b=r.content; b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b; s=[x.split('\t') for x in b.decode('utf-8').splitlines() if x.strip()]; t['satir']=[dict(zip(s[0],x)) for x in s[1:]]
        else: t['hata']=r.text[:600]
        c['gunler'].append(t); g+=D.timedelta(1)
    h=muhurle(I['acik_anahtar'],c); print('  gun',len(c['gunler']),'okunan',sum(t['durum']==200 for t in c['gunler']))
    for i in range(0,len(h),2000): print('SIFRELI '+h[i:i+2000])
def derlemebak(o):
    """Derlemelerin suresi, bagli surumu ve gonderimlerin durumu (yalniz okur)."""
    a=app(o['paket'])
    for b in call('GET','/v1/builds',params={'filter[app]':a['id'],'sort':'-uploadedDate','limit':4})['data']:
        t=b['attributes']; v=(call('GET',f"/v1/builds/{b['id']}/appStoreVersion",sert=False) or {}).get('data'); w=(call('GET',f"/v1/builds/{b['id']}/preReleaseVersion",sert=False) or {}).get('data')
        print('  derleme',t['version'],'surum',w and w['attributes']['version'],t['processingState'],'expired',t.get('expired'),t.get('expirationDate'),'yukleme',t.get('uploadedDate'),'| magaza surumu',v and (v['attributes']['versionString'],v['attributes']['appStoreState']))
    for r in call('GET','/v1/reviewSubmissions',params={'filter[app]':a['id'],'limit':5})['data']:
        print('  gonderim',r['id'],r['attributes']); g=call('GET',f"/v1/reviewSubmissions/{r['id']}/items",params={'limit':20},sert=False) or {}
        print('    ogeler',[x['attributes'] for x in g.get('data',[])])
def _ozelsayfa(a):
    return [(x,call('GET',f"/v1/appCustomProductPages/{x['id']}/appCustomProductPageVersions",params={'limit':10})['data']) for x in (call('GET',f"/v1/apps/{a['id']}/appCustomProductPages",params={'limit':50}) or {}).get('data',[])]
def ozeldurum(o):
    """Ozel urun sayfalari (reklam sayfalari): durum, diller, gorsel sayilari, arama kelimeleri (yalniz okur)."""
    a=app(o['paket']); L=_ozelsayfa(a); print('  ozel sayfa',len(L),'| ana dil',a['attributes']['primaryLocale'])
    for x,V in L:
        print('  SAYFA',x['id'],x['attributes'].get('name'),'gorunur',x['attributes'].get('visible'),x['attributes'].get('url'))
        for v in V:
            print('    surum',v['id'],v['attributes'].get('version'),v['attributes'].get('state'))
            for l in call('GET',f"/v1/appCustomProductPageVersions/{v['id']}/appCustomProductPageLocalizations",params={'limit':20})['data']:
                g=[(z['attributes']['screenshotDisplayType'],[(q['attributes'].get('assetDeliveryState') or {}).get('state') for q in call('GET',f"/v1/appScreenshotSets/{z['id']}/appScreenshots")['data']]) for z in call('GET',f"/v1/appCustomProductPageLocalizations/{l['id']}/appScreenshotSets")['data']]
                k=(call('GET',f"/v1/appCustomProductPageLocalizations/{l['id']}/searchKeywords",params={'limit':50},sert=False) or {}).get('data'); print('      ',l['attributes']['locale'],repr(l['attributes'].get('promotionalText')),g,'| arama',k and [q['id'] for q in k])
    for l in ('tr','en-GB'):
        k=call('GET',f"/v1/apps/{a['id']}/searchKeywords",params={'filter[locale]':l,'filter[platform]':'IOS','limit':200},sert=False); print('  uygulama kelimeleri',l,k and [(q['id'],q.get('attributes')) for q in k['data']])
def ozel(o):
    """Ozel urun sayfalarini kurar/gunceller: istek.dal (bu acik depoda) icindeki ozel.json + gorseller. INCELEMEYE GONDERMEZ."""
    import subprocess
    a=app(o['paket']); subprocess.run(['git','clone','-q','--depth','1','-b',I['dal'],'https://github.com/dsco-studio/dedemindeposu-ios.git','ozel_gorsel'],check=True); P=json.load(open('ozel_gorsel/ozel.json',encoding='utf-8')); L=_ozelsayfa(a)
    for s in P['sayfalar']:
        x=next((q for q in L if q[0]['attributes'].get('name')==s['ad']),None)
        for l,d in s['diller'].items(): assert len(d['tan'])<=170,('UZUN',l,len(d['tan']))
        if not x:
            D=s['diller']; y=call('POST','/v1/appCustomProductPages',{'data':{'type':'appCustomProductPages','attributes':{'name':s['ad']},'relationships':{'app':ref('apps',a['id']),'appCustomProductPageVersions':{'data':[{'type':'appCustomProductPageVersions','id':'${surum}'}]}}},'included':[{'type':'appCustomProductPageVersions','id':'${surum}','relationships':{'appCustomProductPageLocalizations':{'data':[{'type':'appCustomProductPageLocalizations','id':'${%s}'%l} for l in D]}}}]+[{'type':'appCustomProductPageLocalizations','id':'${%s}'%l,'attributes':{'locale':l,'promotionalText':d['tan']}} for l,d in D.items()]})['data']; print('  sayfa acildi',s['ad'],y['id']); x=(y,call('GET',f"/v1/appCustomProductPages/{y['id']}/appCustomProductPageVersions")['data'])
        v=next((q for q in x[1] if q['attributes'].get('state') in ('PREPARE_FOR_SUBMISSION','REJECTED','READY_FOR_REVIEW')),None)
        if not v: print('  DUR: duzenlenebilir sayfa surumu yok',s['ad'],[q['attributes'].get('state') for q in x[1]]); continue
        ll={q['attributes']['locale']:q['id'] for q in call('GET',f"/v1/appCustomProductPageVersions/{v['id']}/appCustomProductPageLocalizations",params={'limit':20})['data']}
        for l,d in s['diller'].items():
            if l not in ll: ll[l]=yeni('appCustomProductPageLocalizations',{'locale':l,'promotionalText':d['tan']},{'appCustomProductPageVersion':ref('appCustomProductPageVersions',v['id'])})['data']['id']
            else: yaz('appCustomProductPageLocalizations',ll[l],{'promotionalText':d['tan']})
            if d.get('kelime'):      # aramada bu kelimelerde ozel sayfa gorunur (reklamsiz)
                vk={q['id'] for q in (call('GET',f'/v1/appCustomProductPageLocalizations/{ll[l]}/searchKeywords',params={'limit':50},sert=False) or {}).get('data',[])}; ek=[k for k in d['kelime'] if k not in vk]
                if ek: q=call('POST',f'/v1/appCustomProductPageLocalizations/{ll[l]}/relationships/searchKeywords',{'data':[{'type':'appKeywords','id':k} for k in ek]},sert=False); print('  arama kelimeleri',l,len(ek),'eklendi' if q is not None else 'EKLENEMEDI')
            S_={q['attributes']['screenshotDisplayType']:q['id'] for q in call('GET',f'/v1/appCustomProductPageLocalizations/{ll[l]}/appScreenshotSets')['data']}
            for tip,F in (('APP_IPHONE_67',d['telefon']),('APP_IPAD_PRO_3GEN_129',d['tablet'])):
                F=['ozel_gorsel/'+f for f in F]; st=S_.get(tip) or yeni('appScreenshotSets',{'screenshotDisplayType':tip},{'appCustomProductPageLocalization':ref('appCustomProductPageLocalizations',ll[l])})['data']['id']; var=call('GET',f'/v1/appScreenshotSets/{st}/appScreenshots')['data']
                if len(var)==len(F) and all(q['attributes']['fileSize']==os.path.getsize(f) for q,f in zip(var,F)): print('  ayni',s['ad'],l,tip); continue
                for q in var: call('DELETE',f"/v1/appScreenshots/{q['id']}")
                for f in F: yukle('appScreenshots',f,{'appScreenshotSet':ref('appScreenshotSets',st)})
                print('  yuklendi',s['ad'],l,tip,len(F))
    time.sleep(45); ozeldurum(o)
def ozelgonder(o):
    """Hazir ozel sayfalari incelemeye yollar. Yalniz Serkan 'gonder' dediginde calistirilir."""
    a=app(o['paket']); V=[(x,v) for x,L in _ozelsayfa(a) for v in L if v['attributes'].get('state')=='PREPARE_FOR_SUBMISSION']; print('  hazir sayfa',[x['attributes']['name'] for x,_ in V])
    if not V: return
    ac=call('GET','/v1/reviewSubmissions',params={'filter[app]':a['id'],'filter[platform]':'IOS','filter[state]':'READY_FOR_REVIEW'})['data']; r=ac[0]['id'] if ac else yeni('reviewSubmissions',{'platform':'IOS'},{'app':ref('apps',a['id'])})['data']['id']
    if call('GET',f'/v1/reviewSubmissions/{r}/items',params={'limit':50})['data']: print('  DUR: gonderimde baska oge var',r); sys.exit(1)
    for x,v in V: yeni('reviewSubmissionItems',{},{'reviewSubmission':ref('reviewSubmissions',r),'appCustomProductPageVersion':ref('appCustomProductPageVersions',v['id'])}); print('  eklendi',x['attributes']['name'])
    yaz('reviewSubmissions',r,{'submitted':True}); print('  INCELEMEYE GONDERILDI',r)
# ---------------- uygulama ici etkinlikler (App Store "In-App Events") ----------------
def _etkinlikler(a): return (call('GET',f"/v1/apps/{a['id']}/appEvents",params={'limit':50}) or {}).get('data',[])
def etkinlikdurum(o):
    """Etkinliklerin durumu, takvimi, dilleri ve gorselleri (yalniz okur)."""
    a=app(o['paket']); L=_etkinlikler(a); print('  etkinlik',len(L))
    for e in L:
        t=e['attributes']; print('  ETKINLIK',e['id'],repr(t.get('referenceName')),t.get('eventState'),t.get('badge'),t.get('deepLink'),t.get('purpose'),t.get('priority'),'| takvim',[(q.get('publishStart'),q.get('eventStart'),q.get('eventEnd'),len(q.get('territories') or [])) for q in t.get('territorySchedules') or []])
        for l in call('GET',f"/v1/appEvents/{e['id']}/localizations",params={'limit':50})['data']:
            g=[(q['attributes'].get('appEventAssetType'),(q['attributes'].get('assetDeliveryState') or {}).get('state')) for q in call('GET',f"/v1/appEventLocalizations/{l['id']}/appEventScreenshots")['data']]; print('     ',l['attributes']['locale'],repr(l['attributes'].get('name')),g)
def _etkgorsel(dosya,tip,lid):
    d=open(dosya,'rb').read(); x=yeni('appEventScreenshots',{'fileName':os.path.basename(dosya),'fileSize':len(d),'appEventAssetType':tip},{'appEventLocalization':ref('appEventLocalizations',lid)})['data']
    for q in x['attributes']['uploadOperations']: requests.request(q['method'],q['url'],headers={h['name']:h['value'] for h in q.get('requestHeaders',[])},data=d[q['offset']:q['offset']+q['length']]).raise_for_status()
    yaz('appEventScreenshots',x['id'],{'uploaded':True})
def etkinlik(o):
    """Etkinlik taslagini kurar/gunceller: istek.dal (bu acik depoda) icindeki etkinlik.json + gorseller; istek.takvim varsa [yayin, basla, bitis]. INCELEMEYE GONDERMEZ."""
    import subprocess
    a=app(o['paket']); subprocess.run(['rm','-rf','etk_gorsel']); subprocess.run(['git','clone','-q','--depth','1','-b',I['dal'],'https://github.com/dsco-studio/dedemindeposu-ios.git','etk_gorsel'],check=True); P=json.load(open('etk_gorsel/etkinlik.json',encoding='utf-8'))[o['ad']]
    for l,d in P['diller'].items(): assert len(d['ad'])<=30 and len(d['kisa'])<=50 and len(d['uzun'])<=120,('UZUN',l)
    t=dict(badge=P['rozet'],deepLink=P['link'],purchaseRequirement='NO_COST_ASSOCIATED',primaryLocale='en-GB',priority='HIGH',purpose='APPROPRIATE_FOR_ALL_USERS')
    if I.get('takvim'): y,b,s=I['takvim']; t['territorySchedules']=[{'territories':sorted(k for k,v in ulkeler().items() if v),'publishStart':y,'eventStart':b,'eventEnd':s}]
    e=next((x for x in _etkinlikler(a) if x['attributes'].get('referenceName')==P['ref']),None)
    if e and e['attributes'].get('eventState') not in ('DRAFT','READY_FOR_REVIEW','REJECTED'): print('  DUR: etkinlik duzenlenemez',e['attributes'].get('eventState')); return
    if not e: e=yeni('appEvents',dict(t,referenceName=P['ref']),{'app':ref('apps',a['id'])})['data']; print('  kuruldu',e['id'])
    else: yaz('appEvents',e['id'],t); print('  guncellendi',e['id'])
    ll={q['attributes']['locale']:q for q in call('GET',f"/v1/appEvents/{e['id']}/localizations",params={'limit':50})['data']}
    for l,d in P['diller'].items():
        m={'name':d['ad'],'shortDescription':d['kisa'],'longDescription':d['uzun']}
        if l in ll: yaz('appEventLocalizations',ll[l]['id'],m); lid=ll[l]['id']
        else:
            q=yeni('appEventLocalizations',dict(m,locale=l),{'appEvent':ref('appEvents',e['id'])},sert=False)
            if not q: print('  DIL EKLENEMEDI',l); continue
            lid=q['data']['id']
        var=call('GET',f'/v1/appEventLocalizations/{lid}/appEventScreenshots')['data']
        for f,tip in ((P['kart'],'EVENT_CARD'),(P['ayrinti'],'EVENT_DETAILS_PAGE')):
            f='etk_gorsel/'+f; v=[q for q in var if q['attributes'].get('appEventAssetType')==tip]
            if len(v)==1 and v[0]['attributes'].get('fileSize')==os.path.getsize(f) and (v[0]['attributes'].get('assetDeliveryState') or {}).get('state')!='FAILED': continue
            for q in v: call('DELETE',f"/v1/appEventScreenshots/{q['id']}")
            _etkgorsel(f,tip,lid); print('  gorsel',l,tip)
    time.sleep(40); etkinlikdurum(o)
def etkinlikgonder(o):
    """Hazir etkinligi AYRI bir gonderimle incelemeye yollar (surumden bagimsiz)."""
    a=app(o['paket']); E=[e for e in _etkinlikler(a) if e['attributes'].get('eventState') in ('READY_FOR_REVIEW','DRAFT','REJECTED') and e['attributes'].get('territorySchedules')]; print('  hazir',[(e['attributes']['referenceName'],e['attributes']['eventState']) for e in E])
    if not E: return
    ac=call('GET','/v1/reviewSubmissions',params={'filter[app]':a['id'],'filter[platform]':'IOS','filter[state]':'READY_FOR_REVIEW'})['data']; r=ac[0]['id'] if ac else yeni('reviewSubmissions',{'platform':'IOS'},{'app':ref('apps',a['id'])})['data']['id']
    if call('GET',f'/v1/reviewSubmissions/{r}/items',params={'limit':50})['data']: print('  DUR: gonderimde baska oge var',r); sys.exit(1)
    for e in E: yeni('reviewSubmissionItems',{},{'reviewSubmission':ref('reviewSubmissions',r),'appEvent':ref('appEvents',e['id'])}); print('  eklendi',e['attributes']['referenceName'])
    yaz('reviewSubmissions',r,{'submitted':True}); print('  INCELEMEYE GONDERILDI',r)
for ad in (list(J) if I['oyun']=='hepsi' else [I['oyun']]):
    o=dict(J[ad],ad=ad); print('==',ad,o['paket'],I['islem'])
    if I['islem'] not in ('durum','surumler','yorum','aday','cokme','yasbak') and I['oyun']=='hepsi': print('hepsi yalniz durum icin'); sys.exit(1)
    {'yasbak':yasbak,'aday':aday,'etkinlik':etkinlik,'etkinlikdurum':etkinlikdurum,'etkinlikgonder':etkinlikgonder,'ozel':ozel,'ozeldurum':ozeldurum,'ozelgonder':ozelgonder,'derleme':derleme,'durum':durum,'yorum':yorum,'cokme':cokme,'surumler':surumler,'tf':tf,'derlemebak':derlemebak,'rapbak':rapbak,'satis':satis,'satisanahtar':satisanahtar,'tfgrup':tfgrup,'tfolcu':tfolcu,'anadil':anadil,'urunbak':urunbak,'urungorsel':urungorsel,'kimlik':kimlik,'icloud':icloud,'oku':oku,'guncelle':guncelle,'onizdurum':onizdurum,'notu':notu,'fiyat':fiyat,'hazirla':hazirla,'beyan':beyan,'geri':geri,'taslak':taslak,'ulkekapat':ulkekapat,'gonder':gonder}[I['islem']](o)
