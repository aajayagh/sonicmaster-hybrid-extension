"""Display existing paired-development points without rescoring, including the low-PQ edge."""
from hashlib import sha256
import json
from pathlib import Path


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FormatStrFormatter
    src,=Path('/kaggle/input').rglob('env_result.json')
    expected=json.loads(Path('source.json').read_bytes())
    assert sha256(src.read_bytes()).hexdigest()==expected['result']
    d=json.loads(src.read_bytes())
    assert d['stage']==1 and d['clips']==560 and d['sources']==80
    values=d['groups']['all']['systems']
    base='c4_v3_learned_gamma1'
    order=[base,'r0.25','r0.5','r0.75','r1']
    def point(a):
        return values[a]['pq'],values[a]['ssim']
    assert all(point(l)[0]<point(r)[0] and point(l)[1]>point(r)[1] for l,r in zip(order,order[1:]))
    assert all(point(k)[0]<point(base)[0] and d['matched'][k]['delta_ssim'] is None for k in ('k05','k1'))
    ink,sea,red,grid='#192f3c','#07676b','#ad421b','#dbe2e5'
    fig,(left,right)=plt.subplots(1,2,figsize=(12,5.6),gridspec_kw={'width_ratios':[1.45,1]})
    fig.subplots_adjust(top=.77,bottom=.22,left=.08,right=.98,wspace=.30)
    fig.text(.032,.91,'Val 560   /   M1 và EnvA0 ở cùng mức PQ',fontsize=18,weight='bold',color=ink)
    fig.text(.032,.847,'80 nguồn   ·   560 đoạn   ·   PCM24   ·   Điểm càng cao càng tốt trên cả hai trục',fontsize=11,color=ink)
    for ax in (left,right):
        ax.spines[['right','top','bottom','left']].set_visible(False)
        ax.grid(color=grid,lw=.8,zorder=0)
        ax.tick_params(length=0,pad=7,labelsize=9,colors=ink)
        ax.set_xlabel('Audiobox PQ',labelpad=10,color=ink)
        ax.set_ylabel('Mel-SSIM',labelpad=7,color=ink)
        ax.set_axisbelow(True)
    left.set(xlim=(7.59,7.656),ylim=(.565,.835))
    left.yaxis.set_major_locator(FixedLocator([.60,.65,.70,.75,.80]))
    left.plot(*zip(*(point(a) for a in order)),'-o',lw=2.1,ms=6.5,color=sea)
    for name,label,offset in zip(order,['M0 · r=0','r=0,25','r=0,50','r=0,75','r=1'],[(4,10),(6,8),(7,6),(-46,-6),(5,-1)]):
        left.annotate(label,point(name),xytext=offset,textcoords='offset points',color=sea,fontsize=10)
    for arm in ['k05','k1']:
        left.scatter(*point(arm),color=red,s=35,marker='D',zorder=5)
    left.annotate('EnvA0',point('k1'),xytext=(0,-26),textcoords='offset points',color=red,ha='center',
                  arrowprops=dict(arrowstyle='-',lw=.8,color=red),fontsize=10)
    right.set(xlim=(7.596,7.6028),ylim=(.7883,.79125))
    right.xaxis.set_major_locator(FixedLocator([7.596,7.598,7.600,7.602]))
    right.yaxis.set_major_locator(FixedLocator([.7885,.789,.7895,.790,.7905,.791]))
    right.xaxis.set_major_formatter(FormatStrFormatter('%.3f'))
    right.yaxis.set_major_formatter(FormatStrFormatter('%.4f'))
    right.axvspan(7.596,point(base)[0],color='#fbefe8',zorder=-1)
    right.axvline(point(base)[0],ls='--',color=sea,lw=1)
    right.plot(*zip(*(point(a) for a in order[:2])),color=sea,lw=2.1)
    for name,label,offset in [(base,'M0',(0,-21)),('k1','κ=1',(5,10)),('k05','κ=0,5',(-38,10))]:
        c=sea if name==base else red
        right.scatter(*point(name),color=c,s=58,marker='o' if name==base else 'D',zorder=5)
        right.annotate(label,point(name),xytext=offset,textcoords='offset points',color=c,fontsize=11)
    right.text(.04,.055,'Ngoài miền PQ của M1',transform=right.transAxes,fontsize=10,color=red)
    fig.text(.032,.052,'Cả hai điểm EnvA0 đều có PQ thấp hơn M0. Không ngoại suy đường M1 để kết luận về SSIM.',color=ink,fontsize=11)
    out=Path('/kaggle/working/pareto_detail.png')
    fig.savefig(out,dpi=155,facecolor='white')
    plt.close(fig)
    out.with_suffix('.json').write_text(json.dumps(dict(source=expected['result'],
        png=sha256(out.read_bytes()).hexdigest(),code=sha256(Path(__file__).read_bytes()).hexdigest()),indent=2))


if __name__=='__main__':
    main()
