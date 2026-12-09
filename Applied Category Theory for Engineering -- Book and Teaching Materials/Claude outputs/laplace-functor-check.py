import sympy as sp, random
s,t,tau,z=sp.symbols('s t tau z'); t=sp.Symbol('t',positive=True); tau=sp.Symbol('tau',positive=True)
random.seed(1)
def rnd(r,c): return sp.Matrix(r,c,lambda i,j: random.randint(-3,3))
def sysr(m,k,p): return (rnd(k,k),rnd(k,m),rnd(p,k),rnd(p,m))
def G(S,v=s):
    A,B,C,D=S; k=A.shape[0]
    return (D + C*(v*sp.eye(k)-A).inv()*B).applyfunc(sp.simplify) if k else D
def series(S1,S2):
    A1,B1,C1,D1=S1;A2,B2,C2,D2=S2
    A=sp.Matrix(sp.BlockMatrix([[A1,sp.zeros(A1.shape[0],A2.shape[0])],[B2*C1,A2]]))
    return (A, B1.col_join(B2*D1), (D2*C1).row_join(C2), D2*D1)
def par(S1,S2):
    return tuple(sp.diag(X,Y) for X,Y in zip(S1,S2))
# 1 functoriality
S1=sysr(2,3,2); S2=sysr(2,2,3); S3=sysr(3,2,1)
print("series:", (G(series(S1,S2))-G(S2)*G(S1)).applyfunc(sp.simplify)==sp.zeros(3,2))
print("assoc strict:", series(series(S1,S2),S3)==series(S1,series(S2,S3)))
print("parallel:", (G(par(S1,S2))-sp.diag(G(S1),G(S2))).applyfunc(sp.simplify)==sp.zeros(5,4))
# non-faithful: add an uncontrollable state
A,B,C,D=S1
S1b=(sp.diag(A,sp.Matrix([[7]])), B.col_join(sp.zeros(1,2)), C.row_join(sp.ones(2,1)), D)
print("unfaithful:", (G(S1b)-G(S1)).applyfunc(sp.simplify)==sp.zeros(2,2), S1b!=S1)
# 2 naturality: L(zero-state response) = G * L(u)
A=sp.Matrix([[0,1],[-2,-3]]);B=sp.Matrix([[0,1],[1,0]]);C=sp.Matrix([[1,0]]);D=sp.Matrix([[2,0]])
u=sp.Matrix([sp.exp(t)*sp.cos(2*t), t**2])
y=D*u+ (C*sp.exp(A*(t-tau))*B*u.subs(t,tau)).applyfunc(lambda e: sp.integrate(sp.expand(e),(tau,0,t)))
L=lambda v: v.applyfunc(lambda e: sp.laplace_transform(sp.expand(sp.simplify(e)),t,s,noconds=True))
print("naturality:", (L(y)-G((A,B,C,D))*L(u)).applyfunc(sp.simplify)==sp.zeros(1,1))
# 3 failure with initial state
x0=sp.Matrix([1,0]); y0=y+C*sp.exp(A*t)*x0
print("initial-state defect:", sp.simplify((L(y0)-G((A,B,C,D))*L(u))[0]), " = C(sI-A)^-1 x0:", sp.simplify((C*(s*sp.eye(2)-A).inv()*x0)[0]))
# 4 derivative rule on functions
f=sp.cos(3*t)+2
print("L(f')-sL(f) =", sp.simplify(sp.laplace_transform(sp.diff(f,t),t,s,noconds=True)-s*sp.laplace_transform(f,t,s,noconds=True)))
# 5 discrete time: z-transform, x+ = Ax+Bu, y=Cx+Du, x0=0, truncated power series in w=1/z
w=sp.symbols('w'); N=12
us=[sp.Matrix([random.randint(-3,3),random.randint(-3,3)]) for _ in range(N)]
x=sp.zeros(2,1); ys=[]
for n in range(N):
    ys.append(C*x+D*us[n]); x=A*x+B*us[n]
U=sum((us[n]*w**n for n in range(N)),sp.zeros(2,1)); Y=sum((ys[n]*w**n for n in range(N)),sp.zeros(1,1))
Gz=G((A,B,C,D),1/w)
d=sp.series(sp.simplify((Gz*U)[0]),w,0,N).removeO()-Y[0]
print("discrete naturality (mod w^N):", sp.expand(d)==0)
# 6 companion realisation of 1/d, d = 1 - e1 w - ... - ek w^k
e=[2,-1,3]; k=3
Ac=sp.zeros(k,k); Ac[0,:]=sp.Matrix([e]); 
for i in range(1,k): Ac[i,i-1]=1
Bc=sp.Matrix([1,0,0]); Cc=sp.Matrix([e]); Dc=sp.Matrix([[1]])
Gw=lambda S:(S[3]+w*S[2]*(sp.eye(S[0].shape[0])-w*S[0]).inv()*S[1]).applyfunc(sp.simplify)
d=1-sum(e[i]*w**(i+1) for i in range(k))
print("companion = 1/d:", sp.simplify(Gw((Ac,Bc,Cc,Dc))[0]-1/d)==0)
# 7 sum construction
def ssum(S1,S2): return (sp.diag(S1[0],S2[0]), S1[1].col_join(S2[1]), S1[2].row_join(S2[2]), S1[3]+S2[3])
T1=sysr(2,3,2); T2=sysr(2,2,2)
print("sum:", (Gw(ssum(T1,T2))-Gw(T1)-Gw(T2)).applyfunc(sp.simplify)==sp.zeros(2,2))
# 8 initial state = impulse on an extra input port: C(sI-A)^-1 x0 = G_fhat * (0, x0)
Ah=A; Bh=B.row_join(sp.eye(2)); Dh=D.row_join(sp.zeros(1,2))
print("impulse port:", sp.simplify((G((Ah,Bh,C,Dh))*sp.Matrix([0,0,1,0]))[0]-(C*(s*sp.eye(2)-A).inv()*x0)[0])==0)
# 9 discrete initial state defect  C (I - wA)^-1 x0
x=x0; ys0=[]
for n in range(N):
    ys0.append(C*x+D*us[n]); x=A*x+B*us[n]
Y0=sum((ys0[n]*w**n for n in range(N)),sp.zeros(1,1))
dd=sp.series(sp.simplify((Gz*U)[0]+(C*(sp.eye(2)-w*A).inv()*x0)[0]),w,0,N).removeO()-Y0[0]
print("discrete initial-state defect:", sp.expand(dd)==0)
