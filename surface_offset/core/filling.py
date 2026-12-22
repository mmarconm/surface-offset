"""V4.2 inner face reconstruction, used only by Offset Normals."""

import numpy as np
import Part

from .normals import sample_edge, vetor


def guias(face, distancia):
    # Distribuição por distância física, mesmo para superfícies recortadas.
    contorno = np.array([vetor(p) for e in face.Edges if not e.Degenerated
                         for p in sample_edge(e, max(10,int(e.Length)+1))])
    candidatos = []
    u0,u1,v0,v1 = face.ParameterRange
    for u in np.linspace(u0,u1,32)[1:-1]:
        for v in np.linspace(v0,v1,32)[1:-1]:
            u,v = float(u),float(v)
            if face.isPartOfDomain(u,v):
                p = face.valueAt(u,v)
                candidatos.append((p,u,v))
    if not candidatos:
        return
    xyz = np.array([vetor(a[0]) for a in candidatos])
    dist = np.array([np.min(np.sum((contorno-p)**2,axis=1)) for p in xyz])
    dist[dist < max(2.0,abs(distancia)*2.1)**2] = 0
    for _ in range(min(95,max(12,int(face.Area/85)))):
        k = int(np.argmax(dist))
        if dist[k] < 3.0**2:
            break
        p,u,v = candidatos[k]
        yield p + face.normalAt(u,v)*distancia
        dist = np.minimum(dist,np.sum((xyz-xyz[k])**2,axis=1))


def preencher(face, borda, distancia, avisos, nome):
    try:
        plana = Part.Face(borda)
        if isinstance(plana.Surface,Part.Plane) and plana.isValid() and plana.Area > 1e-8:
            return plana
    except Exception:
        pass
    try:
        construtor = Part.BRepOffsetAPI.MakeFilling()
        construtor.setApproxParam(10,20)
        construtor.setResolParam(3,25,3,False)
        for aresta in borda.OrderedEdges:
            construtor.add(aresta, 0)
        for ponto in guias(face,distancia):
            construtor.add(ponto)
        construtor.build()
        if construtor.isDone():
            nova = construtor.shape()
            if nova.isValid() and len(nova.Faces)==1:
                return nova.Faces[0]
    except Exception as erro:
        avisos.append(nome + ' — MakeFilling: ' + str(erro))
    nova = Part.makeFilledFace(borda.OrderedEdges)
    avisos.append(nome+" preenchida apenas pelo contorno. Confira a curvatura.")
    return nova


def boundary(face, originals, curves):
    if len(face.Wires) != 1:
        raise ValueError("Face has holes or multiple boundaries.")
    limits = []
    for edge in face.OuterWire.OrderedEdges:
        if edge.Degenerated:
            continue
        index = next(k for k, source in enumerate(originals) if source.isSame(edge))
        limits.append(curves[index])
    groups = Part.sortEdges(limits)
    if len(groups) != 1:
        raise ValueError("Disconnected boundary.")
    wire = Part.Wire(groups[0])
    if not wire.isClosed():
        raise ValueError("Open boundary.")
    return wire


def superficies(forma, curvas, t, avisos, fixed=()):
    originais = [edge for edge in forma.Edges if not edge.Degenerated]
    if len(originais) != len(curvas):
        raise ValueError("Faltam curvas para montar as faces.")
    # Validate preserved openings before spending time on curved patches.
    for number in fixed:
        try:
            rim = Part.Face(boundary(forma.Faces[number-1], originais, curvas))
            rim.check()
            if not rim.isValid() or rim.Area <= 1e-8:
                raise ValueError("Invalid planar opening.")
        except Exception as error:
            raise ValueError(
                f"Face{number}: invalid opening at {t:g} mm. Check scale or reduce offset. {error}"
            ) from error
    resultado = []
    for i,face in enumerate(forma.Faces,1):
        nome = "Face%d" % i
        try:
            borda = boundary(face, originais, curvas)
            nova = preencher(face,borda,-t if forma.Volume>0 else t,avisos,nome)
            if not nova.isValid() or nova.Area<=1e-8:
                raise ValueError("superfície inválida")
            resultado.append(nova)
        except Exception as erro:
            avisos.append(nome+" sem superfície — "+(str(erro) or repr(erro)))
    if not resultado:
        return None
    if len(resultado)==len(forma.Faces):
        try:
            costura = Part.makeCompound(resultado)
            costura.sewShape()
            if len(costura.Shells)==1:
                casca = costura.Shells[0]
                if len(casca.Faces)==len(resultado) and casca.isClosed() and casca.isValid():
                    return casca
        except Exception as erro:
            avisos.append('Sewing: ' + str(erro))
    avisos.append("Superfícies separadas. A costura fechada não foi confirmada.")
    return Part.makeCompound(resultado)
