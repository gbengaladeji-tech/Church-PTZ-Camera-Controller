"""Offline acceptance screen for externally instrumented locked-state tests only."""
import csv,sys,math
def review(stream,max_gap):
    if not 0<max_gap<=1000:raise ValueError('provide approved maximum capture interval in microseconds')
    rows=csv.DictReader(stream);prev=None;count=0
    for i,row in enumerate(rows,2):
        t=float(row['time_us'])
        if not math.isfinite(t) or t<0 or prev is not None and not 0<t-prev<=max_gap:raise ValueError('time gap at '+str(i))
        for k in ['GP15','U2_4','driving_1','driving_2','driving_3','driving_4']:
            if row[k]!='0':raise ValueError('unsafe or unknown '+k+' at '+str(i))
        count+=1;prev=t
    if count<2:raise ValueError('insufficient capture')
    return count
if __name__=='__main__':
    if len(sys.argv)==1:
        import io
        hdr='time_us,GP15,U2_4,driving_1,driving_2,driving_3,driving_4\n'
        base='0,0,0,0,0,0,0\n'
        assert review(io.StringIO(hdr+base+'1,0,0,0,0,0,0\n'),1)==2
        for row in ['20,0,0,0,0,0,0','1,0,1,0,0,0,0','1,0,0,0,0,1,0','1,x,0,0,0,0,0']:
            try:review(io.StringIO(hdr+base+row),1)
            except ValueError:continue
            raise AssertionError(row)
        print('PASS synthetic worksheet parser, no physical results')
    else:
        with open(sys.argv[1]) as f:print(review(f,float(sys.argv[2])),'locked-state samples screened. Review scope waveforms separately.')
