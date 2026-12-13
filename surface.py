"""Exact rational circular profile along a cubic planar spiral approximation."""
from math import asin, ceil, cos, pi, sin
import cadquery as cq
import numpy as np
from scipy.interpolate import make_interp_spline
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_Sewing
from OCP.BRepLib import BRepLib
from OCP.Geom import Geom_BSplineSurface
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array1OfInteger,TColStd_Array1OfReal,TColStd_Array2OfReal
from OCP.gp import gp_Pnt

def _array(cls, xs):
    a=cls(1,len(xs))
    for i,v in enumerate(xs,1):a.SetValue(i,v)
    return a

def strand(c):
    n=max(16,ceil(c.turns*40))
    keys=np.linspace(0,c.stop,n+1)
    basis=[]
    for t in keys:
        (x,y),(tx,ty)=c.point_tangent(t)
        basis.append((x,y,ty,-tx))
    curve=make_interp_spline(keys,basis,k=3)
    ku,mu=np.unique(curve.t,return_counts=True)
    uk=_array(TColStd_Array1OfReal,ku.tolist())
    um=_array(TColStd_Array1OfInteger,mu.tolist())
    def surface(profile):
        nk=len(curve.c); nv=len(profile)
        poles=TColgp_Array2OfPnt(1,nk,1,nv)
        weights=TColStd_Array2OfReal(1,nk,1,nv)
        for i,(cx,cy,nx,ny) in enumerate(curve.c,1):
            for j,(r,z,w) in enumerate(profile,1):
                poles.SetValue(i,j,gp_Pnt(cx+nx*r,cy+ny*r,z));weights.SetValue(i,j,w)
        sk=_array(TColStd_Array1OfReal,[0.,1.])
        sm=_array(TColStd_Array1OfInteger,[nv,nv])
        geom=Geom_BSplineSurface(poles,weights,uk,sk,um,sm,3,nv-1,False,False)
        f=BRepBuilderAPI_MakeFace(geom,1e-7)
        if not f.IsDone():raise ValueError("Could not construct the strand surface")
        return f.Face()
    alpha=-asin(c.center_z/c.radius)
    beta=pi-alpha
    angles=np.linspace(alpha,beta,5)
    def q(t):return (c.radius*cos(t),c.center_z+c.radius*sin(t))
    sewing=BRepBuilderAPI_Sewing(1e-5)
    for lo,hi in zip(angles[:-1],angles[1:]):
        mid=(lo+hi)/2
        w=cos((hi-lo)/2)
        sewing.Add(surface([(*q(lo),1.),(c.radius*cos(mid)/w,c.center_z+c.radius*sin(mid)/w,w),(*q(hi),1.)]))
    if c.flat>1e-8:
        sewing.Add(surface([(-c.flat/2,0.,1.),(c.flat/2,0.,1.)]))
    for t in (0,c.stop):
        (x,y),(tx,ty)=c.point_tangent(t)
        def p(a):
            r,z=q(a);return cq.Vector(x+ty*r,y-tx*r,z)
        edges=[cq.Edge.makeThreePointArc(p(lo),p((lo+hi)/2),p(hi)) for lo,hi in zip(angles[:-1],angles[1:])]
        if c.flat>1e-8:edges.append(cq.Edge.makeLine(p(beta),p(alpha)))
        sewing.Add(cq.Face.makeFromWires(cq.Wire.assembleEdges(edges)).wrapped)
    sewing.Perform()
    shell=cq.Shape.cast(sewing.SewedShape())
    if len(shell.Shells())!=1 or sewing.NbFreeEdges()!=0:raise ValueError("Strand surfaces could not be stitched")
    solid=cq.Solid.makeSolid(shell.Shells()[0])
    BRepLib.OrientClosedSolid_s(solid.wrapped)
    return solid

