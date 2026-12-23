"""Pictures only: Cycles whitens the edge of anything that counts as metal; the hair does, the game's shader does not whiten it. Same look here as in the game."""
import bpy
def hairedge():
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
        if b and m.name.split('.')[0].endswith('Head') and b.inputs['Metallic'].is_linked:
            x = m.node_tree.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (1,1,1,1); x.inputs[7].default_value = (.12,.10,.08,1)
            m.node_tree.links.new(b.inputs['Metallic'].links[0].from_socket, x.inputs[0]); m.node_tree.links.new(x.outputs[2], b.inputs['Specular Tint'])
