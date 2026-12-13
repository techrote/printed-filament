"""Parametric single-strand spiral. Lengths in millimetres."""
from dataclasses import dataclass
from math import acos, asinh, ceil, cos, hypot, isfinite, pi, sin, sqrt
from pathlib import Path
import argparse, json

@dataclass(frozen=True)
class Coil:
    od: float = 232.0
    id: float = 80.0
    diameter: float = 1.8
    flat: float = 0.6
    gap: float = 0.6
    ear_od: float = 4.0
    ear_id: float = 2.7
    ear_height: float = 1.0
    ears: bool = True

    def __post_init__(self):
        for k, v in vars(self).items():
            if k == "ears":
                if type(v) is not bool: raise ValueError("ears must be true or false")
            elif type(v) not in (int,float) or not isfinite(v):
                raise ValueError(f"{k} must be a finite number")
        if not (5 <= self.id < self.od <= 420): raise ValueError("Use 5 ≤ ID < OD ≤ 420 mm")
        if not (0.6 <= self.diameter <= 4): raise ValueError("Use a strand diameter between 0.6 and 4 mm")
        if not (0 <= self.flat < self.diameter): raise ValueError("Bed flat must be narrower than the strand")
        if not (0.15 <= self.gap <= 8): raise ValueError("Use a turn gap between 0.15 and 8 mm")
        if not (.5 <= self.turns <= 60): raise ValueError("Use a radial span giving 0.5–60 turns")
        if self.ears:
            if not (1.5 <= self.ear_od <= 12 and .4 <= self.ear_id < self.ear_od and
                    .35 <= self.ear_wall <= 2.5):
                raise ValueError("The ear bore must leave a 0.35–2.5 mm radial wall")
            if not (.2 <= self.ear_height <= self.height):
                raise ValueError("Ear height must be between 0.2 mm and strand height")
            if self.id < self.ear_od * 2 + self.diameter:
                raise ValueError("Increase the coil ID to leave room for the inner ear")

    @property
    def radius(self): return self.diameter / 2
    @property
    def start(self): return self.id / 2 + self.radius
    @property
    def end(self): return self.od / 2 - self.radius
    @property
    def pitch(self): return self.diameter + self.gap
    @property
    def b(self): return self.pitch / (2*pi)
    @property
    def stop(self): return (self.end - self.start) / self.b
    @property
    def turns(self): return self.stop / (2*pi)
    @property
    def center_z(self): return sqrt(self.radius**2 - (self.flat/2)**2)
    @property
    def height(self): return self.radius + self.center_z
    @property
    def ear_wall(self): return (self.ear_od - self.ear_id) / 2
    @property
    def area(self):
        r, a = self.radius, self.center_z
        return pi*r*r - (r*r*acos(min(1,a/r)) - a*self.flat/2)
    @property
    def ratio(self): return self.area/(pi*(1.75/2)**2)
    @property
    def length(self):
        b=self.b
        def fn(r): return (r*hypot(r,b)+b*b*asinh(r/b))/(2*b)
        return fn(self.end)-fn(self.start)

    def point_tangent(self,t):
        r=self.start+self.b*t
        x,y=r*cos(t),r*sin(t)
        dx,dy=self.b*cos(t)-r*sin(t),self.b*sin(t)+r*cos(t)
        n=hypot(dx,dy)
        return (x,y),(dx/n,dy/n)

    def ear_centers(self):
        if not self.ears:return []
        out=[]
        for angle,sign in ((0,-1),(self.stop,1)):
            (x,y),(tx,ty)=self.point_tangent(angle)
            # Clockwise tangent normal points outwards. Attach inner ear inwards.
            offset=self.ear_od/2-self.ear_wall/2
            advance=min(.28,self.ear_wall*.42)*sign
            out.append((x+sign*ty*offset+tx*advance,y-sign*tx*offset+ty*advance))
        return out

    def metrics(self):
        ear_r=self.ear_od/2
        envelope=max([self.od/2]+[hypot(x,y)+ear_r for x,y in self.ear_centers()])*2
        return dict(area=self.area, ratio=self.ratio, flow=100/self.ratio,
                    strand_height=self.height, turns=self.turns, length_mm=self.length,
                    mass_pla_g=self.length*self.area*.00124, ear_wall=self.ear_wall,
                    envelope_diameter_mm=envelope)

def build(c):
    import cadquery as cq
    V=cq.Vector
    from surface import strand
    coil=strand(c)
    if len(coil.Solids())!=1:
        raise ValueError("CAD kernel did not create a continuous strand")
    for x,y in c.ear_centers():
        disk=cq.Solid.makeCylinder(c.ear_od/2,c.ear_height,V(x,y,0))
        bore=cq.Solid.makeCylinder(c.ear_id/2,c.ear_height+.02,V(x,y,-.01))
        # Trim within the ear height only; the rest of the full-height strand is left alone.
        coil=coil.fuse(disk).cut(bore)
    coil=coil.clean()
    bbox=coil.BoundingBox()
    if len(coil.Solids())!=1 or not coil.isValid() or abs(bbox.zmin)>.003 or abs(bbox.zlen-c.height)>.004:
        raise ValueError("Ear join, bed plane or shell check failed. Try changing the ear geometry or gap.")
    return coil

def export(c, output):
    import cadquery as cq
    shape=build(c)
    cq.exporters.export(shape,str(output),"STEP",opt={"write_pcurves":False})
    return shape

def main():
    p=argparse.ArgumentParser(description=__doc__)
    d=Coil()
    for name in ("od","id","diameter","flat","gap","ear_od","ear_id","ear_height"):
        p.add_argument("--"+name.replace("_","-"),type=float,default=getattr(d,name))
    p.add_argument("--no-ears",action="store_true")
    p.add_argument("--output",type=Path,default=Path("printed-filament.step"))
    p.add_argument("--metrics-only",action="store_true")
    args=vars(p.parse_args())
    out=args.pop("output"); metrics=args.pop("metrics_only"); args["ears"]=not args.pop("no_ears")
    try:
        c=Coil(**args)
        print(json.dumps(c.metrics(),indent=2),flush=True)
        if not metrics:
            s=export(c,out)
            print(f"Wrote {out} ({out.stat().st_size:,} bytes; {len(s.Solids())} solid)")
    except ValueError as e:
        p.error(str(e))
if __name__=="__main__": main()

