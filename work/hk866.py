"""Encode the tested 41-frame sweep using the local PC Attack3 container."""
import hashlib
import struct as st
import numpy as np
import native_gh as ng
from native_gh import clip, unpack
from pose_eval import names, parents, fk, decode


def pack(fmt, *values):
    return st.pack('<' + fmt, *values)


def encode(src):
    assert src['names']==names and tuple(src['parents'])==parents
    tr=np.array(src['translations']);Q=np.array(src['xyzw'])
    N=len(tr);dur=(N-1)/30
    assert N==41 and np.isfinite(tr).all() and np.allclose(np.linalg.norm(Q,axis=-1),1)
    masks=bytearray();body=bytearray()
    def pad():body.extend(bytes(-len(body)%4))
    def header():
        body.extend(pack('HB',N-1,1)+bytes([0,*range(N),N-1]))
    def quat(q):
        k=int(abs(q).argmax());c=np.rint(np.delete(q,k)*(2047*np.sqrt(2))+2047).astype(int)
        assert min(c)>=0 and max(c)<=4094
        return (sum(int(i)<<(12*j) for j,i in enumerate(c))+(k<<36)+(int(q[k]<0)<<38)).to_bytes(5,'little')
    for i in range(65):
        t=tr[:,i];q=Q[:,i];dynamic=np.ptp(t,axis=0)>1e-5
        posmask=sum((16 if dynamic[j] else int(abs(t[0,j])>1e-6))<<j for j in range(3))
        varied=np.ptp(q,axis=0).max()>1e-6
        rotmask=240 if varied else sum(int(abs(q[0,j]-(j==3))>1e-6)<<j for j in range(4))
        masks.extend([69,posmask,rotmask,0])
        if dynamic.any():header();pad()
        samples=[]
        for j,x in enumerate(t.T):
            if dynamic[j]:
                body.extend(pack('ff',x.min(),x.max()));samples.append(np.rint((x-x.min())/np.ptp(x)*65535))
            elif posmask&(1<<j):body.extend(pack('f',x[0]))
        if samples:body.extend(np.array(samples).T.astype('<u2').tobytes());pad()
        if varied:header();body.extend(b''.join(map(quat,q)))
        elif rotmask:body.extend(quat(q[0]))
        pad()
    payload=masks+body
    # All offsets below belong to one exact game archive entry.
    old=clip(830)
    assert hashlib.sha256(old).hexdigest() == '05410b9aeb3f1513dc042e4dcd0cdfbf908d408d68a58a74eaf931df654edb4f'
    p,l,g,v,r,e,end=st.unpack_from('<7I',old,228)
    d,f,t=unpack(830)
    assert f[456]==3424 and t['hkaDefaultAnimatedReferenceFrame']==15600 and not any(d[15696:16288])
    a=bytearray(d[:3424]);st.pack_into('<f',a,324,dur);st.pack_into('<I',a,360,N)
    st.pack_into('<I',a,3408,len(payload))
    payload.extend(bytes(-len(payload)%16))
    st.pack_into('<II',a,464,len(payload),len(payload)|0x80000000)
    events=[x['Time'] for x in src['events'] if x['Code']==100]
    for j,value in enumerate([.00001,.00001,.32,.407,events[0],.49,events[1],1.14]):st.pack_into('<f',a,2048+16*j,value)
    # Resize the reference frames and relocate section pointers and fixups.
    a.extend(payload);delta=len(a)-15600
    a.extend(d[15600:15696]);st.pack_into('<f',a,15600+delta+64,dur);st.pack_into('<II',a,15600+delta+80,N,N|0x80000000)
    a.extend(bytes(16*N));a.extend(d[16288:])
    move=lambda x:x+(delta if x>=15600 else 0)+(64 if x>=16288 else 0)
    shift=len(a)-l
    assert shift==delta+64
    buf=bytearray(old[:p])+a+old[p+l:]
    st.pack_into('<6I',buf,232,*[n+shift for n in [l,g,v,r,e,end]])
    for start,stop,size,inds in [(l,g,8,[0,4]),(g,v,12,[0,8]),(v,r,12,[0])]:
        for i in range(p+start+shift,p+stop+shift-size+1,size):
            if buf[i:i+4]==b'\xff'*4:break
            for off in inds:st.pack_into('<I',buf,i+off,move(st.unpack_from('<I',buf,i+off)[0]))
    return buf


def test(file, src):
    from unittest.mock import patch
    with patch.object(ng, 'clip', lambda j: file.read_bytes() if j == -1 else clip(j)):
        verify_frames(src)


def verify_frames(src):
    tr=np.array(src['translations'])
    Q=np.array(src['xyzw'])
    N=len(tr)
    d,f,t=unpack(-1);a=t['hkaDefaultAnimatedReferenceFrame']
    assert f[a+72]==a+96 and t['hkaAnimationBinding']==a+96+16*N
    assert all(0<=i<len(d) for i in list(f)+list(f.values())+list(t.values()))
    X=decode(-1);ref=fk(tr,Q)
    werr=np.linalg.norm(X[:,:,:3,3]-ref[:,:,:3,3],axis=2)
    print('Maximum joint error', werr.max())
    assert werr.max()<.35
