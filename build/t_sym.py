import sys, os; sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0,HERE)
from core import *; from cast import CAST
ID=sys.argv[-1]; clear(); B=make_body(CAST[ID]); P=B.P; body=B.body; idx=np.nonzero(body)[0]; kd=KDTree(len(idx)); [kd.insert(Vector(P[i]),k) for k,i in enumerate(idx)]; kd.balance()
head=idx[(P[idx,2]>B.chin[2]-.02)]; mi=np.array([idx[kd.find(Vector((-P[i,0],P[i,1],P[i,2])))[1]] for i in head]); d=np.linalg.norm(P[mi]*(-1,1,1)-P[head],axis=1); print('LOG base head asymmetry max %.5f mean %.5f'%(d.max(),d.mean()))
for a,D in B.D.items():
    if a.endswith(('_L','_R')): continue
    e=np.linalg.norm(D[mi]*(-1,1,1)-D[head],axis=1); print('LOG %-10s max move %.4f asym max %.4f'%(a,np.linalg.norm(D[head],axis=1).max(),e.max()))
