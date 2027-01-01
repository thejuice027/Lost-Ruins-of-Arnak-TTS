"""Simulate Hotseat handoffs with the real track data and marker names."""
from pathlib import Path
from lupa.lua52 import LuaRuntime

src = Path(__file__).resolve().parents[1] / 'src'
script = (src / 'Global.ttslua').read_text(encoding='utf8')


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


lua = LuaRuntime()
lua.execute("""
function Vector(x,y,z) return {x=x,y=y,z=z,x,y,z} end
function noop() end
local Hotseat,disabled={},{}
local rivalBusy,roundReady,doneLoading=false,false,true
local turn,round='Blue',1
local options={researchTrack=1}
local seatedPlayerColors={'Blue','Red'}
local PLAYER_VARS={Blue={},Red={},Green={}}
local Player={Blue={color='Blue',steam_id='1',steam_name='Jo'},
              Red={color='Red',steam_id='1',steam_name='Pat'},
              Green={color='Green',steam_id='1',steam_name='Alex'}}
local Turns={turn_color='Blue',order=seatedPlayerColors}
local function getSeatedPlayers()return seatedPlayerColors end
local function getPlayerName(c)return Player[c].steam_name end
local function getObjects()return {} end
local function marker(color,kind)
 local m={type='Token',pos=Vector(12,1.7,-27.1)}
 m.getGUID=function()return color..kind end
 m.hasTag=function(tag)return tag=='research' end
 m.getDescription=function()return color end
 m.getName=function()return color..' '..kind end
 m.getPosition=function()return m.pos end
 return m
end
local glass,book=marker('Blue','Magnifying Glass'),marker('Blue','Journal')
local red,green=marker('Red','Magnifying Glass'),marker('Green','Journal')
local pieces={glass,book,red,green,marker('','Bonus')}
local reads,log=0,{}
local function getObjectsWithTag(tag)
 if tag~='research' then return {} end
 reads=reads+1
 return pieces
end
local function printToAll(msg,tint) log[#log+1]={msg,tint} end
local function check(text,multi)
 assert(#log==1 and log[1][1]:find(text,1,true),log[1] and log[1][1] or 'no message')
 assert((type(log[1][2])=='table')==multi)
 log={}
end
local function handoff(color)
 local previous=Turns.turn_color
 Turns.turn_color=color
 onPlayerTurn(Player[color],Player[previous])
end
local function zoneId()return 'zone' end
local function getRivalButtonZone()return {getGUID=zoneId} end
local function same(t)return t end
local JSON={encode=same,decode=same}
local Campaign={installFog=noop,startGuide=noop,lastRound=function()return 5 end,finish=noop}
local Wait={time=function(cb)cb()end}
local cardPickups,spawnChecks={},0
local function checkSpawn()spawnChecks=spawnChecks+1 end
local function checkMarketCard()end
local function areaOwner()return 'Blue' end
local function subject()return 'research token' end
local function audit(msg) printToAll(msg) end
local function getObjectFromGUID()
 return {getPosition=function()return Vector(0,1,0)end,getScale=function()return Vector(10,2,10)end}
end
Campaign.weaponDropped=noop
local flushes=0
local MessageQueue={registerFormatter=noop,flushPending=function()flushes=flushes+1 end}
local function createGlobalXml(cb)cb()end
local function hasPassed()return false end
local function allPlayersPassed()return false end
local function roundComplete()return ready end
drawPlayAreas,createBoardButtons,setupButtons,addAssistantCycleMenu=noop,noop,noop,noop
indexPrivateAreas,showHotseatCover,remindToFlipTent,startLuaCoroutine=noop,noop,noop,noop
setupButtonRivalTurn,broadcastToAll,checkTentResets,updateRoundButton=noop,noop,noop,noop
COLOR_LIST={}
Hotseat.syncTurnOrder,Hotseat.syncCampaignSeat=noop,noop
RESEARCH_TRACK_DATA=(function()
""" + (src/'ResearchTrackData.ttslua').read_text(encoding='utf8') + """
end)()
""" + part('function isSeated(', 'function listToText(') +
    part('function onSave()', '-- A portrait reward') +
    part('function onLoad(', 'function onObjectSpawn(') +
    part('function Hotseat.isCoop()', 'local function showHotseatCover(') +
    part('function isPointInBucket(', 'local function ranksAhead(') +
    part('function researchRowFromTop(', 'function rivalResearch(') +
    part('local function sharedSeatColor()', 'local function audit(') +
    part('-- Compare only the board positions', 'Hotseat.log = audit') +
    part('function Hotseat.auditMove(', 'local lastTurnEnd =') +
    part('function onPlayerTurn(', 'function onObjectEnterContainer(') +
    part('refreshRoundControls = function()', '-- MARK: ROUNDS') +
    part('function rivalTurnButton(', '-- Test one real research step') +
    part('function beginCampaignTurn(', 'function campaignEndTurnCoroutine()') + """
-- The first turn, periodic button refresh and loading a mid-turn save.
Hotseat.refresh(true)
for _,token in ipairs({glass,book}) do
 onObjectPickUp('Blue',token)
 onObjectDrop('Blue',token)
end
assert(#log==0 and spawnChecks==2)
local bonus=pieces[5]
onObjectPickUp('Blue',bonus)
onObjectDrop('Blue',bonus)
assert(#log==2 and log[1][1]=='picked up research token' and log[2][1]=='placed research token')
log={}
local cardZ=-10
local card={type='Card',use_hands=true,hasTag=function()return false end,
            getName=function()return 'Worldly Goods' end,getGUID=function()return 'goods' end,
            getPosition=function()return Vector(0,1,cardZ)end}
onObjectPickUp('Blue',card)
assert(#log==0 and cardPickups.goods=='Blue')
cardZ=0
onObjectDrop('Blue',card)
assert(not cardPickups.goods)
check('played Worldly Goods into their play area',false)
onObjectPickUp('Blue',glass)
glass.pos=Vector(9.31,1.7,-23.28)
onObjectDrop('Blue',glass)
for i=1,5 do Hotseat.refresh() end
Hotseat.refresh(true)
assert(reads==1 and #log==0)
local saved=onSave()
Hotseat.researchTurn=nil
onLoad(saved)
assert(flushes==0)
handoff('Red')
assert(flushes==1)
check("1 research advance on Jo's turn (magnifying glass from row 0 to 1)",false)
red.pos=Vector(9,1.7,-18.72)
handoff('Blue')
check("2 research advances on Pat's turn (magnifying glass from row 0 to 2)",true)
glass.pos,book.pos=Vector(9,1.7,-18.72),Vector(17,1.7,-23)
handoff('Blue')
check("2 research advances on Jo's turn (magnifying glass from row 1 to 2, notebook from row 0 to 1)",true)
glass.pos=Vector(11,1.7,-5.7)
handoff('Red')
check("3 research advances on Jo's turn",true)
red.pos=Vector(14,1.7,-18.72) -- same row, other fork
handoff('Blue')
glass.pos,book.pos=Vector(9,1.7,-9.8),Vector(50,1.7,6)
handoff('Red')
assert(#log==0)
red.pos=Vector(9,1.7,-14.25)
local before=flushes
ready=true
refreshRoundControls()
refreshRoundControls()
assert(flushes==before+1)
assert(not Hotseat.researchTurn)
check("1 research advance on Pat's turn",false)
ready,roundReady=false,false
round=2
Player.Red.steam_id='2'
Hotseat.refresh(true)
assert(not Hotseat.researchTurn)
handoff('Blue')
assert(#log==0 and not Hotseat.researchTurn)

-- Co-op has separate turn controls, no competitive audit, and a scripted Red.
options.campaign,options.solo,Hotseat.campaignTurns=true,true,true
seatedPlayerColors={'Blue','Green','Red'}
Turns.order={'Blue','Green'}
Hotseat.refresh(true)
red.pos,glass.pos=Vector(11,2,6),Vector(12,2,-5.7)
before=flushes
handoff('Green')
assert(flushes==before+1)
check("1 research advance on Jo's turn",false)
assert(rivalBusy and not Hotseat.researchTurn)
beginCampaignTurn('Green')
green.pos=Vector(9,1.7,-14)
rivalTurnButton(getRivalButtonZone(),'Green')
assert(flushes==before+2)
check("3 research advances on Alex's turn (notebook from row 0 to 3)",true)
assert(rivalBusy and not Hotseat.researchTurn)
print('Passed native and table handoffs, save, pass, repeat turn, 2+ advances, co-op and online isolation')

-- Verify row identification at actual branch points, starting and temple spaces.
options.campaign,options.solo,rivalBusy=false,false,false
local function row(id,x,z,expected,token)
 token=token or glass
 token.pos=Vector(x,3,z)
 options.researchTrack=id
 Hotseat.researchTurn=nil
 Hotseat.startResearchTurn('Blue')
 local value=Hotseat.researchTurn.rows[token.getName()]
 assert(value==expected,id..' at '..x..','..z..' got '..tostring(value))
end
for id,track in ipairs(RESEARCH_TRACK_DATA) do
 if id~=7 then
  row(id,16,id==8 and -25 or -27.1,0)
  for i,r in ipairs(track.rows) do
   for _,path in ipairs(r.paths or {}) do
    local p=path.journalPos or path.pos or path.bonusPos[1]
    row(id,p[1],p[3],#track.rows+1-i,book)
   end
  end
 end
end
row(7,8.49,-22.5,0)
for i,n in ipairs({8,7,6,6,5,5,5,4,4,3,3,2,2,1}) do
 local b=RESEARCH_TRACK_DATA[7].rows[i].bucketData
 local p=b and b.pos or RESEARCH_TRACK_DATA[7].templePositions[1]
 row(7,p[1],p[3],n)
end
row(7,0,7,nil)
row(1,9.57,6,8)
row(3,10.36,-10.37,4)
glass.pos=Vector(12.79,1.7,-3.99)
Hotseat.finishResearchTurn()
check("1 research advance on Jo's turn (magnifying glass from row 4 to 6)",false)
row(6,10.34,-10.75,4)
glass.pos=Vector(9.60,1.7,-4.47)
Hotseat.finishResearchTurn()
check("1 research advance on Jo's turn (magnifying glass from row 4 to 6)",false)
row(6,9.60,-4.47,6)
row(6,9.60,-4.47,6,book)
row(8,3.42,-10.19,3)
row(8,23.94,17.80,9)
print('Passed all eight research tracks, including Spider branches and double-height glass spaces')
-- Entering a passage is a sideways research move. The lantern starts on row 0.
local lantern=marker('Blue','Lantern')
pieces[#pieces+1]=lantern
local owl=RESEARCH_TRACK_DATA[8]
local tested=0
for i,r in ipairs(owl.rows) do
 for _,path in ipairs(r.paths) do
  for _,gate in ipairs(path.secretGateways or {}) do
   local level=#owl.rows+1-i
   lantern.pos=Vector(4,1.6,-24.9)
   row(8,path.pos[1],path.pos[3],level)
   lantern.pos=Vector(14.5,1.6,-25)
   glass.pos=Vector(gate.pos[1]+0.2,2,gate.pos[3]-0.2)
   Hotseat.finishResearchTurn()
   check("1 research advance on Jo's turn (magnifying glass entered a secret passage on row "..level..")",false)
   Hotseat.startResearchTurn('Blue')
   glass.pos=Vector(gate.pos[1],2,gate.pos[3])
   Hotseat.finishResearchTurn()
   assert(#log==0)
   tested=tested+1
  end
 end
end
assert(tested==6)
-- A partial save without passage data can't establish a new entry.
row(8,3.42,-10.19,3)
Hotseat.researchTurn.passages=nil
Hotseat.finishResearchTurn()
assert(#log==0)
-- The reward below the gate and a move across ordinary spaces are not passages.
for _,x in ipairs({3.94,23.76}) do
 row(8,11.67,-10.78,3)
 glass.pos=Vector(x,2,x==3.94 and -12.42 or -10.83)
 Hotseat.finishResearchTurn()
 assert(#log==0)
end
row(8,9.93,-15.53,2)
glass.pos=Vector(3.42,2,-10.19)
Hotseat.finishResearchTurn()
check("2 research advances on Jo's turn (magnifying glass from row 2 to 3, magnifying glass entered a secret passage on row 3)",true)
row(8,14,-25,0,lantern)
onObjectPickUp('Blue',lantern)
lantern.pos=Vector(13.05,2,-20.30)
onObjectDrop('Blue',lantern)
Hotseat.finishResearchTurn()
check("1 research advance on Jo's turn (lantern from row 0 to 1)",false)
row(8,14,-25,0,book)
lantern.pos=Vector(9.93,2,-15.53)
book.pos=Vector(13.05,2,-20.30)
Hotseat.finishResearchTurn()
check("2 research advances on Jo's turn (notebook from row 0 to 1, lantern from row 1 to 2)",true)
-- Keep other owners visible without changing the outgoing player's name.
row(8,11.67,-10.78,3,red)
red.pos=Vector(3.42,2,-10.19)
Hotseat.finishResearchTurn()
check("1 research advance on Jo's turn (Pat's magnifying glass entered a secret passage on row 3)",false)
print('Passed all six Owl passages, lantern placement, nudges, and combined moves')
""")
