"""V4.2 normal sampling and shared vertex adjustment."""

import FreeCAD as App
import numpy as np
import Part


def vetor(p):
    return np.array([p.x, p.y, p.z])


def sample_edge(edge, count):
    """Only sample actual 3D curves. Keep original IDs for diagnostics."""
    try:
        return edge.discretize(Number=count)
    except Exception as error:
        raise ValueError(f"Cannot sample a {edge.Length:g} mm boundary. {error}") from error


def plano(f):
    # Mesmo uma B-spline plana pode ter a parametrização dobrada.
    pts = np.array([vetor(p) for e in f.Edges if not e.Degenerated
                    for p in sample_edge(e, 9)])
    if len(pts) < 3:
        raise ValueError("Face has no usable 3D boundary.")
    centro = pts.mean(axis=0)
    n = np.linalg.svd(pts-centro, full_matrices=False)[2][-1]
    if np.max(np.abs((pts-centro) @ n)) > 0.0001:
        return None
    uv = f.Surface.parameter(f.CenterOfMass)
    if abs((vetor(f.Surface.value(*uv))-centro) @ n) > 0.0001:
        return None
    return n if vetor(f.normalAt(*uv)) @ n > 0 else -n


def deslocar(forma, arestas, t, avisos, fixas):
    faces = forma.Faces
    planos = [plano(f) for f in faces]
    if any(planos[i] is None for i in fixas):
        raise ValueError("Selecione apenas faces planas para manter o plano original.")
    cantos = {}
    bordas = {}
    vertices = forma.Vertexes
    sinal = -1 if forma.Volume > 0 else 1
    registros = {}
    dados = {}
    for idx, e in enumerate(forma.Edges, 1):
        if e.Degenerated:
            continue
        adj = [i for i,f in enumerate(faces) if any(a.isSame(e) for a in f.Edges)]
        try:
            if len(adj) != 2:
                raise ValueError("precisa de duas faces vizinhas")
            N = max(28, min(180, int(e.Length / 0.7)))
            xyz = np.array([vetor(p) for p in sample_edge(e, N+1)])
            fixa = [i for i in adj if i in fixas]
            if len(fixa)>1:
                raise ValueError("As faces fixas devem ser separadas.")
            normais = []
            for i in adj:
                f = faces[i]
                if fixa and i != fixa[0]:
                    # A perpendicular no plano define o recuo 2D. A lateral
                    # serve apenas para escolher o lado interno.
                    n = planos[fixa[0]]
                    ns = np.cross(n,np.gradient(xyz,axis=0,edge_order=2))
                    ns /= np.maximum(np.linalg.norm(ns,axis=1,keepdims=True),1e-12)
                    meio = App.Vector(*xyz[N//2])
                    ref = vetor(f.normalAt(*f.Surface.parameter(meio)))
                    if ns[N//2] @ ref < 0:
                        ns *= -1
                elif planos[i] is not None:
                    ns = np.tile(planos[i], (N+1, 1))
                else:
                    ns = np.array([vetor(f.normalAt(*f.Surface.parameter(App.Vector(*p))))
                                   for p in xyz])
                    # Remover saltos locais de normal antes de calcular a bissetriz.
                    pad = np.pad(ns, ((3,3),(0,0)), mode="wrap" if e.isClosed() else "edge")
                    ns = np.array([np.median(pad[j:j+7],axis=0) for j in range(N+1)])
                    if not e.isClosed():
                        ns[0], ns[-1] = ns[1], ns[-2]
                    ns /= np.maximum(np.linalg.norm(ns,axis=1,keepdims=True),1e-9)
                normais.append(ns)
            if fixa:
                delta = normais[1-adj.index(fixa[0])]*sinal*t
                bordas[idx] = fixa[0]
            else:
                a,b = normais
                den = 1 + np.sum(a*b,axis=1,keepdims=True)
                if den.min() < 0.02:
                    raise ValueError("normais quase opostas")
                delta = (a+b)*(sinal*t/den)
                for _ in range(4):
                    delta[1:-1] = (delta[:-2]+2*delta[1:-1]+delta[2:])/4
            ends = []
            if not e.isClosed():
                for j in [0,-1]:
                    k = min(range(len(vertices)),key=lambda k:np.linalg.norm(vetor(vertices[k].Point)-xyz[j]))
                    ends.append(k)
                    if fixa:
                        cantos.setdefault(k,[]).append((fixa[0],delta[j]/t))
                    rec = registros.setdefault(k,{})
                    for i,ns in zip(adj,normais):
                        rec.setdefault(i,[]).append(ns[j])
            dados[idx] = (xyz, delta, ends)
        except Exception as erro:
            avisos.append("Edge%d — %s" % (idx, erro))
    nos = {}
    for k,rec in registros.items():
        if k in cantos:
            i = cantos[k][0][0]
            n = planos[i]
            M = np.array([v for _,v in cantos[k]])
            d = np.linalg.lstsq(M,np.full(len(M),t),rcond=0.001)[0]
            if np.linalg.norm(d)>5*t:
                raise ValueError("Canto muito agudo. Reduza o recuo ou revise o perfil.")
            nos[k] = vetor(vertices[k].Point)+d-n*(n@d)
            continue
        # Um só ponto por vértice. Regularização para faces quase tangentes.
        A = np.array([np.mean(v,axis=0) for v in rec.values()])
        A /= np.maximum(np.linalg.norm(A,axis=1,keepdims=True),1e-9)
        d = np.linalg.solve(A.T@A + 0.025*np.eye(3), sinal*t*A.sum(axis=0))
        for i in rec:
            n = planos[i]
            if n is not None:
                d += n*(sinal*t-n@d)
        nos[k] = vetor(vertices[k].Point)+d
    curvas = []
    for e in arestas:
        idx = next(i for i,a in enumerate(forma.Edges,1) if a.isSame(e))
        if idx not in dados:
            continue
        xyz,delta,ends = dados[idx]
        pts = xyz+delta
        for k,j in zip(ends,[0,-1]):
            # Distribuir a correção ao longo do arco, sem dobrar a última amostra.
            s = np.linspace(0,1,len(pts))
            if j == -1:
                s = 1-s
            u = np.minimum(1,s*e.Length/min(e.Length*0.48,max(8*t,8)))
            pts += ((1-u)**2*(1+2*u))[:,None]*(nos[k]-pts[j])
            pts[j] = nos[k]
        if idx in bordas:
            n = planos[bordas[idx]]
            origem = vetor(faces[bordas[idx]].Vertexes[0].Point)
            pts -= np.outer((pts-origem)@n,n)
            if ends and abs(e.Length-np.linalg.norm(xyz[-1]-xyz[0])) < 1e-6:
                curvas.append(Part.makeLine(App.Vector(*pts[0]),App.Vector(*pts[-1])))
                continue
        spline = Part.BSplineCurve()
        pontos = [App.Vector(*p) for p in pts]
        if e.isClosed():
            spline.interpolate(Points=pontos[:-1], PeriodicFlag=True)
        else:
            spline.interpolate(Points=pontos)
        curvas.append(spline.toShape())
    return curvas
