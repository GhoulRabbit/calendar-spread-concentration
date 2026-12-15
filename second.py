"""Independent outer certificates from the published cells.

This uses only spread counts and their sum for the extra count restrictions.
It tests all exceptional-list sizes, without the convexity shortcut.
"""

from itertools import product
from decimal import Decimal
from math import ceil,floor

from audit import recompute


def ordered(n):
    q,r = divmod(n,4)
    return [q+1]*r + [q]*(4-r)


def independent(row,strict=False,radius="0.05"):
    l,u,b = recompute(row,strict,radius)
    oi=int(row[2])
    def rng(cell):
        lo = (Decimal(cell)-Decimal(radius))*oi / 100
        hi = (Decimal(cell)+Decimal(radius))*oi / 100
        return (floor(lo)+1,ceil(hi)-1) if strict else (ceil(lo),floor(hi))
    s = [[rng(c) for c in row[34+i:42:2]]for i in range(2)]
    z=[int(row[j]) for j in (5,8,11,14)]
    cols=[row[j] for j in (22,25,28,31)]
    choices=[([int(c)]if c!="." else (range(1,min(3,n)+1) if n else [0]))for n,c in zip(z,cols)]
    positive=int(row[32])+int(row[33])-int(row[19])
    lower=[];upper=[]
    for y in product(*choices):
        if sum(y)!=positive:continue
        lower.append(max(ceil(Decimal(a)/n)for a,n in zip(z,y)if n))
        for c in range(4):
            if not y[c]:continue
            lim=z[c]-y[c]+1
            for j in range(4):
                if c==j or y[j]not in (1,2,3): continue
                for _,gross,x4,x8 in s:
                    must = x4[0]+sum(ordered(x8[0]-x4[0])[:3-y[j]])
                    lim=min(lim,gross[1]-z[j]-must)
            upper.append(lim)
    l=max(l,min(lower))
    u=min(u,max(upper))

    d=[g[0]-x[1] for g,_,x,_ in s]
    c=[w[1]-g[0] for g,w,_,_ in s]
    t=[ordered(max(0,v[0]-x[1])) for _,_,x,v in s]
    baseline=sum(z)-sum(g[1]-v[0]for _,g,_,v in s)
    allowed_m=[];allowed_slack=[]
    for n in product(range(5),repeat=2):
        need=[d[i]+n[i]*t[i][0] for i in (0,1)]
        if n==(0,0)and any(d[i]>c[1-i]for i in range(2)):continue
        add=[]
        valid=True
        for i in (0,1):
            requirements=[]
            for m in range(n[i],min(4,sum(n))+1):
                short=need[i]-c[1-i]+sum(t[1-i][:m])
                if m:
                    requirements.append(-(-short//m))
                elif short<=0:
                    requirements.append(0)
            if not requirements:
                valid=False
                break
            add.extend([-(-need[i]//4),min(requirements)])
        if valid:allowed_m.append(max(add))
        costs=[]
        for i in (0,1):
            costs.append(need[i]-sum([c[i]//4]*n[i]+[c[1-i]//4]*(4-n[i])))
        allowed_slack.append(max(0,*costs))
    return max(l,min(allowed_m)),u,max(b,baseline+min(allowed_slack))
