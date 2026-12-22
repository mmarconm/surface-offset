"""Closed shell conversion and containment from V4.2."""

import Part


def solidificar(casca):
    if not casca.isClosed() or not casca.isValid():
        raise ValueError("Casca aberta ou inválida. Confira as emendas.")
    solido = Part.makeSolid(casca.copy())
    if solido.Volume < 0:
        solido.reverse()
    if solido.ShapeType != "Solid" or not solido.isValid() or solido.Volume <= 1e-8:
        raise ValueError("A conversão não produziu um sólido válido com volume positivo.")
    return solido


def conter(exterior,interior):
    sobra = interior.cut(exterior)
    if not sobra.isNull():
        if not sobra.isValid():
            raise ValueError("Falha ao verificar a contenção do sólido.")
        volume = sum(abs(s.Volume) for s in sobra.Solids)
        if volume > 0.001:
            raise ValueError("O interior atravessa a carcaça em %.3f mm³. Sólido bloqueado." % volume)
    return interior
