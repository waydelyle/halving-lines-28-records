#!/usr/bin/env python3
"""Standalone exact verifier for halving-line witnesses. Pure Python integers, standard library only.
Shares no code with the solver and uses a different algorithm.

usage: verify_halving.py FILE [CLAIM]      FILE holds one integer point "x y" per line.

Definition (n even): a line through two points with exactly (n-2)/2 points strictly on each side.
Definition (n odd):  a line through two points with (n-3)/2 and (n-1)/2 points strictly on its two sides.
General position (no three points collinear, all points distinct) is required and checked.

Method A: every one of the C(n,3) triples is tested with an integer determinant; side counts come from the signs.
Method B: rotational sweep. Around each point the directions are sorted exactly by half plane and cross product,
          and the count left of each directed line is found by a two pointer scan.
Both methods must agree on the count for every pair, otherwise the file is rejected."""
import sys
from functools import cmp_to_key
from itertools import combinations

def load(path):
    pts=[]
    for no,line in enumerate(open(path),1):
        s=line.split('#')[0].split()
        if not s: continue
        if len(s)!=2: raise SystemExit(f'REJECT: line {no} does not hold two integers')
        pts.append((int(s[0]),int(s[1])))
    return pts

def method_a(P):
    n=len(P); left={(i,j):0 for i,j in combinations(range(n),2)}; mind=None
    for i,j,k in combinations(range(n),3):
        (a,b),(c,d),(e,f)=P[i],P[j],P[k]
        D=a*(d-f)+c*(f-b)+e*(b-d)          # twice the signed area of the triangle i,j,k
        if D==0: raise SystemExit(f'REJECT: points {i},{j},{k} are collinear')
        if mind is None or abs(D)<mind: mind=abs(D)
        if D>0: left[i,j]+=1; left[j,k]+=1 # k is left of i to j, i is left of j to k, j is left of k to i
        else:   left[i,k]+=1               # j is left of i to k when the triangle is clockwise
    return left,mind

def method_b(P):
    n=len(P); out={}
    for i,(x,y) in enumerate(P):
        V=[(p-x,q-y,j) for j,(p,q) in enumerate(P) if j!=i]
        half=lambda v:0 if v[1]>0 or (v[1]==0 and v[0]>0) else 1
        def cmp(u,v):
            if half(u)!=half(v): return half(u)-half(v)
            c=u[0]*v[1]-u[1]*v[0]
            return -1 if c>0 else 1 if c<0 else 0
        V.sort(key=cmp_to_key(cmp)); m=len(V); e=0
        for s in range(m):
            if e<s: e=s
            while e+1<s+m:
                w=V[(e+1)%m]
                if V[s][0]*w[1]-V[s][1]*w[0]>0: e+=1
                else: break
            if i<V[s][2]: out[i,V[s][2]]=e-s
    return out

def main():
    P=load(sys.argv[1]); n=len(P)
    if n<4: raise SystemExit('REJECT: too few points')
    if len(set(P))!=n: raise SystemExit('REJECT: repeated point')
    A,mind=method_a(P); B=method_b(P)
    if A!=B: raise SystemExit('REJECT: the two counting methods disagree')
    want={(n-2)//2} if n%2==0 else {(n-3)//2,(n-1)//2}
    h=sum(v in want for v in A.values())
    print(f'n={n} general position OK, C(n,3)={n*(n-1)*(n-2)//6} determinants nonzero, min |det|={mind}, max |coordinate|={max(abs(c) for p in P for c in p)}')
    print(f'halving lines = {h}')
    if len(sys.argv)>2 and h!=int(sys.argv[2]): raise SystemExit(f'REJECT: claimed {sys.argv[2]}, found {h}')
    print('ACCEPT')
main()
