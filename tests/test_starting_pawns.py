"""Check the starting table, Captain, Explorer and Red rival against real pawn GUIDs."""
import json
from pathlib import Path

from lupa.lua52 import LuaRuntime

root = Path(__file__).resolve().parents[1]
script = (root / 'src/Global.ttslua').read_text(encoding='utf8')


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


def ids(path, key):
    names = json.loads((root / path).read_text(encoding='utf8'))[key]
    return {name.split('.')[-1]: True for name in names if 'Archaeologist.' in name}


models = list((root / 'objects').rglob('*Archaeologist.*.json'))
assert len(models) == 15
for model in models:
    transform = json.loads(model.read_text(encoding='utf8'))['Transform']
    assert (transform['scaleX'], transform['scaleY'], transform['scaleZ']) == (2.2, 2.2, 8)
    if model.parent == root / 'objects':
        assert abs(transform['posY'] - 2.574452) < 0.001


lua = LuaRuntime()
lua.globals().on_table = lua.table_from(ids('config.json', 'ObjectStates_order'))
lua.globals().spares = lua.table_from(ids('objects/MiscTokens.47fde4.json', 'ContainedObjects_order'))
lua.globals().rivals = lua.table_from(ids('objects/SoloComponents.cabb5b.json', 'ContainedObjects_order'))
lua.execute("""
Vector = function(x,y,z) return {x,y,z,x=x,y=y,z=z} end
local faceup=Vector(0,180,0)
local BoardSpaces={}
local hits={}
local Physics={cast=function(args)
  assert(args.type==1 and args.direction[2]==-1 and args.origin[2]>1.6)
  return hits
end}
""" + part('COLOR_LIST ', 'IDOL_SLOT_DATA ') + part('BAG_GUIDS ', 'DECK_ZONE_GUIDS ') +
    part('solo                        = {', 'soloStatus ') +
    part('function BoardSpaces.pawnLanding(', "-- The Captain's specialist space") +
    part('local function rivalPawns()', 'function setupStartingResources()') +
    part('function rivalMovePawn(', 'local function readRivalStack(') + """
local function recall()
""" + part('  -- return pawns and TOKEN_GUIDS', '    -- snack token handling for Explorer') + """
  end
end
local placed, pieces = {}, {}
local function stop(v) assert(v[1]==0 and v[2]==0 and v[3]==0) end
local function add(id)
  assert(not pieces[id], 'duplicate pawn '..id)
  pieces[id] = {
    getBoundsNormalized = function() return {size={y=2.088},offset={y=0}} end,
    setVelocity=stop,setAngularVelocity=stop,
    setRotationSmooth = function(r,c) assert(r==faceup and c==false) end,
    setPositionSmooth = function(p,c) assert(c==false) placed[id] = p end,
    destruct = function() pieces[id] = nil end
  }
end
local function bag(stock)
  return {takeObject=function(args)
    assert(stock[args.guid], 'wrong bag for '..args.guid)
    add(args.guid)
    placed[args.guid] = args.position
  end}
end
local misc, soloBag = bag(spares), bag(rivals)
function getObjectFromGUID(id)
  if id == BAG_GUIDS.solo then return soloBag end
  return pieces[id]
end
local function reset(old)
  placed, pieces = {}, {}
  for id in pairs(on_table) do add(id) end
  if old then for id in pairs(spares) do add(id) end end
end
for _,color in ipairs(COLOR_LIST) do
  local seat = PLAYER_VARS[color]
  local a,b,c = table.unpack(seat.pawns)
  assert(on_table[a] and on_table[b] and not on_table[c] and spares[c])
  for _,old in ipairs({false,true}) do
    for _,state in ipairs({9,1,5,8}) do
      reset(old)
      options = {playerBoards={[color]=state}}
      setupArchaeologists(color,misc)
      assert(pieces[a] and (pieces[b] ~= nil) == (state ~= 5))
      assert((pieces[c] ~= nil) == (state == 1))
      if state == 1 and not old then
        local p = seat.pawnPositions[3]
        assert(placed[c][1] == p[1] and placed[c][3] == p[3])
        assert(placed[c].y>2.574452 and placed[c].y<2.64)
      end
      seatedPlayerColors={color}
      recall()
      for i,id in ipairs(seat.pawns) do
        if pieces[id] then
          local p=seat.pawnPositions[i]
          assert(placed[id].x==p[1] and placed[id].z==p[3])
          assert(placed[id].y>2.574452 and placed[id].y<2.64)
        end
      end
    end
  end
end
for _,chapter in ipairs({0,1,6}) do
  reset(false)
  options = {solo=true,campaign=chapter>0,chapter=chapter}
  setupArchaeologists('Red',misc)
  for i,id in ipairs(solo.pawns) do
    if chapter==6 and i==6 then assert(not pieces[id])
    else
      local p=solo.pawnPositions[i]
      assert(placed[id].x==p[1] and placed[id].z==p[3] and placed[id].y>2.54 and placed[id].y<2.61)
    end
  end
end
-- Ignore a passing pawn and a held card. Land upright above the overlay,
-- even when the pawn's collider is off center or it started on its side.
local function hit(y,tag,held)
  return {point={y=y},normal={y=1},hit_object={held_by_color=held,hasTag=function(t)return t==tag end}}
end
local first=solo.pawns[1]
pieces[first].getBoundsNormalized=function()return {size={y=2.4},offset={y=0.1}} end
hits={hit(2,'pawn'),hit(1.9,'card','Blue'),hit(1.64,'site1'),hit(1.53,'MainBoard')}
soloStatus={pawnsOut=0}
local site=Vector(-10,1.6,3)
assert(rivalMovePawn(site) and soloStatus.pawnsOut==1)
assert(placed[first].x==-10 and placed[first].z==3 and site.y==1.6)
assert(math.abs(placed[first].y-(1.64+1.1+0.04))<0.001)
seatedPlayerColors={'Red'}
hits={hit(1.48,'table')}
recall()
assert(math.abs(placed[first].y-(1.48+1.1+0.04))<0.001)
print('Passed two-figure tents, all four Captains and Explorers, older layouts and rival counts')
""")
