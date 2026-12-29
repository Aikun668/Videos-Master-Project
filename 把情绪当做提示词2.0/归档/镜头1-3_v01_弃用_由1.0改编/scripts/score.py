"""Music written for the film. A three-note paper-boat motif changes from a bright short pluck
to a piano chord over water. Every phrase is tied to the frame list, no outside music."""
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
from functools import lru_cache
import json,subprocess,math,sys
root=Path(__file__).resolve().parents[1]
out=root/'audio/分轨'
out.mkdir(parents=True,exist_ok=True)
info=json.loads((root/'分镜/卡点_镜头1-3.json').read_text('utf8'))  # v2: 本次只做镜头1-3，指向精简版卡点文件
sr=48000
n=info['frames']*1600
length=n/sr
tracks=info['shots']
rng=np.random.default_rng(182111)
def cue(index,slot=0):
    return tracks[index-1]['cues'][slot]['f']/30
def start(index):
    return tracks[index-1]['start']/30 if index<=len(tracks) else length
def db(d):
    return 10**(d/20)
def tspan(d):
    return np.arange(round(d*sr),dtype='f')/sr
def norm(x,level=0):
    return (np.asarray(x,dtype='f')*(db(level)/max(float(np.max(abs(x))),1e-7))).astype('f')
def gain(x,d):
    return np.asarray(x)*db(d)
def taper(x,a=.003,z=.027):
    y=x.copy()
    m,k=min(len(x),round(sr*a)),min(len(x),round(sr*z))
    if m:y[:m]*=np.sin(np.linspace(0,math.pi/2,m))**2
    if k:y[-k:]*=np.cos(np.linspace(0,math.pi/2,k))**2
    return y
def filt(x,low=0,high=0,order=2):
    cuts=[i for i in (low,high) if i>0]
    if not cuts:return x
    sos=signal.butter(order,cuts if len(cuts)==2 else cuts[0],btype='bandpass' if len(cuts)==2 else 'highpass' if low else 'lowpass',output='sos',fs=sr)
    return signal.sosfilt(sos,x,axis=0).astype('f')
def noise(d,low,high):
    return norm(filt(rng.standard_normal(round(sr*d),dtype='f'),low,high))
def put(bus,at,x,volume,pan=0,relative=False):
    i=round(at*sr)
    if i<0:x=x[-i:];i=0
    l=min(len(x),len(bus)-i)
    if l<1:return
    xx=x[:l]*db(volume) if relative else norm(x,volume)[:l]
    bus[i:i+l,0]+=xx*math.sqrt(1-pan)
    bus[i:i+l,1]+=xx*math.sqrt(1+pan)
def blank():
    return np.zeros((n,2),dtype='f')
def curve(points,frames=n):
    # Low-rate continuous automation, resampled without abrupt steps.
    times=np.array([x[0] for x in points])
    values=np.array([x[1] for x in points])
    assert all(times[1:]>=times[:-1]),points
    result=np.empty(frames,dtype='f')
    for a in range(0,frames,sr*8):
        b=min(frames,a+sr*8)
        result[a:b]=np.interp(np.arange(a,b)/sr,times,values)
    return result
def stats(x):
    return {'peak_dbfs':round(20*math.log10(max(np.max(abs(x)),1e-8)),2),'rms_dbfs':round(10*math.log10(max(np.mean(x*x),1e-12)),2)}
def save(name,x):
    print(name,stats(x),flush=True)
    assert np.isfinite(x).all() and np.max(abs(x))<=1.00
    wavfile.write(str(out/(name+'.wav')),sr,np.rint(np.clip(x,-1,1)*32767).astype('<i2'))
def freq(num):
    return 440*2**((num-69)/12)
TWO=2*math.pi
@lru_cache(132)
def instrument(kind,note,duration):
    t=tspan(duration)
    hz=freq(note)
    a=TWO*hz*t
    if kind=='felt':
        # Two slightly detuned strings, a short inharmonic hammer, muted upper partials.
        env=(1-np.exp(-175*t))*np.exp(-t*(1.45+.011*max(0,note-54)))
        x=(.62*np.sin(a+.31*np.sin(a*2.002)*np.exp(-9*t))+.33*np.sin(a*1.0012+.25))
        x+=.26*np.sin(a*2.004+.45)*np.exp(-t*2.2)+.13*np.sin(a*3.009+1.1)*np.exp(-t*3.6)
        x+=.055*np.sin(a*4.021)*np.exp(-t*6)
        x=x*env+.042*noise(duration,800,3900)*np.exp(-t*32)
    elif kind=='harp':
        x=(np.sin(a+.24*np.sin(a*2)*np.exp(-6*t))+.20*np.sin(2*a)+.075*np.sin(a*3.003)+.053*np.sin(4*a))*np.exp(-t*4.5)
        x+=.043*noise(duration,1250,3900)*np.exp(-33*t)
    elif kind=='bell':
        x=(np.sin(a)+.34*np.sin(2.002*a)*np.exp(-2*t)+.15*np.sin(a*3.99)*np.exp(-3*t)+.094*np.sin(5.09*a)*np.exp(-7*t))*np.exp(-2.4*t)
    elif kind=='bass':
        x=(np.sin(a+.27*np.exp(-t*40))+.21*np.sin(2*a+.31)*np.exp(-t*2)+.12*np.sin(3*a)*np.exp(-5*t))*np.exp(-2.5*t)
    elif kind=='mallet':
        x=(np.sin(a)+.33*np.sin(a*2.015+.12)*np.exp(-t*15)+.29*np.sin(3*a)*np.exp(-t*35))*np.exp(-t*8.2)
    elif kind=='chip':
        x=sum(np.sin(k*a)*np.exp(-t*k*.95)/k**1.35 for k in [1,3,5,7])/1.8
        x*=np.exp(-t*3.4)
    elif kind=='air':
        x=np.zeros_like(t)
        for fac,phase in [(1,.24),(1.0025,.31),(.9983,.91),(2.0008,.51),(3.002,.83)]:
            x+=np.sin(a*fac+.24*np.sin(t*3.54+phase*3.2)+phase)/fac**1.9
        x*=.85+.14*np.sin(t*4.9+note)
    else:raise KeyError(kind)
    attack={'felt':.006,'harp':.003,'bell':.004,'air':.58,'bass':.012,'chip':.009,'mallet':.004}[kind]
    return norm(taper(x,attack,min(duration*.4,.92 if kind=='air' else .22)))
# root note, open voicing. Bm / Gmaj9 / Dadd9 / A6 are the primary harmonic colours.
harmony={
    'B':(35,(50,54,57,62,66,71,74)),'G':(31,(50,54,59,62,67,69,74)),
    'D':(38,(50,57,62,66,69,74,76)),'A':(33,(49,52,57,64,69,71,76)),
    'E':(40,(52,55,59,62,67,71,76)),'F':(42,(49,54,57,61,64,69,73)),
    'As':(33,(50,52,57,62,64,69,74)),'D6':(38,(50,54,59,64,66,69,74)),
    'G6':(43,(50,55,59,64,67,71,74)),'Cs':(37,(49,52,57,61,64,69,73))}
def compose():
    m=blank()
    def note(at,midi,amp=-35,kind='felt',pan=0,dur=None):
        dur=dur or {'felt':2.4,'bell':1.84,'air':3.6,'harp':1.6,'bass':1.26,'mallet':.72,'chip':.85}[kind]
        put(m,at,instrument(kind,midi,round(dur,2)),amp,pan)
    def chord(at,name,span,volume=-37,spread=.035,pad=True):
        low,ns=harmony[name]
        for i,j in enumerate([0,2,3,4]):
            note(at+i*spread,ns[j],volume-[1.1,.2,2,3.1][i],'felt',[-.23,.18,.1,-.07][i],min(3.8,span+1))
        note(at+.012,low,volume-1.8,'bass',.05,min(2.2,span+.3))
        if pad:
            for j in [1,3,4]:note(at-.1,ns[j],volume-14,'air',[-.44,-.2,.24,.48,.36][j],span+1.25)
    def phrase(a,b,sequence,pattern,volume=-36,kind='harp',pad=True):
        chords=sequence.split()
        span=(b-a)/len(chords)
        for i,name in enumerate(chords):
            x=a+span*i;low,ns=harmony[name]
            chord(x,name,span,volume,.037,pad)
            motif=pattern[i%len(pattern)]
            for j,(beat,pitch,lvl) in enumerate(motif):
                note(x+span*beat/8,ns[pitch],volume+lvl,kind,.25*math.sin(i*5+j*3))
    p1=[[(1.9,4,1.4),(3,3,-1),(5.2,5,-1.2)],[(1.9,5,.5),(3.1,4,-2),(6,2,-2)],[(2.6,3,.5),(5.4,4,0)],[(1.4,1,-2),(3.2,2,0)]]
    p2=[[(1,3,-2),(3,2,-1),(4,3,-.5),(6,4,.1)],[(2,2,-1),(3.5,3,-2),(6,5,1)],[(1,4,0),(4,5,-1),(5,4,-1),(7,2,-2)],[(2,1,-1),(3,3,-1),(6,4,.5)]]
    p3=[[(2.5,3,-1),(4.8,5,-1)],[(4,2,0),(5.5,3,-2)],[(3,4,-2)],[]]
    # Open on the promise. The voice starts almost immediately.
    chord(.16,'D6',3.0,-36,.081)
    for at,num in [(1.0,74),(1.48,69),(2.15,71),(2.79,66)]:note(at,num,-36,'harp',-.17)
    for j,stamp in enumerate([cue(2,0),cue(2,1),cue(2,2)]):
        note(stamp,[47,45,42][j],-34,'bass');note(stamp+.14,[59,57,54][j],-37,'mallet',.22)
    phrase(start(3)+.22,start(5),'B F G As',p2,-40,'mallet',False)
    phrase(start(5),start(7)-.52,'D G6 B As',p1,-36)
    phrase(start(8),start(12)-.45,'B E G F B G',p3,-38,'felt',False)
    phrase(start(12),start(16)+1.1,'G A D6 Cs B G',p2,-38,'mallet')
    note(cue(16),74,-33,'harp',.18);note(cue(16)+.14,78,-37,'harp',.27)
    phrase(start(17),start(21)-.45,'B G D A E G As D',p3,-36,'bell')
    for at,num in [(cue(18,2),74),(cue(18,2)+.39,76),(cue(19,0),69),(cue(20,0),71),(cue(20,0)+.48,66)]:
        note(at,num,-38,'felt',.22)
    phrase(start(21),cue(22,2)-.45,'D G As B',p1,-37,'mallet',False)
    phrase(start(23)+.18,start(28),'B F B E G F B F',p2,-39.4,'chip',False)
    # Shorter bars in the feedback loop. A clipped ticking synth takes the place of the mallets.
    times=[start(28),start(29),cue(29,2),cue(29,4),start(30),cue(30,0)+1.1,cue(30,1),cue(30,2)]
    for i,(a,b) in enumerate(zip(times,times[1:])):
        low,ns=harmony[['B','G','E','F','B','Cs','F'][i]]
        for j in [0,2]:note(a+j*(b-a)/4,low,-37+i*.32,'bass')
        for j in range(6):
            note(a+j*(b-a)/6,ns[[0,1,2,1,3,4][j]],-40.5+.35*i,'chip',-.3+.13*j,min(.71,(b-a)*.42))
    # Full stop at the joke.
    phrase(start(32)+.18,start(34)-.34,'D G A D',p1,-37.8,'mallet')
    chord(start(34)+.23,'B',2.65,-39,.05)
    note(cue(34,1),62,-36.7,'felt',-.08)
    phrase(cue(34,3)+.04,start(39)-.6,'G A D6 B E G As D',p3,-36.6,'felt')
    phrase(start(39)+.23,start(43)-.3,'D G6 A B E As',p2,-37.2,'harp')
    phrase(start(43),start(45)+.4,'G A D6',p3,-37.2,'bell')
    chord(start(45)+.3,'B',3.8,-39,.071)
    chord(cue(46,2)-.35,'G6',2.35,-37.5,.074)
    phrase(start(47)+.39,start(48)-.2,'E G As',p1,-36.8,'felt')
    chord(start(48)+.16,'D',3.0,-34.6,.118)
    for i,num in enumerate([74,69,71,66]):note(start(48)+.52+i*.52,num,-34.2-i*.42,'harp',.26*(i%2*2-1))
    chord(start(49)+.11,'G',2.13,-37.4)
    chord(cue(49,1)-.19,'As',1.72,-38.5)
    chord(cue(49,3),'D6',2.81,-33.8,.078,False)
    note(cue(49,3)+.29,74,-34,'felt',.08,2.2)
    # A quiet, short room return. Keep its tails away from the deliberately empty beats.
    wet=np.zeros_like(m)
    for delay,lv in [(.041,.19),(.064,.16),(.092,.10),(.129,.072),(.22,.069),(.313,.042),(.425,.027)]:
        k=round(sr*delay);wet[k:]+=m[:-k,::-1]*lv
    m+=filt(wet,160,4900)
    del wet
    m=filt(m,42,7100)
    pts=[(0,0),(.15,1),(3.5,.9),(4.8,.48),(9.6,.64),(12,1),(26.7,.94),(27.8,.2),(30,.3),(31,1),
      (62.3,1),(63,.07),(64.2,.08),(65.1,1.03),(91.5,.94),(92.3,.14),(93.3,.12),(94,1),
      (126.6,.96),(127.7,0),(132.22,0),(132.75,1),(147.9,.9),(148.83,0),(149.82,0),(150.65,1),
      (204.6,.96),(206.9,.05),(208.6,.05),(209.3,1.12),(217.7,1),(218.6,.24),(219.2,1),
      (226.8,.98),(227.48,1.12),(228.62,.85),(length-.07,0)]
    m*=curve(pts)[:,None]
    save('02_原创配乐_纸船',m)
if __name__=='__main__':compose()

