"""Exercise player placement and clockwise play against the table's object templates."""
from pathlib import Path
import json

from lupa.lua52 import LuaRuntime

root = Path(__file__).resolve().parents[1]
src = (root / "src/Global.ttslua").read_text(encoding="utf8")
api = (root / "src/playermat/PlayermatApi.ttslua").read_text(encoding="utf8")


def part(start, end):
    i = src.index(start)
    return src[i:src.index(end, i)]


# Read the actual zones, equipment, hands and mat deck snaps. Only the live
# transform changes are simulated. TTS rebuilds Lua state when loading a save.
objects = {}
parts = {}
for path in (root / "objects").glob("*.json"):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    t = data["Transform"]
    parts[data["GUID"]] = t
    if abs(t["posX"]) < 30:
        continue
    objects[data["GUID"]] = dict(t, name=data["Nickname"], hand=data.get("FogColor"),
                                  kind=data["Name"])
    if data["Nickname"] == "Base":
        snap, = [pt for pt in data["AttachedSnapPoints"] if not pt.get("Tags")]
        objects[data["GUID"]]["deck"] = snap["Position"]["x"] * t["scaleX"]


surface = parts["4ee1f2"]
half_depth = surface["scaleZ"] * 18
assert abs(surface["posZ"] + half_depth - 50.4) < 0.001
bottom = surface["posZ"] - half_depth
assert abs(bottom + 61.2) < 0.001
assert abs(parts["bd69bd"]["posZ"] - (bottom - 4.12)) < 0.001
for guid in ("c8edca", "35b95f", "393bf7"):
    assert abs(parts[guid]["posZ"] - (surface["posZ"] + half_depth - 18)) < 0.001
for guid in ("9f95fd", "5af8f2"):
    assert parts[guid]["scaleX"] == surface["scaleZ"] and parts[guid]["posZ"] == surface["posZ"]
for guid in ("afc863", "f938a2", "12c65e"):
    assert abs(parts[guid]["posZ"] - (bottom + 18)) < 0.001
snaps = json.loads((root / "modsettings/SnapPoints.json").read_text(encoding="utf8"))
assert sorted(pt["Position"]["z"] for pt in snaps if "tent" in pt.get("Tags", [])) == [-21.5, -21.5, 24.5, 24.5]

lua = LuaRuntime()
# The assignment stays the same even when Hotseat needs an intermediate handoff.
lua.execute("""
local TEST_VARS, options, Time, Player, PLAYER_VARS = {}, {}, {time=0}, {}, {}
local COLOR_LIST = {'Blue','Red','Yellow','Green'}
local players, moves, requested, active, warning
local SetupParts = {}
local Turns = setmetatable({enable=true}, {
  __index=function(_,k) if k=='turn_color' then return active end end,
  __newindex=function(_,k,v)
    assert(k=='turn_color' and not requested and Player[v].seated and PLAYER_VARS[v])
    requested=v -- Native TTS completes this later.
  end
})
local function broadcastToAll(msg) warning=msg end
local function getSeatedPlayers()
  local colors={}
  for _,p in ipairs(players) do colors[#colors+1]=p.color end
  return colors
end
""" + part('function SetupParts.hotseatColors()', '-- Slots use the original table colors') +
    part('local SEATING_REQUIRED =', 'function detectSeatedPlayers()') + """
local function roster(colors, online)
  players, moves, requested, active, warning = {}, 0, nil, nil, nil
  Player={getPlayers=function() return players end}
  for _,c in ipairs(COLOR_LIST) do Player[c]={seated=false} PLAYER_VARS[c]={} end
  for i,color in ipairs(colors) do
    local name=({'Alex','Sam','Casey','Jordan'})[i]
    local p={color=color,steam_name=name,steam_id=online and tostring(i) or 'shared',seated=true}
    Player[color],players[i]=p,p
    p.changeColor=function(target)
      assert(not Player[target].seated)
      -- TTS greys out the controller of the current turn on a seat change.
      -- The player being assigned gets their controls back.
      if not online and active and Player[active].seated then Player[active].grey=true end
      p.grey=false
      moves=moves+1
      Player[p.color],Player[target],p.color={seated=false},p,target
      return true
    end
  end
end
local function checkHandoff(colors, start, countBefore, countAfter)
  roster(colors)
  active=start
  local task=coroutine.create(seatPlayersForSetup)
  local ok, result=coroutine.resume(task)
  assert(ok and requested and coroutine.status(task)=='suspended',result)
  for _=1,3 do
    Time.time=Time.time+1
    assert(coroutine.resume(task))
    assert(moves==countBefore and Player[start].seated)
  end
  active=requested
  ok,result=coroutine.resume(task)
  assert(ok and result and moves==countAfter+2 and not warning,result)
  -- A refresh must finish in the same frame, with the same active player.
  assert(coroutine.status(task)=='dead' and Player[active].seated)
  for i=1,#players do assert(PLAYER_VARS[players[i].color] and not players[i].grey) end
  assert(seatPlayersForSetup() and moves==countAfter+2, 'repeated the refresh')
end
local unsupported={'Purple','Pink','White','Orange'}
for _,start in ipairs(unsupported) do
  checkHandoff(unsupported,start,1,4)
  for i,c in ipairs(COLOR_LIST) do assert(players[i].color==c) end
end
checkHandoff({'Purple','Red','White','Orange'},'Purple',0,3)
checkHandoff({'Purple','Pink'},'Purple',1,2)
options.campaign=true
checkHandoff({'Red','Green'},'Red',0,1)
options.campaign=false
-- An unanswered handoff must leave the original active player in place.
roster(unsupported)
active='Purple'
local pending=coroutine.create(seatPlayersForSetup)
assert(coroutine.resume(pending))
Time.time=Time.time+31
local ok,result=coroutine.resume(pending)
assert(ok and result==false and warning and moves==1 and Player.Purple.seated)
-- A valid active seat and separate online clients never need a handoff.
roster({'Red','Pink','White','Orange'})
active='Red'
assert(seatPlayersForSetup() and moves==5 and not requested)
assert(Player.Red.steam_name=='Alex' and not Player.Red.grey)
assert(seatPlayersForSetup() and moves==5)
roster({'Blue','Red','White','Green'})
active='Blue'
assert(seatPlayersForSetup() and moves==3 and not requested)
assert(Player.Blue.steam_name=='Alex' and not Player.Blue.grey and Player.Yellow.steam_name=='Casey')
roster({'Orange','White','Pink','Purple'})
assert(seatPlayersForSetup() and moves==4)
for _,c in ipairs(COLOR_LIST) do assert(Player[c].seated) end
assert(seatPlayersForSetup() and moves==4)
roster({'Orange','Blue','Pink','Yellow'})
assert(seatPlayersForSetup() and moves==2)
assert(Player.Blue.steam_name=='Sam' and Player.Yellow.steam_name=='Jordan')
assert(Player.Red.seated and Player.Green.seated)
roster({'Red','Blue','Green','Yellow'})
assert(seatPlayersForSetup() and moves==0)
options.campaign=true
roster({'Red','Green'})
assert(seatPlayersForSetup() and moves==1 and not Player.Red.seated and Player.Green.steam_name=='Sam')
roster({'Pink','White'})
assert(seatPlayersForSetup() and moves==2 and not Player.Red.seated)
options.campaign=false
roster({'White'})
assert(seatPlayersForSetup() and moves==1 and Player.Blue.steam_name=='Alex')
roster({'Orange','Blue','Pink','Yellow'},true)
active='Orange'
assert(seatPlayersForSetup() and moves==2 and not requested)
assert(Player.Red.steam_name=='Alex' and Player.Green.steam_name=='Casey')
""")

lua.globals().templates = lua.table_from(objects, recursive=True)
lua.globals().bottomEdge = bottom
lua.globals().objectiveSnaps = lua.table_from(
    {p["Position"]["x"]: p["Position"]["z"] for p in snaps if "objective" in p.get("Tags", [])}
)
lua.execute("""
function Vector(x,y,z) return {x=x,y=y,z=z,x,y,z} end
local SetupParts, Hotseat, Turns = {}, {}, {}
local lookupSide
function require(module)
  if module=='playermat/Zones' then
    return {getLocalZoneData=function(side) lookupSide=side end}
  end
  return {}
end
function log() end
local PlayermatApi=(function()
""" + api + """
end)()
local function reset()
""" + part('PLAYER_VARS                 = {', '-- points for idol slots') +
    part('solo                        = {', 'soloStatus ') + """
end
""" + part('-- Slots use the original table colors', '-- MARK: SETUP') +
    part('function drawPlayAreas()', '-- MARK: BUTTONS') + """
function isSeated(c)
  for _,color in ipairs(seatedPlayerColors) do if c==color then return true end end
  return false
end
local lines
Global={setVectorLines=function(l) lines=l end}
function getObjectsWithTag(tag)
  assert(tag=='Playermat')
  local mats={}
  for _,m in pairs(boards) do mats[#mats+1]=m end
  return mats
end
local function object(t)
  local p,s=Vector(t.posX,t.posY,t.posZ),Vector(t.scaleX,t.scaleY,t.scaleZ)
  local obj={}
  obj.getName=function()return t.name end
  obj.getPosition=function()return Vector(p.x,p.y,p.z) end
  obj.getScale=function()return s end
  obj.setPosition=function(v)p=v end
  obj.setScale=function(v)s=v end
  -- Base board deck center is 8.415 units left of the visible center.
  obj.getBounds=function()return {center=Vector(p.x-(t.deck or 0)+8.415,p.y,p.z)} end
  return obj
end

local function wait() end
local function isStandardSolo()return options.solo and not options.campaign end
local received={}
local function gainResource(k,c)
  local totals=received[c] or {c=0,s=0}
  totals[k]=totals[k]+1
  received[c]=totals
end
local function opening()
""" + part('  -- starting resources\n  firstPlayerColor', 'local function addBasicLeaderStates(') + """
local TOKEN_GUIDS={firstPlayer='marker'}
local function advance()
""" + part('  -- starting player\n  firstPlayerColor = nil','  -- draw up to 5 cards') + """
end
local R,B,G,Y='Red','Blue','Green','Yellow'
local positions={[R]={-1,19},[B]={1,19},[G]={1,-22},[Y]={-1,-22}}
local equipment={
  [R]={'2cbeb3','09aa6c','a54767','b0f01b'},
  [B]={'46fb5e','65cb11','d7fdb6','c1c247'},
  [Y]={'1da514','9d36e8','75111c','66b07c'},
  [G]={'5a9adf','85cd7b','2d713e','9c24a7'}
}
local function run(input,rival,choice)
  reset()
  options={solo=rival, campaign=rival and #input==3}
""" + part('  options.lowerSeatOffset = ', '\n') + """
  boards,Player={},{}
  local pieces,mats={},{}
  for guid,t in pairs(templates) do
    local o=object(t)
    pieces[guid]=o
    if t.kind=='HandTrigger' then
      Player[t.hand]={getHandTransform=function()return {position=o.getPosition(),scale=o.getScale()}end,
        setHandTransform=function(h,i) assert(i==1) o.setPosition(h.position) o.setScale(h.scale) end}
    elseif t.deck then
      local color=t.posX<0 and (t.posZ>0 and R or Y) or (t.posZ>0 and B or G)
      mats[color]=o
    end
  end
  for _,color in ipairs(input) do boards[color]=mats[color] end
  if rival then
    local p=solo.boardPosition
    boards.Red=object({posX=p[1],posY=p[2],posZ=p[3]})
  end
  function getObjectFromGUID(id)return pieces[id]end
  -- Enumerate the shuffle choices so each layout is checked exactly once.
  local random=math.random
  math.random=function(n)
    local result=1+choice%n
    choice=math.floor(choice/n)
    return result
  end
  options.seatSlots,seatedPlayerColors=SetupParts.planSeats(input,rival)
  math.random=random
  local order=seatedPlayerColors
  assert(choice==0 and #order==#input)
  local expected,used={},{}
  for _,c in ipairs(input) do expected[c]=true end
  for _,c in ipairs({R,B,G,Y}) do
    local slot=options.seatSlots[c]
    assert(positions[slot] and not used[slot])
    used[slot]=true
  end
  local locations={R,B,G,Y}
  if rival then
    locations=#input==2 and {B,R} or {R,B,Y}
    assert(order[#input]==R)
  elseif #input==3 then
    locations[3]=options.seatSlots[order[3]]
    assert(locations[3]==G or locations[3]==Y)
  end
  for i,c in ipairs(order) do
    assert(expected[c] and options.seatSlots[c]==locations[i])
    expected[c]=nil
  end
  local initial={}
  for c,vars in pairs(PLAYER_VARS) do initial[c]=vars.resourceBags end
  SetupParts.placeSeats()
  drawPlayAreas()
  if not rival then
    Turns={type=1,reverse_order=true,skip_empty_hands=true}
    SetupParts.clockwiseTurns()
    assert(Turns.type==2 and not Turns.reverse_order and not Turns.skip_empty_hands)
    assert(table.concat(Turns.order)==table.concat(order))
  end
  local function verify()
    local handLocations={}
    for c,player in pairs(Player) do
      local p=player.getHandTransform().position
      local key=p.x..'/'..p.z
      assert(not handLocations[key],'overlapping hand '..key)
      handLocations[key]=true
    end
    for i,c in ipairs(order) do
      local slot=locations[i]
      local side,z=table.unpack(positions[slot])
      local vars=PLAYER_VARS[c]
      assert(PlayermatApi.getPlayermats(c)==boards[c],c)
      local play=pieces[vars.playAreaZoneGuid]
      local area=pieces[vars.allZoneGuid]
      if z<0 and not (rival and c==R) then z=z-5 end
      assert(play.getScale().x==42 and play.getScale().z==15 and play.getPosition().z==z-13)
      assert(area.getScale().z==35 and area.getPosition().z==z-3.5)
      assert(lines[i].color==c and lines[i].points[1][3]==z-5.5 and lines[i].points[3][3]==z-20.5)
      assert(play.getPosition().x==side*51.5 and area.getPosition().x==side*54)
      assert(vars.firstPlayerPosition[1]==side*38 and vars.firstPlayerPosition[3]==z+14)
      if c~=R or not rival then
        local transform=Player[c].getHandTransform()
        local hand,size=transform.position,transform.scale
        assert(hand.y==5 and size.x==20 and size.z==4)
        assert(hand.y-size.y/2 < 1.49, 'low drops must reach the hand')
        assert(hand.z+size.z/2 < lines[i].points[3][3], 'hand overlaps the play area')
        assert(hand.x==side*51.5 and hand.z==z-25)
        assert(hand.z-4 > bottomEdge, 'hand too close to the bottom rail')
        assert(lines[i].points[3][3]-hand.z==4.5)
        assert(pieces[equipment[c][1]].getPosition().z==z+5.5)
        assert(vars.clockPosition.x==side*34.6 and vars.clockPosition.z==z+8.5)
        assert(vars.archivePositions[1][1]==side*76 and vars.refPositions[1][3]==z+9.5)
        for k,id in pairs(vars.resourceBags) do
          assert(id==initial[c][k])
          local p,q=pieces[id].getPosition(),pieces[vars.resourceBagZones[k]].getPosition()
          local height=(k=='c' or k=='s') and -2.2 or 2.2
          assert(q.x*side>30 and math.abs(q.z-z-height)<0.01,c..' counter '..k)
          assert(math.abs(p.x-q.x)<0.12 and math.abs(p.z-q.z)<0.01,c..' '..k)
        end
        local mat=boards[c]
        assert(mat.getPosition().z==z and math.abs(mat.getBounds().center.x-side*51.35)<0.12)
        PlayermatApi.getZonePosition(c,'Suitcase')
        assert(lookupSide==slot)
        local overview=pieces[vars.leaderOverview].getPosition()
        assert(overview.x*side>30 and math.abs(overview.z-z)<=14)
        for _,id in ipairs(equipment[c]) do
          local p=pieces[id].getPosition()
          assert(p.x*side>30 and math.abs(p.z-z)<=14)
        end
        for j=1,2 do
          local p=pieces[vars.pawns[j]].getPosition()
          assert(math.abs(p.z-z-5.25)<0.6 and math.abs(p.x-side*34.6)<2)
        end
      else
        if isStandardSolo() then
          assert(lines[i].points[3][3]==lines[1].points[3][3])
          local deck=pieces[solo.zones.objectivesDeck].getPosition()
          assert(deck.x==solo.objectivePosition[1] and deck.z==solo.objectivePosition[3])
          assert(objectiveSnaps[deck.x]==deck.z and deck.z+3 < lines[i].points[3][3])
          for j,guid in ipairs(solo.zones.objectives) do
            local p=pieces[guid].getPosition()
            assert(p.x==deck.x+4*j and p.z==deck.z and objectiveSnaps[p.x]==p.z)
          end
        end
        assert(boards.Red.getPosition().z==solo.boardPosition[3])
        assert(math.abs(solo.boardPosition[3]-z)<0.1)
        assert(solo.pawnPositions[1][3]==z+1 and solo.acquiredStuffPositions.templeTile[1][3]==z-8)
        assert(solo.setupPositions[1][3]==42.48)
        assert(math.abs(pieces[solo.zones.deck].getPosition().z-solo.deckPositions[1][3])<0.01)
        assert(math.abs(pieces[solo.zones.discard].getPosition().z-solo.deckPositions[2][3])<0.01)
        for _,guid in pairs(solo.zones.idol) do
          assert(math.abs(pieces[guid].getPosition().z-z)<7)
        end
      end
    end
  end
  verify()
  if not isStandardSolo() then
    received={}
    opening()
    if rival then assert(firstPlayerColor==order[1] and not received.Red) end
    local starter=startPlayerIndex
    local marker
    pieces.marker={setPositionSmooth=function(pos)marker=pos end}
    for i=1,#order do
      local current=order[(starter+i-2)%#order+1]
      assert(firstPlayerColor==current)
      if not rival or current~=R then
        assert(received[current].c==({2,1,2,1})[i] and received[current].s==({0,1,1,2})[i])
      end
      advance()
      assert(marker==PLAYER_VARS[firstPlayerColor].firstPlayerPosition)
    end
    assert(startPlayerIndex==starter)
  end
  reset()
  SetupParts.bindSeats(options.seatSlots)
  verify()
  return table.concat(order)..locations[#order]
end
local function cover(input,count,rival)
  local seen={}
  for choice=0,count-1 do
    local key=run(input,rival,choice)
    assert(not seen[key],'duplicate layout '..key)
    seen[key]=true
  end
end

assert(table.concat(SetupParts.initialOrder({Y,B,G,R}))==R..B..G..Y)
cover({B,R,Y,G},24)
for _,trio in ipairs({{G,B,R},{Y,B,R},{G,Y,R},{G,Y,B}}) do cover(trio,12) end
for _,pair in ipairs({{Y,G},{Y,R},{G,B},{B,R},{G,R},{B,Y}}) do cover(pair,2) end
for _,coop in ipairs({{B,G,R},{B,Y,R},{G,Y,R}}) do cover(coop,2,true) end
for _,c in ipairs({B,G,Y}) do cover({c,R},1,true) end
""")
print("Player areas, hand zones, rival positions, seat order and reload checks passed.")
