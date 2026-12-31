"""Exercise rival scoring, discovery and Owl passages without a running TTS game."""
from pathlib import Path
from lupa.lua52 import LuaRuntime

src = Path(__file__).resolve().parents[1] / "src"
script = (src / "Global.ttslua").read_text(encoding="utf8")


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


lua = LuaRuntime()
lua.execute("SetupParts={historyReady=true}")
lua.execute("function Vector(x,y,z) return {x,y,z,x=x,y=y,z=z} end")
lua.globals().RESEARCH_TRACK_DATA = lua.execute((src / "ResearchTrackData.ttslua").read_text(encoding="utf8"))
lua.execute(
    part("SITE_OFFSETS ", "solo ") +
    part("local function resizeFill(", "-- Draw over the corners") +
    part("local scoreboardCategories =", "function createGlobalXml(") +
    part("local function updateRoundButton(", "function setupButtons()") +
    part("function recalculateFromScores(", "function getVpValue(") +
    part("function getVpValue(", "-- score empty idol slots") +
    part("function toggleScoreboardButton(", "-- MARK: EVENTS") +
    part("local function rivalTakeIdol(", "function rivalTurnCoroutine()") +
    part("local function rivalTakeSilverTile(", "function getResearchObjects()") +
    """
local function noop() end
local scores, messages = {}, {}
local zones = {red={},blue={},penalty={},deck={},discard={}}
local stack = {20,1,20}
local slot = {10,1,10}
local places = {templeTile={{1,2,3}},templeTileSilver={4,5,6}}
solo = {zones={idol={dupe='penalty',c='coin'},deck='deck',discard='discard'},
        acquiredStuffPositions=places,overflowIdolPositions={}}
soloStatus = {}
options = {solo=true,playerBoards={},researchTrack=1}
seatedPlayerColors = {'Red'}
COLOR_LIST = {'Blue','Red'}
PLAYER_VARS = {Red={allZoneGuid='red'},Blue={allZoneGuid='blue'}}
Player = {Red={getHandObjects=function() return {} end}}
Player.Blue = Player.Red
PLAYERMAT_STATE_TO_LEADER = {}
RESEARCH_TOKENS = {}
local colors,active,fearCalls={},{},0
UI = {setAttribute=function(id,k,v)
 if k=='text' then scores[id]=v elseif k=='color' then colors[id]=v elseif k=='active' then active[id]=v end
end,getAttribute=function(id,k)return active[id]end}
function resolveFearFromGuardians()fearCalls=fearCalls+1 end
wait=noop
round,doneLoading=1,true
function isSeated(c)return c=='Blue' or c=='Red' end
function scoreUncoveredIdolSlots() return 0 end
function broadcastToAll(s) table.insert(messages,s) end
function getPlayerName(c) return c end
Campaign={lastRound=function()return options.chapterLossRound or 5 end}
""" + part("function Campaign.setHistoryVisible(", "function Campaign.finish()") + """
BUTTON_BLOCK_GUID='controls'
buttonLabels={ready1='Calculate Scores',ready2='Final Scores',confirm='Confirm',busy='Scoring'}
local main,previewButton={index=0},{index=3,click_function='toggleScoreboardButton'}
local controls={
 getButtons=function()return options.scorePreview==false and {main} or {main,previewButton} end,
 editButton=function(b)
  assert(b.index==0 or b.index==3)
  local target=b.index==0 and main or previewButton
  for k,v in pairs(b)do target[k]=v end
 end
}
function getObjectFromGUID(id)
  if id==BUTTON_BLOCK_GUID then return controls end
  return {
    getObjects=function() return zones[id] end,
    getPosition=function() return id=='coin' and slot or stack end,
    getButtons=function() return {{click_function='toggleScoreboardButton'}} end
  }
end
function listToText() return 'Both' end
function card(tag,kind,down,desc)
  local c={type='Card',tags={tag},gm_notes=kind,is_face_down=down,description=desc}
  c.hasTag=function(t) return tag==t end
  c.getGMNotes=function() return kind end
  c.getDescription=function() return desc end
  c.getName=function() return '' end
  c.setPositionSmooth=function(pos) assert(not c.dest) c.dest=pos end
  c.setRotationSmooth=function(rot) c.is_face_down=rot==facedown end
  return c
end
function deck(cards,down)
  return {type='Deck',is_face_down=down,getObjects=function() return cards end,
          getData=function() return {ContainedObjects={}} end}
end
SearchLib={atPosition=function() return {} end}
local kinds={'c','s','t','p','fa','ftt','d','r','e','u','g','o'}
local purple=card('action','purple',false,'site')
for u=0,#kinds do
  for d=0,8 do
    for variant=1,5 do
      soloStatus.purpleSite=nil
      zones.deck,zones.discard={},{}
      if variant==2 then soloStatus.purpleSite=true
      elseif variant==3 then zones.deck={purple}
      elseif variant==4 then zones.discard={deck({purple})}
      elseif variant==5 then soloStatus.purpleSite=false end
      for _,stacked in ipairs({false,true}) do
        zones.red,zones.penalty={},{}
        for i=1,u do table.insert(zones.red,card('idol',kinds[i],false)) end
        local hidden={}
        for i=1,d do table.insert(hidden,card('idol',kinds[i],true)) end
        if stacked and d>1 then hidden={deck(hidden,true)} end
        for _,obj in ipairs(hidden) do table.insert(zones.red,obj) end
        local expected=3*u+2*d+((variant>1 and variant<5) and u+d or 0)
        assert(scoreRivalIdols(zones.red)==expected)
        zones.penalty=hidden
        assert(scoreRivalIdols(zones.red)==expected)
      end
    end
  end
end
zones.penalty={}
zones.red={card('idol','c'),card('idol','c'),card('idol','t',true)}
-- Opening and closing must only read scores, even with the campaign encounter bonus.
options.campaign,options.chapter,soloStatus.encounters=true,5,2
options.scorePreview=false
toggleScoreboardButton(nil,'Blue')
assert(not active.scoreboard)
options.scorePreview=true
toggleScoreboardButton(nil,'Grey')
assert(not active.scoreboard)
toggleScoreboardButton(nil,'Blue')
assert(active.scoreboard and not active.totalSlot2 and scores.totalSlot1==13)
assert(scores.nameSlot1=='Antoinette' and colors.totalSlot1==Scoreboard.colors.Red and scores.idolSlot1==7)
toggleScoreboardButton(nil,'Black')
assert(not active.scoreboard)
soloStatus.encounters=1
toggleScoreboardButton(nil,'Blue')
assert(scores.totalSlot1==10 and #messages==0 and fearCalls==0)
options.campaign,options.chapter,soloStatus.encounters=false,nil,nil
calculateScores()
assert(scores.idolSlot1==7 and scores.totalSlot1==7 and #messages==1 and fearCalls==1)
toggleScoreboardButton(nil,'Blue')
toggleScoreboardButton(nil,'Blue')
assert(active.scoreboard and #messages==1 and fearCalls==1)
assert(scoreRivalIdols({deck(zones.red,false)})==8)
print('Passed 1,170 idol combinations inside and outside the penalty zone, including legacy saves')

-- A lone exiled Fear must score the same as a ritual pile of two or more.
do
 local oldSeats,oldSearch,oldJson,oldApi=seatedPlayerColors,SearchLib.atPosition,JSON,PlayermatApi
 seatedPlayerColors={'Blue'}
 options.playerBoards.Blue=6
 local pos,ritual={},{}
 PlayermatApi={getZonePosition=function(c,k)assert(c=='Blue' and k=='Ritual') return pos end}
 SearchLib.atPosition=function(p)if p==pos then return ritual else return {} end end
 JSON={decode=function(s)
  if s=='{1024' then return {id='1024',type='Starter',points=-2} end
  return {id='0000',type='Fear',points=-1}
 end}
 local fear,hidden=card('', '{0000'),card('', '{1024')
 zones.blue={fear,hidden}
 for _,test in ipairs({{{},-3},{{fear},-2},{{hidden},-1}}) do
  ritual=test[1]
  calculateScores(true)
  assert(scores.totalSlot1==test[2])
 end
 seatedPlayerColors,SearchLib.atPosition,JSON,PlayermatApi=oldSeats,oldSearch,oldJson,oldApi
 options.playerBoards.Blue=nil
 zones.blue={}
end
print('Passed Mystic scoring with individual exiled Fear and Hidden Fear')

-- One centered idol in Chapter 2, two on standard level II and upper Owl level I.
faceup,facedown,tileY='up','down',1.6
local site={pos=setmetatable({}, {__add=function(_,offset) return offset end})}
local function pickup(chapter,level,pair)
  options.campaign,options.chapter=chapter~=nil,chapter
  site.doubleIdol=pair
  local first,second=card('idol','c'),card('idol','s',true)
  SearchLib.atPosition=function(pos,filter)
    assert(filter=='isIdol')
    if pos==slot or pos==stack then return {} end
    if chapter==2 then assert(pos==SITE_OFFSETS.idolMiddle) return {first} end
    if pos==SITE_OFFSETS.idolLeft then return {first} end
    assert(pos==SITE_OFFSETS.idolRight)
    return {second}
  end
  rivalTakeSiteIdols(site,level)
  if chapter==2 and level==1 then assert(not first.dest) else assert(first.dest==slot) end
  if chapter==2 then assert(not second.dest) else assert(second.dest[1]==stack[1]) end
end
pickup(2,1)
pickup(2,2)
pickup(nil,2)
pickup(nil,1,true)
print('Passed Chapter 2, standard and Owl site pickups')

-- Run each passage with the other entrances occupied. A second research uses the lantern.
options.researchTrack=8
local owl=RESEARCH_TRACK_DATA[8]
local arrow,landing
function getDecisionArrow() return arrow end
function getResearchToken(name)
  return {setRotationSmooth=noop,setPositionSmooth=function(p) landing={name,p} end}
end
function chooseByDecisionArrow(list) return list[1] end
function rivalTakeResearchBonus(pos) return pos end
local count=0
for i,row in ipairs(owl.rows) do
  for j,path in ipairs(row.paths) do
    for _,gate in ipairs(path.secretGateways or {}) do
      count=count+1
      arrow=gate.direction
      soloStatus={magnifying={row=i,path=j},lantern={row=0},fulfilledObjectives={}}
      local idol=i==1
      local reward=card(idol and 'idol' or 'temple','s',idol,i==3 and '5' or '1')
      SearchLib.atPosition=function(pos,filter)
        if not filter then
          if pos==gate.pos then return {} end
          return {{getName=function() return 'Blue Magnifying Glass' end}}
        end
        if pos==gate.bonusPos[1] and filter==(idol and 'isIdol' or 'isTempleTile') then
          return {reward}
        end
        return {}
      end
      assert(rivalResearch('magnifying',true) and soloStatus.hasLantern)
      assert(landing[2][1]==gate.pos[1] and landing[2][3]==gate.pos[3])
      if idol then assert(reward.dest[1]==stack[1] and reward.is_face_down)
      else assert(reward.dest==(i==3 and places.templeTileSilver or places.templeTile[1])) end
      assert(rivalResearch('magnifying',true) and landing[1]=='lantern')
    end
  end
end
assert(count==6)
soloStatus={magnifying={row=1,path=1},fulfilledObjectives={}}
arrow='right'
assert(not rivalResearch('magnifying',true) and not soloStatus.hasLantern)

-- Red has more research but fewer combined research and temple points.
RESEARCH_TOKENS={'magnifying'}
seatedPlayerColors={'Red','Blue'}
function getResearchToken(name,color)
  return {getPosition=function() return {0,0,color=='Red' and 3.3 or -1.4} end}
end
SearchLib.atPosition=function() return {} end
local function tile(v) return card('temple','',false,tostring(v)) end
zones.red={tile(1),card('idol','c')}
zones.blue={tile(5),tile(1),tile(1)}
calculateScores()
assert(scores.totalSlot1==15 and scores.totalSlot2==15)
assert(scores.nameSlot1=='Blue' and colors.totalSlot1==Scoreboard.colors.Blue and scores.nameSlot2=='Red')
assert(seatedPlayerColors[1]=='Red' and seatedPlayerColors[2]=='Blue')
assert(messages[#messages]=='Blue wins by tiebreaker!')
print('Passed all six Owl passages, lantern follow-up, top row and combined tiebreak')

-- Score the real Spider track. The temple stack has no scoring area of its own.
options.researchTrack=7
RESEARCH_TOKENS={'magnifying','journal','lantern'}
zones.red,zones.blue={},{}
local spider=RESEARCH_TRACK_DATA[7]
local slots,positions={},{}
DARK_TABLET_DATA={bucketSize={1,1,1}}
function getDarkTabletBucketPos(i) return i end
SearchLib.inArea=function()return {1} end
SearchLib.atPosition=function(pos) return slots[pos] or {} end
function getResearchToken(name,color)
  local p=positions[color][name]
  if p then return {getPosition=function() return p end} end
end
local function at(row)
  local p=spider.rows[row].bucketData.pos
  return Vector(p[1],p[2],p[3])
end
positions.Red={magnifying=at(12),journal=at(14)}
positions.Blue={magnifying=at(13),journal=at(12)}
calculateScores(true)
assert(scores.nameSlot1=='Blue' and scores.researchSlot1==6 and scores.researchSlot2==3)
local first=spider.templePositions[1]
slots[first]={{getName=function()return 'Red Magnifying Glass' end,getDescription=function()return 'Red' end}}
positions.Red={magnifying=first,journal=at(2)}
positions.Blue={magnifying=at(2),journal=spider.researchTokenLeft}
calculateScores()
assert(scores.nameSlot1=='Red' and scores.researchSlot1==53 and scores.researchSlot2==20)
print('Passed Spider preview, final scoring, numbered temple space and unadvanced notebook')

-- Same altar majority and tablet usage, once with a rival and once with a human Red.
options.researchTrack=7
RESEARCH_TRACK_DATA[7]={altarData={{position=0,value=3}},altarOffsets={1,2}}
RESEARCH_TOKENS={}
DARK_TABLET_DATA={bucketVp={-1,-2,-2,-3,-3,-4,-5}}
function getDarkTabletBucketPos(i) return i end
SearchLib.inArea=function(i) return i<=2 and {} or {1} end
SearchLib.atPosition=function(p) return p==2 and {1,2} or {1} end
zones.red,zones.blue={},{}
calculateScores()
assert(scores.nameSlot1=='Red' and scores.altarsSlot1==3 and scores.darkTabletsSlot1==0 and scores.totalSlot1==3)
assert(scores.nameSlot2=='Blue' and scores.totalSlot2==-2)
options.solo=false
calculateScores()
assert(scores.darkTabletsSlot1==-4 and scores.totalSlot1==-1 and scores.totalSlot2==-2)
options.researchTrack=1
SearchLib.atPosition=function()return {} end
zones.red,zones.blue={tile(2)},{tile(6)}
calculateScores(true)
assert(scores.nameSlot1=='Blue' and scores.totalSlot1==6 and scores.templeSlot1==6 and colors.nameSlot2==Scoreboard.colors.Red)
zones.red={tile(6)}
calculateScores()
assert(scores.nameSlot1=='Red' and scores.nameSlot2=='Blue' and messages[#messages]=='Both are tied!')
-- Starting final scoring hides the optional preview without shifting other buttons.
round,roundReady,finalScoresReady=5,true,false
options.scorePreview=true
updateRoundButton(true)
assert(previewButton.width==0 and previewButton.height==0 and previewButton.label=='')
assert(not active.scoreboard and main.label=='Calculate Scores')
updateRoundButton(false)
assert(previewButton.label=='Scores' and previewButton.width>0 and main.width==0)
updateRoundButton(true)
local timers={}
Wait={time=function(fn,delay) timers[delay]=fn end}
function roundComplete()return true end
function printToAll()end
local function click(alt) calculateScoresButton(controls,'Blue',alt) end
click()
timers[0.2]()
assert(main.label=='Confirm')
click()
assert(main.label=='Final Scores' and active.scoreboard and active.scoreRecalculate and not active.scoreActions)
local fearBefore=fearCalls
click()
click()
assert(active.scoreboard and fearBefore==fearCalls and previewButton.label=='')
recalculateFromScores({color='Blue'})
timers[0.2]()
assert(scores.scoreRecalculate=='Confirm Recount' and fearCalls==fearBefore)
timers[4]()
assert(scores.scoreRecalculate=='Recalculate Scores' and main.label=='Final Scores')
click(true)
timers[0.2]()
recalculateFromScores({color='Blue'})
assert(fearCalls==fearBefore+1 and main.label=='Final Scores' and previewButton.width==0)
print('Passed final scoring controls, reopening, confirmation timeout and recount')
-- Preview never submits chapter results. Detect rewards even inside decks, excluding the rival.
local calls=0
Campaign.recordFinalScore=function(rows,cards)
 calls=calls+1
 assert(cards['2112'] and cards['2115'] and not cards['2108'] and #rows==2)
end
JSON={decode=function(text)return {id=text:sub(2),points=1,type='Item'} end}
finalScoresReady=false
options.campaign,options.solo,options.chapter,options.scorePreview=true,true,2,false
zones.red={card('item','{2108')}
local stack=deck({},false)
stack.getData=function()return {ContainedObjects={{GMNotes='{2115'}}} end
zones.blue={stack,card('item','{2112')}
calculateScores(true)
assert(calls==0 and not active.scoreActions and not active.scoreRecalculate)
calculateScores()
calculateScores()
assert(calls==2 and #controls.getButtons()==1 and active.scoreActions and main.label=='Final Scores')
-- A tide loss can replace an open preview or a campaign review. Keep the
-- numbers available without opening either window automatically.
round,options.chapter,options.chapterLossRound=2,4,2
finalScoresReady=false
active.scoreboard,active.historyPanel,active.storyMap=true,true,true
local priorFear=fearCalls
calculateScores()
assert(calls==3 and #controls.getButtons()==1 and finalScoresReady and not active.scoreboard and not active.historyPanel and not active.storyMap)
click()
assert(active.scoreboard and not active.historyPanel and scores.totalSlot1 and calls==3)
showCampaignHistory()
assert(not active.scoreboard and active.historyPanel and not active.storyMap)
active.storyMap=true
toggleScoreboardButton(nil,'Blue')
assert(active.scoreboard and not active.historyPanel and not active.storyMap)
toggleScoreboardButton(nil,'Blue')
assert(not active.scoreboard and calls==3 and fearCalls==priorFear)
calculateScores()
assert(active.scoreboard and not active.historyPanel and calls==4 and #controls.getButtons()==1 and fearCalls==priorFear)
print('Passed silent tide loss, final scores on demand and switching views')
print('Passed midgame scores, encounter bonus, stable tied rankings and final score toggling')
print('Passed Spider altar majority and rival exemption with human penalties intact')
""")
