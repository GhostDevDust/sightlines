"""Sightlines editor assets: master materials and the (empty) case level. Everything else is built at runtime
from Content/Data/<case>/case.json. Run with Tools/assets.ps1 (headless UnrealEditor-Cmd)."""
import unreal

MAT_DIR = "/Game/Sightlines/Materials"
MAP = "/Game/Sightlines/Maps/Lvl_Case"
eas = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def fresh(name):
    path = MAT_DIR + "/" + name
    if eas.does_asset_exist(path):
        eas.delete_asset(path)
    m = tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_skeletal_mesh", True)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    return m


def param(m, cls, name, default, x, y):
    e = mel.create_material_expression(m, cls, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", default)
    return e


def solid():
    """Plain colour: Color, Roughness, Metallic, Glow (emissive multiplier)."""
    m = fresh("M_Solid")
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    col = param(m, unreal.MaterialExpressionVectorParameter, "Color", unreal.LinearColor(0.8, 0.8, 0.8, 1), -600, -100)
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = param(m, unreal.MaterialExpressionScalarParameter, "Roughness", 0.75, -600, 100)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    me = param(m, unreal.MaterialExpressionScalarParameter, "Metallic", 0.0, -600, 200)
    mel.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC)
    glow = param(m, unreal.MaterialExpressionScalarParameter, "Glow", 0.0, -600, 300)
    em = E(unreal.MaterialExpressionMultiply, -300, 250)
    mel.connect_material_expressions(col, "", em, "A"); mel.connect_material_expressions(glow, "", em, "B")
    mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m); eas.save_loaded_asset(m)


def vertex_colour():
    """Base colour from vertex colour (terrain, streets, facades), Roughness param, two-sided off."""
    m = fresh("M_VertexColor")
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    vc = E(unreal.MaterialExpressionVertexColor, -700, 0)
    tint = param(m, unreal.MaterialExpressionVectorParameter, "Tint", unreal.LinearColor(1, 1, 1, 1), -700, -200)
    mul = E(unreal.MaterialExpressionMultiply, -400, -50)
    mel.connect_material_expressions(vc, "", mul, "A"); mel.connect_material_expressions(tint, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = param(m, unreal.MaterialExpressionScalarParameter, "Roughness", 0.85, -400, 200)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); eas.save_loaded_asset(m)


def vc_metal():
    """Vertex colour base, metallic from vertex alpha (blued steel, scope), rougher wood/leather."""
    m = fresh("M_VCMetal")
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    vc = E(unreal.MaterialExpressionVertexColor, -800, 0)
    mel.connect_material_property(vc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(vc, "A", unreal.MaterialProperty.MP_METALLIC)
    rw = param(m, unreal.MaterialExpressionScalarParameter, "RoughWood", 0.62, -800, 200)
    rm = param(m, unreal.MaterialExpressionScalarParameter, "RoughMetal", 0.32, -800, 300)
    lp = E(unreal.MaterialExpressionLinearInterpolate, -450, 220)
    mel.connect_material_expressions(rw, "", lp, "A"); mel.connect_material_expressions(rm, "", lp, "B")
    mel.connect_material_expressions(vc, "A", lp, "Alpha")
    mel.connect_material_property(lp, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m); eas.save_loaded_asset(m)


def level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if eas.does_asset_exist(MAP):
        eas.delete_asset(MAP)
    if not levels.new_level(MAP):
        raise RuntimeError("could not create " + MAP)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", unreal.load_class(None, "/Script/Sightlines.SLGameMode"))
    levels.save_current_level()


solid()
vertex_colour()
vc_metal()
level()
unreal.log_warning("sightlines assets built")
