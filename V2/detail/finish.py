"""Optional close-range relief. Shares the original bay layout without duplicating glass."""
from build import Batch
from math import hypot,ceil
from collections import Counter

class Finish(Batch):
    def drain(self,k):
        super().drain(k)
        self.parts[-1][0]='finish'
        self.parts[-1][1]=self.parts[-1][1].replace('relief-','finish-')

    def roof(self,roof):pass

    def wall(self,w,main):
        x,y,X,Y,b,h,covered=w
        L=hypot(X-x,Y-y)
        if covered or L<.21 or h-b<.36:return
        ux,uy=(X-x)/L,(Y-y)/L
        p=self.p
        def pt(u,z,d):return x+u*ux+d*uy,y+u*uy-d*ux,z
        def strip(label,col,a,r,lo,hi,d):
            if r-a<.005 or hi-lo<.005:return
            self.add((label,col),[pt(a,lo,d),pt(r,lo,d),pt(r,hi,d),pt(a,hi,d)],[(0,1,2),(0,2,3)])
        base=self.row['base']
        # Hairline courses follow common building datums. Never put a seam on the glazing.
        color=self.row['color']
        def tint(f):
            return '#'+''.join(f'{max(0,min(255,round(n*f))):02x}' for n in bytes.fromhex(color[1:]))
        if p['window_ratio']<.8:
            step=.81 if 'stone' in p['style'].lower() or 'Classical' in p['style'] else .39
            step*=1 if b-base<8 else 3
            for k in range(ceil((b+.05-base)/step),ceil((min(h-.1,base+12)-base)/step)):
                z=base+step*k
                strip('masonry courses',tint(.77),.04,L-.04,z,z+.014,.013)
                if step>.7:
                    for i in range(int(L/1.45)):
                        u=1.45*(i+.25+.5*(k%2))
                        strip('vertical joints',tint(.8),u,u+.012,z+.014,min(z+step,h-.03),.014)
            if h-b>1.1 and L>.48 and (h-b<2.7 or L<1.25):
                strip('masonry repair',tint(.94),.06,L-.06,b+.03,min(h-.04,b+.31),.008)
        if L<1.25 or h-b<2.1:return
        pitch=(self.row['top']-base)/max(1,round((self.row['top']-base)/p['pitch']))
        n=max(1,round((L-.38)/p['bay']))
        bay=(L-.38)/n
        for j in range(max(0,ceil((b-base-.15)/pitch)),min(3,ceil((h-base)/pitch))):
            z=base+j*pitch
            if z+pitch*.86>h-.13:continue
            street=j==0 and main
            shop=street and p['storefront']
            for i in range(n):
                mid=.19+bay*(i+.5)
                door=street and i==self.seed%n and bay>1.17
                wide=.87 if shop else p['window_ratio']
                d=min(1.55,bay*.85) if door else min(bay-.13,max(.52,wide*bay))
                a=mid-d/2;r=mid+d/2
                sill=max(b+.03,z+(.05 if door else .28 if shop else pitch*(.19 if wide>.7 else .26)))
                top=z+pitch*.805
                if top-sill<.83:continue
                for side,u in [(-1,a),(1,r)]:
                    # A genuine angled return from the outside of the frame lip to the pane.
                    v=[pt(u+side*.043,sill,.066),pt(u+side*.043,top,.066),
                       pt(u-side*.024,top,.102),pt(u-side*.024,sill,.102)]
                    self.add(('sash returns',p['frame']),v,[(0,1,2),(0,2,3)])
                    strip('edge beads',p['trim'],u-.011,u+.011,sill+.02,top,.121)
                if door:
                    strip('kick plate','#827567',a+.04,r-.04,sill+.04,sill+.22,.137)
                    for u in (mid-.11,mid+.11):
                        strip('pull handles','#c7ac74',u-.019,u+.019,sill+.87,sill+1.28,.159)
                elif wide<.65 and not shop:
                    strip('meeting stile',p['frame'],mid-.016,mid+.016,sill+.03,top,.12)
                    if p['crown'] and j<2:
                        strip('lintel drip',tint(.65),a-.055,r+.055,top+.017,top+.05,.141)
                self.count['finished_bays']+=1

if __name__=='__main__':
    from build import main,Path,sys
    main(Path(sys.argv[1]),sys.argv[2],Finish)
