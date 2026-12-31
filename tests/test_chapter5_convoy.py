"""Chapter 5 convoy movement, with the real board positions, market buttons and rival Dig logic."""
from pathlib import Path
from lupa.lua52 import LuaRuntime

src = Path(__file__).resolve().parents[1] / "src"
script = (src / "Global.ttslua").read_text(encoding="utf8")


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


lua = LuaRuntime()
lua.execute("""
local mt = {__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)
  if type(x)=='table' then x,y,z=x[1],x[2],x[3] end
  return setmetatable({x=x,y=y,z=z,[1]=x,[2]=y,[3]=z},mt)
end
local newVector=Vector
Vector=setmetatable({lerp=function(a,b,t)
  return newVector(a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t)
end},{__call=function(_,...)return newVector(...)end})
Campaign,Hotseat,BoardSpaces={},{},{}
disabled,cardPickups,returningCards={},{},{}
""")
lua.globals().RESEARCH_TRACK_DATA = lua.execute((src / "ResearchTrackData.ttslua").read_text(encoding="utf8"))
lua.execute(
    part("function BoardSpaces.pawnLanding(", "-- The Captain's specialist space") +
    part("Campaign.achievementNames =", "Campaign.earned =") +
    part("MAIN_BOARD_DATA ", "soloStatus ") +
    part("function BoardSpaces.campsFlooded()", "function BoardSpaces.closed(") +
    part("  local function settled(obj)", "  local function trackRow(") +
    part("  local function atSite(p,x,z)", "  -- A Fear tile marks") +
    part("  function Campaign.goalMet(", "  local function hasTag(") +
    part("function Campaign.lastRound()", "-- Keep the original control IDs") +
    part("local function roundComplete()", "-- Keep the scoring button") +
    part("function addMarketButton(", "-- Only cards placed by campaign setup") +
    part("function getMetaData(card)", "-- i goes from 1 to 7") +
    part("function onObjectHover(", "local function playedCardName(") +
    part("function onObjectEnterZone(", "local function allowed(") +
    part("function onObjectNumberTyped(", "function editResourceBagCounter(") +
    part("local deckMenus =", "local lastActive") +
    part("function isSeated(playerColor)", "function listToText") +
    part("function getDecisionArrow()", "local function showFinalDecisionArrow(") +
    part("function rivalTurnCoroutine()", "function rivalHandleSpiderTempleAction()") +
    """
local function noop()end
Physics={cast=function()return {} end}
local board=MAIN_BOARD_DATA.base
local hidden=Vector(RESEARCH_TRACK_DATA[6].site1pos)
local a,b=board.lvl1,board.lvl2
local function figure(pos)
  local piece={moves=0,pos=pos,getName=function()return 'Supply convoy' end,isSmoothMoving=function()return false end}
  piece.getPosition=function()return piece.pos end
  piece.setVelocity,piece.setAngularVelocity,piece.setRotationSmooth=noop,noop,noop
  piece.getBoundsNormalized=function()return {size={y=2.088},offset={y=0}} end
  piece.setPositionSmooth=function(p,collide)
    assert(not collide and p.y>2.64 and p.y<2.72)
    piece.moves=piece.moves+1
    piece.pos=p
  end
  return piece
end
local function check(piece,pos)
  assert(math.abs(piece.pos.x-pos.x)<1.5 and math.abs(piece.pos.z-pos.z)<2)
end
local one,two=figure(a[1].pos),figure(a[1].pos)
local figures={one}
local departureChecks=0
function Campaign.checkAchievements()
  -- Catch the last opportunity to count a manually placed glass.
  assert(convoyGroups(convoyRoute())[5])
  departureChecks=departureChecks+1
end
function getObjectsWithTag(tag)assert(tag=='campaign') return figures end
function getBoardData()return board end
seatedPlayerColors={'Blue','Red'}
local blocked,place,passed=false,true,false
SearchLib={atPosition=function(_,kind)
  if kind=='isPawnOrBlocked' and blocked then return {true} end
  return {}
end}
local chat,draws,finishes={},0,0
function broadcastToAll(msg)chat[#chat+1]=msg end
function rivalMovePawn()return place end
function getRivalDrawStack()return {is_face_down=true}end
function readRivalStack()return {{guid='first'},{guid='second',arrow='right'}}end
local action,resource='arch','t'
function drawCard()
  draws=draws+1
  return {getDescription=function()return action end,getGMNotes=function()return resource end,
          getGUID=function()return 'first' end}
end
function allPlayersPassed()return passed end
function finishRivalTurn()rivalBusy=false finishes=finishes+1 end
wait,refillRowCoroutine,setupButtonRivalTurn,isStandardSolo=noop,noop,noop,noop
soloStatus={pawnsOut=1,fulfilledObjectives={}}
options={campaign=true,chapter=5,researchTrack=6,solo=true,objectives=0}
round,tileY,doneLoading=2,1.6,true
local function act()
  local before=draws
  assert(rivalTurnCoroutine()==1 and draws==before+1 and finishes==draws)
end

-- A Dig action must place a pawn. Neither a failed placement nor a
-- discovery (even one that sends a pawn) counts as a Dig.
blocked=true
act()
assert(chat[#chat]=='Rival cannot dig at a site offering a tablet.' and one.moves==0)
blocked,place=false,false
act()
assert(one.moves==0)
-- Green in round II discovers a level I site without waking a guardian.
local claimed=false
Campaign.claimEncounter=function(color)assert(color=='Red') claimed=true end
rivalTakeSiteIdols=noop
DECK_ZONE_GUIDS={}
for _,site in ipairs(a) do site.pos.setAt=function(self) return self end end
function placeCardFromZone()return {setLock=noop}end
place,action,resource=true,'site','green'
act()
assert(claimed and one.moves==0)
action,resource='arch','a'
options.campaign=false
act()
assert(one.moves==0 and chat[#chat]=='Rival digs at a site offering an arrowhead.')
options.campaign,options.chapter=true,4
act()
assert(one.moves==0)
options.chapter=5
-- The fifth stop is the hidden site, before the row that goes right to left.
local route={a[1].pos,a[2].pos,a[3].pos,a[4].pos,hidden,a[8].pos,a[7].pos,
             a[6].pos,a[5].pos,b[1].pos,b[2].pos,b[3].pos,b[4].pos}
-- Both side edges and the bottom strip are part of the hidden site.
for _,dx in ipairs({-2.8,2.8}) do
  for _,dz in ipairs({-3.2,3.2}) do
    local p=hidden+Vector(dx,0,dz)
    assert(hiddenSite(p) and convoyStop(convoyRoute(),p)==5)
  end
end
for i,p in ipairs(route) do assert(hiddenSite(p)==(i==5)) end
local rows=RESEARCH_TRACK_DATA[6].rows
for _,i in ipairs({4,7}) do
  for _,slot in ipairs(rows[i].paths[1].bonusPos) do assert(not hiddenSite(Vector(slot))) end
end
assert(not hiddenSite(Vector(rows[6].paths[1].journalPos)))
assert(not hiddenSite(Vector(rows[5].paths[1].pos)))
for i=2,#route do
  act()
  check(one,route[i])
  assert(one.moves==i-1 and not options.chapterLossRound)
  assert(departureChecks==(i>5 and 1 or 0))
end
assert(hiddenSite(hidden))

-- Exercise the actual market button callbacks, including the early Big Spender tally.
do
  local md={type='Item',cost=4}
  local card={type='Card',getName=function()return 'Army Belt' end,getGMNotes=function()return md end}
  local funds,empty=4,false
  local vars={resourceBags={s='s',c='c'},playAreaZoneGuid='play'}
  PLAYER_VARS={Blue=vars,Green=vars,Red=vars}
  options.playerBoards={}
  tableY=1
  Hotseat.actor=function(color)return color end
  function getPlayerName(color)return color=='Green' and 'Ada' or color end
  function hotseatColor()end
  function allowed()return true end
  card.getGUID=function()return 'market' end
  card.hasTag,card.isSmoothMoving,card.getStates=noop,noop,noop
  card.getPosition=function()return card.pos end
  card.pos=getMarketPos(2)
  function convertGlobalPosToBoard(pos)return pos end
  function drawCardFromPosition()if not empty then return card end end
  function getObjectFromGUID()
    return {getQuantity=function()return funds end,takeObject=noop,getPosition=function()return Vector(0,2,0) end}
  end
  JSON={decode=function(v)return v end}
  Wait={time=function(f)f()end}
  DeckLib={placeOrMergeIntoDeck=noop}
  PlayermatApi={getZonePosition=noop}
  Campaign.showProgress,Campaign.earnedNow=noop,noop
  trashObject,startLuaCoroutine=noop,noop
  function broadcastToColor(msg)assert(msg:find('not have enough')) end
  for slot=1,6 do addMarketButton({createButton=noop},slot) end
  local function buy(slot,color)
    _G['buy'..slot](nil,color or 'Blue',true)
  end

  local first,second=figure(route[2]),figure(route[2])
  figures={first}
  buy(2)
  check(first,route[1])
  assert(first.moves==1 and options.marketCount==1)
  assert(chat[#chat]:find('Big Spender: 1/6 cards.',1,true))
  buy(1)
  assert(first.moves==1 and options.marketCount==2)
  -- Left-click Take shows the same public hint as a pickup, including when
  -- the printed price also counts toward Big Spender. It never moves a figure.
  local reminder="If you're buying a card, move the convoy in this column back one space."
  local function take(slot,expected)
    local prior=#chat
    _G['buy'..slot](nil,'Blue',false)
    assert(#chat==prior+(expected and 2 or 1))
    if expected then assert(chat[prior+1]==reminder) end
    assert(chat[#chat]:find('Blue takes Army Belt.',1,true))
  end
  first.pos=route[2]
  onObjectHover('Blue',card)
  take(2,true)
  assert(chat[#chat]:find('Blue takes Army Belt. Big Spender: 3/6 cards.',1,true))
  local afterTake=#chat
  onObjectEnterZone({type='Hand'},card)
  assert(first.moves==1 and options.marketCount==3 and #chat==afterTake)
  funds=0
  buy(2)
  funds,empty=4,true
  buy(2)
  empty=false
  md.cost=1
  take(3,false)
  take(6,false)
  first.pos=route[1]
  take(1,false)
  first.pos=route[2]
  buy(3) buy(6) buy(2,'Red')
  options.chapter=4
  take(2,false)
  buy(2)
  options.chapter,options.campaign=5,false
  buy(2)
  options.campaign,options.chapterLossRound=true,round
  buy(2)
  options.chapterLossRound=nil
  assert(first.moves==1)

  -- All three rows run under columns 1-4. The hidden site uses card five.
  md.type='Artifact'
  local columns={1,2,3,4,5,4,3,2,1,1,2,3,4}
  for stop=#route,2,-1 do
    first.pos=route[stop]
    local before=first.moves
    buy(columns[stop])
    check(first,route[stop-1])
    assert(first.moves==before+1)
  end

  seatedPlayerColors={'Blue','Green','Red'}
  reminder="If you're buying a card, move one convoy in this column back one space."
  figures={first,second}
  first.pos,second.pos=route[2],route[8]
  -- Manual pickups remind everyone immediately, without moving either
  -- figure or counting a purchase. Entry into a hand cannot repeat it.
  Time={time=0}
  local before=first.moves
  local hand={type='Hand'}
  local messages,count=#chat,options.marketCount
  onObjectHover('Green',card)
  assert(#chat==messages)
  onObjectPickUp('Green',card)
  assert(#chat==messages+1 and chat[#chat]==reminder)
  onObjectEnterZone(hand,card)
  assert(#chat==messages+1 and first.moves==before and second.moves==0 and options.marketCount==count)

  -- Repeated pickups share one public cooldown. Even a suppressed pickup
  -- clears the hover record so dropping it in hand cannot repeat the hint.
  for i=1,20 do onObjectPickUp('Green',card) end
  onObjectHover('Blue',card)
  onObjectPickUp('Blue',card)
  onObjectEnterZone(hand,card)
  assert(#chat==messages+1)

  -- Direct deals still announce during the pickup cooldown.
  onObjectHover('Green',card)
  onObjectEnterZone(hand,card)
  assert(#chat==messages+2 and chat[#chat]==reminder)
  onObjectNumberTyped(card,'Green',1)
  onObjectEnterZone(hand,card)
  assert(#chat==messages+3 and chat[#chat]==reminder)
  messages=#chat
  -- Ineligible pickups do not start the next cooldown.
  Time.time=10
  for _,slot in ipairs({1,3,4,5,6}) do
    card.pos=getMarketPos(slot)
    onObjectPickUp('Green',card)
    onObjectNumberTyped(card,'Green',1)
    onObjectEnterZone(hand,card)
  end
  card.pos=route[2]
  onObjectPickUp('Green',card)
  card.pos=getMarketPos(2)
  onObjectPickUp('Red',card)
  options.chapter=4
  onObjectPickUp('Green',card)
  options.chapter=5
  first.pos,second.pos=route[1],route[5]
  card.pos=getMarketPos(1)
  onObjectPickUp('Green',card)
  assert(#chat==messages)
  card.pos=getMarketPos(5)
  onObjectPickUp('Green',card)
  assert(#chat==messages+1 and chat[#chat]==reminder and second.moves==0)

  -- Another pickup just before expiry must not extend the ten seconds.
  Time.time=19.99
  onObjectPickUp('Green',card)
  assert(#chat==messages+1)
  Time.time=20
  onObjectPickUp('Green',card)
  assert(#chat==messages+2 and chat[#chat]==reminder and second.moves==0)
  onObjectHover('Green',card)
  onObjectDestroy(card)
  onObjectEnterZone(hand,card)
  assert(#chat==messages+2)

  -- Take and Buy still work normally while pickup hints are suppressed.
  first.pos,second.pos=route[2],route[8]
  card.pos=getMarketPos(2)
  take(2,true)
  assert(first.moves==before and second.moves==0)
  onObjectHover('Green',card)
  buy(2,'Green')
  messages=#chat
  onObjectEnterZone(hand,card)
  assert(#chat==messages)
  assert(first.moves==before and second.moves==0)
  assert(chat[#chat-1]=='Both convoys are in this column. Move one of them back one space.')
  -- The buyer moves one by hand. A second purchase now has just one target.
  second.pos=route[7]
  buy(2)
  assert(first.moves==before+1 and second.moves==0)
  check(first,route[1])

  -- Sharing a site never requires a choice. Only one piece moves.
  first.pos,second.pos=route[5],route[5]
  before=first.moves+second.moves
  local priorChecks=departureChecks
  take(5,true)
  assert(first.moves+second.moves==before and departureChecks==priorChecks)
  buy(5)
  assert(first.moves+second.moves==before+1 and departureChecks==priorChecks+1)
  local groups=convoyGroups(convoyRoute())
  assert(#groups[4]==1 and #groups[5]==1)
  buy(5)
  groups=convoyGroups(convoyRoute())
  assert(#groups[4]==2 and math.abs(first.pos.x-second.pos.x)>1.8)
  -- A figure at the start is ineligible even if the column matches both.
  first.pos,second.pos=route[1],route[9]
  before=first.moves
  buy(1)
  assert(first.moves==before)
  check(second,route[8])
  figures={one}
end

-- A manual pushback changes the next destination. Co-op figures can
-- start together and later occupy different sites.
one.pos=a[1].pos
seatedPlayerColors={'Blue','Green','Red'}
figures={two,one}
act()
check(one,a[2].pos) check(two,a[2].pos)
assert(math.abs(one.pos.x-two.pos.x)>1.8)
one.pos=a[1].pos
act()
check(one,a[2].pos) check(two,a[3].pos)
two.held_by_color='Blue'
act()
check(one,a[3].pos) check(two,a[3].pos)
assert(chat[#chat]:find('by hand'))
two.held_by_color=nil
-- Stop the bot's automatic chain immediately when either convoy finishes.
one.pos,two.pos,passed=b[4].pos,a[4].pos,true
local original=getRivalDrawStack
local before=draws
function getRivalDrawStack()assert(draws<=before+1) return original()end
act()
assert(temple(one.pos) and hiddenSite(two.pos))
assert(options.chapterLossRound==round and Campaign.lastRound()==round and roundComplete())
one.pos=a[1].pos
assert(not Campaign.goalMet({{color='Blue',templeOrder=1},{color='Green',templeOrder=2}},2))
assert(chat[#chat]:find('Chapter 5 lost',1,true))
print('Chapter 5 convoy route, Dig outcomes, purchases, pickup cooldown, Take and deal reminders, co-op and immediate defeat passed')
""")
