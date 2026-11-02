import sys,json,numpy as np,bpy,bmesh
from pathlib import Path
ROOT=Path(sys.argv[sys.argv.index('--')+1])
exec((ROOT/'scripts/diagnose_hand_refinement.py').read_text(encoding='utf-8-sig').split('options=')[0],globals())
text=(ROOT/'scripts/render_hand_contacts.py').read_text().replace("ROOT/'work/hw-animation/al_hands/al_hands.blend'","ROOT/'work/hand-fk-contact-U.blend'").replace("'reports/hand-contacts'","'reports/hand-contacts-fk-U-handle-only'")
insert="""
 handle_faces={'L':{13,14,67,68,91,92,104,145},'R':{98,99,100,137,138,141,142,197}}[side]
 equipment_meshes=sorted((o for o in objs if o.type=='MESH'),key=lambda o:int(o.name.split('-')[1].split('.')[0]))
 for i,o in enumerate(equipment_meshes):
  if i:o.hide_render=True;continue
  bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in handle_faces],context='FACES');bm.to_mesh(o.data);bm.free()
"""
text=text.replace(" scene.world=bpy.data.worlds.new('ContactWorld')",insert+" scene.world=bpy.data.worlds.new('ContactWorld')")
text=text.replace("views=((28,-35,24),(28,35,-20)) if side=='L' else ((28,35,25),(28,35,-20))","views=((35,-30,18),(-20,30,-10),(35,30,-18),(-20,-30,10))")
text=text.replace("camera.data.ortho_scale=38","camera.data.ortho_scale=29")
text=text.replace("print('HAND_CONTACT_REFERENCES_RENDERED')",''' # Explicit isolated thumb + true handle diagnostic, other hand faces removed.
 hand=next(o for o in scene.objects if o.type=='MESH' and not o.hide_render and o not in objs)
 thumb={0x19,0x21,0x2b} if side=='L' else {0x1a,0x22,0x2c};weights=batch[side]['source_weights']
 ids={i for i,w in enumerate(weights) if sum(v for n,v in w.items() if int(n[2:],16) in thumb)>.15}
 bm=bmesh.new();bm.from_mesh(hand.data);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[f for f in bm.faces if not any(v.index in ids for v in f.verts)],context='FACES');bm.to_mesh(hand.data);bm.free()
 for i,where in enumerate(views):
  camera.location=where;camera.rotation_euler=(Vector((8,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
  scene.render.filepath=str(OUT/(side+'-isolated-thumb-handle-'+str(i)+'.png'));bpy.ops.render.render(write_still=True)
print('PAD_HANDLE_CONTACT_RENDERED')''')
exec(compile(text,'handle-pad-render','exec'),globals())
