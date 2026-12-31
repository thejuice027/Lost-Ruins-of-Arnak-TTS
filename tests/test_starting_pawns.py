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


lua = LuaRuntime()
lua.globals().on_table = lua.table_from(ids('config.json', 'ObjectStates_order'))
lua.globals().spares = lua.table_from(ids('objects/MiscTokens.47fde4.json', 'ContainedObjects_order'))
lua.globals().rivals = lua.table_from(ids('objects/SoloComponents.cabb5b.json', 'ContainedObjects_order'))
lua.execute("""
Vector = function(...) return {...} end
""" + part('COLOR_LIST ', 'IDOL_SLOT_DATA ') + part('BAG_GUIDS ', 'DECK_ZONE_GUIDS ') +
    part('solo                        = {', 'soloStatus ') +
    part('local function rivalPawns()', 'function setupStartingResources()') + """
local placed, pieces = {}, {}
local function add(id)
  assert(not pieces[id], 'duplicate pawn '..id)
  pieces[id] = {
    setRotationSmooth = function() end,
    setPositionSmooth = function(p) placed[id] = p end,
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
    else assert(placed[id]==solo.pawnPositions[i]) end
  end
end
print('Passed two-figure tents, all four Captains and Explorers, older layouts and rival counts')
""")
