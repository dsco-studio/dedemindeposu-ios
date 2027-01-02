# kisa film senaryolari -> sen/<is>.json, isler.json.   python3 sen.py <is,is,...>
import json,math,sys
K='/home/claude/gece/film_ci/'
def hali_yol(n,ters=False,ic=.032):          # halinin yamuk alaninda yukaridan asagi S (kenar 130, 432x768)
    P=[]; y0,y1=.290,.722
    for j in range(n):
        y=y0+(y1-y0)*j/(n-1); u=(y-.267)/(.736-.267); a=.180+(.132-.180)*u+ic; b=.826+(.870-.826)*u-ic
        for q in range(10): t=q/9; x=a+(b-a)*(t if j%2==0 else 1-t); P.append([round(x,4),round(y+.0035*math.sin(q*1.9+j*2.1),4)])
    return P[::-1] if ters else P
def hali(l,r,kart):
    A=[["yukle",3500],["atla",6],["bekle",25],["atla",10],["bekle",5],["atla",4],["komut","temiz"],["komut","dil "+l],["komut","seviye 3"],["komut","jeton 1240"],["komut","kenar 130"],["komut","ev"],["atla",2],["komut",f"keyifoyna {r}"],["atla",1.2],["ciz",1],["atla",3.0],["ciz",0],["komut","alet 1"],["atla",.4],
       ["kayit","k"],["git",.8],["isaret","hortum1"],["surt",hali_yol(9),2.4],["komut","alet 0"],["git",.25],["isaret","firca1"],["surt",hali_yol(13),3.0],["surt",hali_yol(13,True),2.8],["isaret","kazan"],["komut","kazan"]]
    A+=[["git",6.5],["isaret","kart"],["komut","kenar 20"],["git",4.2]] if kart else [["git",4.4]]
    return dict(q=f"?test=1&dil={l}",w=432,h=768,dsf=2.5,adim=A+[["isaret","son"],["kayit",0],["komut","durum"]])
TL=dict(a=[(8,8,8),(7,8,8),(7,8,0)],b=[(7,8,0),(10,1,5),(11,2,8),(4,3,0)],c=[(4,3,0),(6,8,5),(5,1,2),(0,2,3)])      # b ve c'nin ilki yalniz baslangic hali
def tikir(l,b):
    L=TL[b]; A=[["yukle",3500],["atla",6],["bekle",25],["atla",8],["bekle",5],["atla",3],["ciz",0],["komut","temiz"],["komut","dil "+l],["komut","seviye 300"],["komut","sahtereklam 1"],["komut","ev"],["atla",1.5],["komut","mucit %d %d %d"%L[0]],["atla",7.0],["ciz",1],["atla",.3],["cek","isin"],["kayit","k"],["git",1.4 if b=='a' else .2]]
    for c in L[1:]: A+=[["isaret","%d_%d_%d"%c],["komut","mucit %d %d %d"%c],["git",1.7]]
    return dict(q=f"?test=1&dil={l}",w=432,h=768,dsf=2.0,adim=A+[["isaret","son"],["kayit",0]])
PS=[(0,0,1),(1,3,4),(2,2,9),(3,4,7),(5,1,5),(6,0,8),(8,5,6),(7,0,3),(4,5,2)]      # dokuz kaptan; 118. kareden sonra ekran goruntusu takiliyor: isler kisa tutulur
PL={'1':PS[0:2],'2':PS[1:4],'3':PS[3:6],'4':PS[5:8],'5':PS[7:9]}
def pati(b,h=1152,dsf=2.0):
    kur=[["komut","temiz"],["komut","dil tr"],["komut","seviye 24"],["komut","balik 90000"],["komut","sahtereklam 1"]]
    A=[["yukle",3500],["atla",6],["bekle",20],["atla",8],["bekle",5],["atla",3],["ciz",0]]+kur+[["komut","ev"],["atla",3],["bekle",3]]+kur+[["komut","ev"],["atla",2]]
    for t,i,n in ((0,3,0),(0,4,0),(0,6,0),(0,8,0),(1,2,0),(1,4,0),(2,2,0),(2,4,0),(2,6,0),(2,8,0),(0,5,1),(0,7,2),(1,3,1),(1,5,2),(2,3,1),(2,5,1),(2,7,2),(2,9,3)):
        A+=[["komut",f"kaptan {t} {i}"],["atla",.6]]+([["tik",.5,.965],["atla",.8]] if n==0 else [["tik",.5,.965],["atla",5.0]]*n)
    L=PL[b]; g=lambda q:[["komut",f"kaptan {t} {q[t]}"] for t in range(3)]
    A+=[["boy",432,h],["atla",1.0]]+g(L[0])+[["atla",2.5],["ciz",1],["atla",.3],["cek","once"],["kayit","k"],["git",1.4 if b=='1' else .2]]
    for q in L[1:]: A+=[["isaret","%d_%d_%d"%q]]+g(q)+[["git",1.25]]
    return dict(q="?test=1&dil=tr",w=402,h=874,dsf=dsf,adim=A+[["isaret","son"],["kayit",0]])
I={f'hali_{l}{r}':(lambda l=l,r=r:hali(l,r,r==6)) for l in('tr','en') for r in(6,1,7,0,4,2)}
I.update({f'hali_{l}6k':(lambda l=l:hali(l,6,True)) for l in('tr','en')}); I.update({f'tikir_{l}{b}':(lambda l=l,b=b:tikir(l,b)) for l in('tr','en') for b in 'abc'}); I.update({f'pati_{b}':(lambda b=b:pati(b)) for b in '12345'})
if __name__=='__main__':
    S=sys.argv[1].split(',')
    for s in S: d=I[s](); d['cik']='cik'; json.dump(d,open(f'{K}sen/{s}.json','w'))
    json.dump(S,open(K+'isler.json','w')); print(S)
