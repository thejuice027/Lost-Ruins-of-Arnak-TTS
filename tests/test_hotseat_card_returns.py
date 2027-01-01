"""Hotseat transfers of loose cards from a public play area into a hand."""
from pathlib import Path

from lupa.lua52 import LuaRuntime

src = (Path(__file__).resolve().parents[1] / "src/Global.ttslua").read_text(encoding="utf8")


def part(a, b):
    start = src.index(a)
    return src[start:src.index(b, start)]


LuaRuntime().execute("""
local function noop() end
local function getSeatedPlayers() return {'Yellow','Red'} end
local function getPlayerName(c) return c=='Yellow' and 'Joseph' or 'Maggie' end
local Player={Yellow={steam_id='1'}, Red={steam_id='1'}}
local doneLoading,round,Turns=true,1,{turn_color='Yellow'}
local Hotseat,Campaign,options={isCoop=function()return false end},{weaponDropped=noop},{}
local PLAYER_VARS={Yellow={playAreaZoneGuid='yellowPlay'},Red={playAreaZoneGuid='redPlay'}}
local messages,queue,hand={},{},{}
local function printToAll(msg)messages[#messages+1]=msg end
local function expect(msg)
 assert(#messages==(msg and 1 or 0) and messages[1]==msg,table.concat(messages,' | ')..' expected '..tostring(msg))
 messages={}
end
local function getObjectFromGUID(id)
 assert(id=='yellowPlay')
 return {getPosition=function()return {x=51.5,z=3.5}end,getScale=function()return {x=42,z=20}end}
end
local function areaOwner(c) if c.x<0 then return 'Red' end end
local function allowed()return true end
local function privateOwner(obj)return obj.owner end
local PlayermatApi={getZonePosition=function()return {x=10,z=5}end}
local guardObject,checkMarketCard,checkSpawn=noop,noop,noop
local cardPickups,returningCards,disabled={},{},{}
Player.Yellow.getHandCount=function()return 1 end
Player.Yellow.getHandObjects=function(i) assert(i==1) return hand end
local Time={time=0}
local Wait={time=function(cb)cb() end,condition=function(cb,test)
 queue[#queue+1]={test=test,cb=cb}
end}
local function tick(dt)
 Time.time=Time.time+(dt or 0.1)
 for i=#queue,1,-1 do if queue[i].test() then table.remove(queue,i).cb() end end
end
""" + part('local function sharedSeatColor()', 'local leaderPieces =') +
    part('local function describe(obj)', '-- Non-interactable objects') +
    part('local deckMenus =', '-- Compare only the board positions') +
    part('function onObjectEnterZone(', 'local function allowed(') +
    part('function onObjectHover(', 'local lastTurnEnd =') +
    part('function onObjectNumberTyped(', 'function editResourceBagCounter(') + """
local c={type='Card',use_hands=true,x=50,z=-11,getGUID=function()return 'fear' end,
 getName=function()return 'Fear' end, getGMNotes=function()return '' end, hasTag=function()return false end,
 getStates=function()return {} end, isSmoothMoving=function()return false end}
c.getPosition=function()return c end
c.isDestroyed=function()return c.dead end
local function enter()onObjectEnterZone({type='Hand'},c)end
local function pickup()
 c.held_by_color='Red'
 onObjectPickUp('Red',c) -- same Steam account as Yellow
end
local function drop(z)
 c.held_by_color=nil
 c.z=z
 onObjectDrop('Red',c)
end
local tent={type='Tile',owner='Yellow',hasTag=function(t)return t=='tent'end}
audit('flipped '..subject(tent),'Red')
expect('Joseph flipped their tent.')
local deck={type='Deck',owner='Yellow',getPosition=PlayermatApi.getZonePosition}
assert(subject(deck)=='their draw deck')
deck.owner='Red'
assert(subject(deck)=="Maggie's draw deck")
local result='Joseph returned Fear from their play area to their hand.'
-- The visible lower half of an expanded area counts. Enter may precede release.
for _,z in ipairs({-5,11}) do
 pickup() drop(z)
 expect('Joseph played Fear into their play area.')
 pickup() c.z=-11 enter() tick() expect()
 drop(-11) enter() tick() expect()
 hand={c} tick() enter() tick()
 expect(result)
 hand={}
end
-- A low drop can register in the hand before TTS sends onObjectDrop.
c.z=4 pickup() c.z=-11 enter() c.held_by_color=nil hand={c} tick()
expect(result)
drop(-11) tick() expect()
hand={}
-- A real drop outside the hand and play area must still be reported.
pickup() drop(-15) tick() expect('Joseph placed the card.')
-- No drop during a direct Deal, and no pickup when a number is pressed.
for _,method in ipairs({'hover','number','drag'}) do
 c.z=4
 if method=='hover' then onObjectHover('Red',c)
 elseif method=='number' then onObjectNumberTyped(c,'Red',1)
 else pickup() c.held_by_color=nil end
 c.z=-11 enter() hand={c} tick()
 assert(not cardPickups.fear)
 expect(result)
 hand={}
end
-- Never disclose the name of a face-down card. Also check drop before entry.
c.z,c.is_face_down=3,true
pickup() drop(-11) tick() hand={c} enter() tick()
expect('Joseph returned a card from their play area to their hand.')
c.is_face_down,hand=false,{}
-- Neither a stationary drop nor moving between rows is another play.
for _,faceDown in ipairs({false,true}) do
 c.is_face_down=faceDown
 c.z=4 pickup() drop(4) tick(1) expect()
 pickup() drop(-5) tick(1) expect()
 -- A hand crossing may already have scheduled a return check. Cancel it.
 pickup() c.z=-11 enter() tick() drop(7) tick(1) expect()
 assert(not Hotseat.playOrigins.fear and not cardPickups.fear and #queue==0)
end
c.is_face_down=false
-- After repositioning, the next real return and play still log once each.
pickup() drop(-11) enter() hand={c} tick() expect(result)
hand={} pickup() drop(4) tick()
expect('Joseph played Fear into their play area.')
-- Wrong-seat correction, ordinary draws, destroyed cards and turn changes stay quiet.
c.deal=function(n,color)assert(color=='Yellow') enter()end
pickup() c.x=-50 drop(3) tick() expect()
c.x,c.z=50,19
onObjectNumberTyped(c,'Red',1) enter() hand={c} tick() expect()
c.z=5 pickup() enter() c.dead=true onObjectDestroy(c) tick() expect()
c.dead=false pickup() enter() Turns.turn_color='Red' tick() expect()
Turns.turn_color='Yellow'
Player.Red.steam_id='2'
pickup() drop(-11) enter() tick() expect()
assert(#queue==0)
""")
print("Hotseat card return checks passed.")
