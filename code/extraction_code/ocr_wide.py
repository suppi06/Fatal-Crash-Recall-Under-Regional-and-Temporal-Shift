import cv2,numpy as np,subprocess,sys,glob,os
PDF='/mnt/user-data/uploads/dataset_2024.pdf'
def run(page):
    pre=f'/tmp/ocr24/ww{page}'
    subprocess.run(['pdftoppm','-r','400','-gray','-f',str(page),'-l',str(page),'-png',PDF,pre],stderr=subprocess.DEVNULL)
    f=glob.glob(pre+'-*.png')[0]
    im=cv2.rotate(cv2.imread(f,0),cv2.ROTATE_90_CLOCKWISE)
    bw=cv2.threshold(im,0,255,cv2.THRESH_BINARY_INV+cv2.THRESH_OTSU)[1]
    h=cv2.morphologyEx(bw,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(120,1)))
    v=cv2.morphologyEx(bw,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(1,70)))
    lines=cv2.dilate(cv2.bitwise_or(h,v),np.ones((3,3),np.uint8))
    clean=255-cv2.bitwise_and(bw,cv2.bitwise_not(lines))
    cv2.imwrite(pre+'_c.png',clean)
    t=subprocess.run(['tesseract',pre+'_c.png','-','--psm','6','-c','preserve_interword_spaces=1'],capture_output=True,text=True).stdout
    open(f'/tmp/o24/{page}.txt','w').write(t)
    for g in glob.glob(pre+'*'): os.remove(g)
for p in sys.argv[1].split(','): run(int(p))
print('done')
