"""Run the campaign opening penalties against simulated TTS pieces and turns."""
from pathlib import Path
from lupa import LuaRuntime

src = Path(__file__).resolve().parents[1] / 'src'
s = (src / 'Global.ttslua').read_text(encoding='utf8')


def part(a, b):
    start = s.index(a)
    return s[start:s.index(b, start)]


lua = LuaRuntime()
lua.execute("""
Campaign = {rewards={[2]={},[4]={}}}
function noop() end
local mt = {__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)
 if type(x)=='table' then x,y,z=x[1],x[2],x[3] end
 return setmetatable({x=x,y=y,z=z},mt)
end
RESEARCH_TRACK_DATA=(function()
""" + (src / 'ResearchTrackData.ttslua').read_text(encoding='utf8') + """
end)()
""" + part('  local function checked(bits,row)', '  function Campaign.pathMap()') +
    part('function Campaign.chapter()', 'function setupCampaignMisc()') +
    part('function scoreUncoveredIdolSlots(', 'function toggleScoreboardButton(') +
    part('function Campaign.putOnDeck(', '-- Chapter 2 begins') +
    part('function beginCampaignTurn(', 'function campaignEndTurnCoroutine()') +
    part('function rivalTurnCoroutine()', 'function rivalHandleSpiderTempleAction()') +
    part('function buyFromMarket(', '-- i goes from 1 to 6') +
    part('function rivalBuy(', 'function rivalMovePawn(') + """
local loss={score='-10',checks=6}
seatedPlayerColors={'Blue','Green','Red'}
Campaign.sites=function()return true end
Campaign.storyDecks,campaignCard,getBoardData,wait=noop,noop,noop,noop
function getResearchToken()return {setPosition=noop,setLock=noop} end
function getObjectFromGUID(id)return id end
BAG_GUIDS={campaignItems='bag',blocking='blockers'}
faceup,facedown='up','down'
local fog=0
function campaignTake(bag,p,rot,guid)
 if guid=='3d25c6' and rot==faceup then
  assert(bag=='bag' and p.x==13.16 and p.z==-19.26)
  fog=fog+1
 end
 return {setName=noop,removeTag=noop,setLock=noop}
end
options={campaign=true,chapter=2,researchTrack=2,sheet={}}
assert(Campaign.chapter() and fog==0)
options.sheet[1]=loss
assert(Campaign.chapter() and fog==1)

local actions,advances,finished=0,0,0
local deck={is_face_down=true}
function getRivalDrawStack()return deck end
function readRivalStack()return {{arrow='right'},{arrow='left'},{arrow='left'}} end
function drawCard()
 actions=actions+1
 return {getGUID=function()return 'action' end,getDescription=function()return 'item' end,
         getGMNotes=function()return 'red' end}
end
function rivalResearch(kind,skip)
 assert(kind=='magnifying' and skip and currentDecisionArrow=='right' and actions==0)
 advances=advances+1
 return true
end
function finishRivalTurn()finished=finished+1 end
broadcastToAll,refillRowCoroutine,setupButtonRivalTurn,isStandardSolo=noop,noop,noop,noop
function allPlayersPassed()return false end
Hotseat={syncCampaignSeat=noop,refresh=noop,actor=function(c)return c end}
solo={deckPositions={{},{1,2,3}},zones={},acquiredStuffPositions={}}
soloStatus={fulfilledObjectives={}}
tileY,round,turn=1,1,'Green'
local buy=rivalBuy
rivalBuy=function(action,highest) assert(action=='item' and highest) return true end
options={campaign=true,chapter=3,sheet={[2]=loss},objectives=0}
Campaign.applyOpeningPenalty()
assert(actions==3 and advances==1 and finished==0 and turn=='Green' and soloStatus.fulfilledObjectives.item)
assert(rivalTurnCoroutine()==1 and actions==4 and finished==1)
rivalBuy=buy

local blocked={}
PlayermatApi={getPlayermats=function(color)
 return {positionToWorld=function(p)return Vector(color=='Blue' and 10 or 20,1,p) end}
end}
function getLocalIdolSlotPositions()return {1,2,3,4} end
function campaignFear(p,rot)
 assert(p.z==1 and rot==faceup)
 blocked[p.x]={type='Tile',getName=function()return 'Fear' end}
end
decks,PLAYER_VARS={},{Blue={},Green={}}
function campaignFigure()end
options={campaign=true,chapter=4,researchTrack=2,sheet={[3]=loss},playerBoards={Blue=1,Green=1}}
function getObjectFromGUID()
 return {getPosition=function()return {setAt=function()return Vector(0,1,0)end}end}
end
assert(Campaign.chapter() and blocked[10] and blocked[20])
PLAYERMAT_STATE_TO_LEADER={'Base'}
IDOL_SLOT_DATA={Base={1,2,3,4}}
SearchLib={atPosition=function(p,kind)
 if not kind and p.z==1 then return {blocked[p.x]} end
 return {}
end}
assert(scoreUncoveredIdolSlots('Blue')==9)
blocked[10]=nil
assert(scoreUncoveredIdolSlots('Blue')==10 and scoreUncoveredIdolSlots('Green')==9)

local hands={Green=0,Blue=0}
function getPlayerName(c)return c end
function getCardBoardLocation(name)return name end
function drawCardFromPosition(p)
 assert(p=='Fear')
 return {deal=function(n,c) hands[c]=hands[c]+n end}
end
showHotseatCover=noop
firstPlayerColor='Green'
options={campaign=true,chapter=5,sheet={[4]=loss}}
Campaign.applyOpeningPenalty()
assert(hands.Green==1 and hands.Blue==0)
beginCampaignTurn('Blue')
beginCampaignTurn('Green')
beginCampaignTurn('Blue')
assert(hands.Green==1 and hands.Blue==1 and not options.pendingLossFear.Red)

local added,warnings,purchases=0,0,0
local fear={getName=function()return 'Fear' end,setRotation=function(r)assert(r=='down')end,
 setPosition=function(y)assert(y>3)end}
local pile={getBounds=function()return {center={y=2},size={y=2}}end,
 putObject=function(card)assert(card==fear) added=added+1 end}
function getCardBoardLocation(name)
 if name=='Item' then return {setAt=function(_,key,y)assert(key=='y')return y end} end
 return name
end
function drawCardFromPosition()return fear end
SearchLib.atPosition=function()return {pile} end
options={campaign=true,chapter=6,sheet={[5]=loss}}
Campaign.applyOpeningPenalty()
assert(added==2)
doneLoading=true
function isSeated()return true end
Wait={time=function(f)f()end}
function broadcastToColor(msg,c)assert(c=='Blue' and msg:find('Fear')) warnings=warnings+1 end
buyFromMarket('Blue',2,true)
buyFromMarket('Blue',2,false)
assert(warnings==2)
function getMarketPos(i)return i end
local item={getName=function()return 'Torch' end,getGMNotes=noop,
 setPositionSmooth=function()purchases=purchases+1 end}
function getVpValue()return 1 end
SearchLib.atPosition=function(i)return {i==5 and item or fear}end
assert(rivalBuy('item',false) and purchases==1)
SearchLib.atPosition=function()return {fear}end
assert(not rivalBuy('item',true))
print('Passed fog placement, rival head start, blocked idol scoring, first-turn draws and market Fear')
""")
