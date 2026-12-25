import cv2,numpy as np,os,glob,sys
b=sys.argv[1]; F=[x for k in ('h01','h10','h20','h34')+tuple(sys.argv[2].split(',')) for x in sorted(glob.glob(f'{b}/{k}.png'))]; R=[]
for f in F:
    i=cv2.imread(f) if os.path.getsize(f) else None
    if i is None: i=np.zeros((1200,540,3),np.uint8)
    i=cv2.resize(i,(200,444),interpolation=cv2.INTER_AREA); cv2.putText(i,os.path.basename(f)[:-4],(4,20),0,.6,(0,0,255),2); R.append(i)
while len(R)%11: R.append(np.zeros_like(R[0]))
cv2.imwrite('/tmp/_emu.jpg',np.vstack([np.hstack(R[k:k+11]) for k in range(0,len(R),11)]),[1,85]); print(len(F))
