import subprocess,sys,glob,os,cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
PDF='/mnt/user-data/uploads/dataset_2024.pdf'
def score(txt): 
    return sum(txt.count(k) for k in ('Pradesh','Total','Kerala','Bihar','Assam','Delhi','Goa','Punjab'))
def run(page):
    out=f'/tmp/o24b/{page}.txt'
    if os.path.exists(out) and not os.environ.get('FORCE'): return page
    pre=f'/tmp/o24b/img{page}'
    subprocess.run(['pdftoppm','-r',os.environ.get('DPI','300'),'-gray','-f',str(page),'-l',str(page),'-png',PDF,pre],stderr=subprocess.DEVNULL)
    f=glob.glob(pre+'-*.png')[0]
    im=cv2.imread(f,0)
    best=('',-1)
    # try landscape-aware rotations: landscape tables are stored rotated
    for rot in (None,cv2.ROTATE_90_CLOCKWISE,cv2.ROTATE_90_COUNTERCLOCKWISE,cv2.ROTATE_180):
        x=im if rot is None else cv2.rotate(im,rot)
        # quick low-res score on small crop-free image
        sm=cv2.resize(x,None,fx=0.4,fy=0.4)
        cv2.imwrite(pre+'_t.png',sm)
        t=subprocess.run(['tesseract',pre+'_t.png','-','--psm','6'],capture_output=True,text=True).stdout
        s=score(t)
        if s>best[1]: best=(rot,s)
    rot=best[0]
    x=im if rot is None else cv2.rotate(im,rot)
    bw=cv2.threshold(x,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)[1]
    h=cv2.morphologyEx(bw,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(80,1)))
    v=cv2.morphologyEx(bw,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(1,60)))
    lines=cv2.dilate(cv2.bitwise_or(h,v),np.ones((3,3),np.uint8))
    clean=255-cv2.bitwise_and(bw,cv2.bitwise_not(lines))
    cv2.imwrite(pre+'_c.png',clean)
    t=subprocess.run(['tesseract',pre+'_c.png','-','--psm','6','-c','preserve_interword_spaces=1'],capture_output=True,text=True).stdout
    open(out,'w').write(t)
    for g in glob.glob(pre+'*'): os.remove(g)
    return page
if __name__=='__main__':
    pages=[int(x) for x in sys.argv[1].split(',')]
    with ProcessPoolExecutor(1) as ex:
        for p in ex.map(run,pages): pass
    print('done')
