#!/usr/bin/env python3
"""Second standalone verifier for halving-line witnesses, by duality. Pure Python, exact rational arithmetic, standard library only.
Shares no code with the solver or with verify_halving.py.

usage: verify_halving_dual.py FILE [CLAIM]

Point (a,b) is mapped to the line y = a x - b. Points i,j (distinct abscissae) are collinear with k exactly when the dual
crossing of lines i,j lies on dual line k, and k is above/below the primal line exactly when the crossing is above/below dual line k.
Sweeping x from minus infinity to plus infinity gives a sequence of adjacent swaps of the vertical order; the crossing of i and j
has halving type exactly when the swap happens in the middle position(s). Points are first sheared so that no two share an abscissa.
Rejects: repeated points, a triple crossing (three collinear points), a swap that is not between neighbours."""
import sys
from fractions import Fraction
P=[]
with open(sys.argv[1]) as fh:
    for ln in fh:
        t=ln.split('#')[0].split()
        if t: a,b=t; P.append((int(a),int(b)))
n=len(P)
if len(set(P))<n or n<4: sys.exit('REJECT: repeated point or too few points')
K=2*max(abs(b) for _,b in P)+1
Q=[(K*a+b,b) for a,b in P]                       # shear (a,b) -> (K a + b, b): linear, orientation preserving since K > 0
if len({a for a,_ in Q})<n: sys.exit('REJECT: shear failed')
ev=[]
for i in range(n):
    for j in range(i):
        ev.append((Fraction(Q[i][1]-Q[j][1],Q[i][0]-Q[j][0]),i,j))
ev.sort()
order=sorted(range(n),key=lambda i:-Q[i][0])      # at x = minus infinity the largest slope is lowest
pos=[0]*n
for r,i in enumerate(order): pos[i]=r
count=[0]*(n-1); s=0
while s<len(ev):
    e=s
    while e<len(ev) and ev[e][0]==ev[s][0]: e+=1  # crossings with equal x: allowed only when they are disjoint
    seen=set()
    for _,i,j in ev[s:e]:
        if i in seen or j in seen: sys.exit(f'REJECT: three collinear points at slope {ev[s][0]}')
        seen|={i,j}
        if abs(pos[i]-pos[j])!=1: sys.exit('REJECT: swap between non neighbours')
        count[min(pos[i],pos[j])]+=1
        order[pos[i]],order[pos[j]]=j,i; pos[i],pos[j]=pos[j],pos[i]
    s=e
if order!=sorted(range(n),key=lambda i:Q[i][0]): sys.exit('REJECT: final order is not the reversal')
h=count[n//2-1] if n%2==0 else count[(n-3)//2]+count[(n-1)//2]
print(f'n={n} dual sweep: {len(ev)} swaps, reversal reached, no triple crossing')
print(f'halving lines = {h}')
if len(sys.argv)>2 and h!=int(sys.argv[2]): sys.exit(f'REJECT: claimed {sys.argv[2]}, found {h}')
print('ACCEPT')
