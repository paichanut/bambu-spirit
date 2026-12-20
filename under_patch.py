"""3D view: the camera can go below the plate to look at the underside of the model. From below the plate is drawn as
its grid only, so it does not hide the model; the view cube gets a working Bottom face.
Run: python -I under_patch.py index.html"""
import io
import sys

path = sys.argv[1]
s = io.open(path, encoding='utf-8', newline='').read()
for old, new, n in (
        ("Math.max(.05,Math.min(1.5,V.pitch+", "Math.max(-1.5,Math.min(1.5,V.pitch+", 2),
        ("[[-1,1,-1],[1,1,-1],[1,-1,-1],[-1,-1,-1]],null]", "[[-1,1,-1],[1,1,-1],[1,-1,-1],[-1,-1,-1]],[0,-1.5]]", 1),
        ("gl.uniform3f(V.uc,.26,.28,.29);gl.drawArrays(gl.TRIANGLES,0,6);", "gl.uniform3f(V.uc,.26,.28,.29);if(V.pitch>=0)gl.drawArrays(gl.TRIANGLES,0,6);", 1)):
    assert s.count(old) == n, (old, s.count(old))
    s = s.replace(old, new)
io.open(path, 'w', encoding='utf-8', newline='').write(s)
print('applied; %d chars' % len(s))
