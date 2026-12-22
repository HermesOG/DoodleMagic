import sys
from PIL import Image
out,cols,W=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); fs=sys.argv[4:]; H=W*9//16; r=-(-len(fs)//cols); s=Image.new('RGB',(W*cols,H*r))
for i,f in enumerate(fs):
    try: s.paste(Image.open(f).resize((W,H),Image.LANCZOS),((i%cols)*W,(i//cols)*H))
    except Exception as e: print(f,e)
s.save(out,quality=86)
