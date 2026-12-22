from pathlib import Path
from lupa import LuaRuntime
s=(Path(__file__).resolve().parents[1]/'src/Global.ttslua').read_text(encoding='utf8')
def part(a,b):
 st=s.index(a)
 return s[st:s.index(b,st)]
lua=LuaRuntime()
lua.execute("""
Campaign={}
COLOR_LIST={'Blue','Red','Yellow','Green'}
manualSeats={Blue=true,Green=true}
options={campaign=true,chapter=2,chapterMode='Student',expansions={promos=true,missingExpedition=true},plotSeat='Green',basicLeaders={Blue='Prospector'},playerBoards={Blue=9,Green=2},unlocked={['2118']=true,['2213']=true},plotCards={'2102'},rescued={}}
round=0
Player={}
Time={time=1}
Turns={}
local boards,attrs,messages,chat={},{},{},{}
for _,color in ipairs(COLOR_LIST) do
 local state=11
 boards[color]={getStateId=function()return state end,setState=function(v)state=v end}
 Player[color]={color=color,seated=false,changeColor=function(to)
  assert(not Player[to].seated)
  Player[to].steam_name=Player[color].steam_name
  Player[to].seated=true
  Player[color].seated=false
 end}
end
Player.Blue.seated=true Player.Blue.steam_name='Alex'
Player.Green.seated=true Player.Green.steam_name='Sam'
PlayermatApi={getPlayermats=function(c)return c and boards[c] or boards end}
function isSeated(c) return Player[c].seated or c=='Red' end
function getPlayerName(c) return Player[c].steam_name end
function getSeatedPlayers() local r={} for _,c in ipairs(COLOR_LIST) do if Player[c].seated then table.insert(r,c) end end return r end
function broadcastToAll(m) table.insert(messages,m) end
function printToAll(m) table.insert(chat,m) end
function startLuaCoroutine(g,n) assert(_G[n]()==1) end
Wait={frames=function(fn) fn() end}
local xml={}
UI={
 setAttribute=function(id,k,v) assert(attrs[id],id) attrs[id][k]=v end,
 getAttribute=function(id,k) return attrs[id][k] end,
 getXmlTable=function()return xml end,
 setXmlTable=function(x)xml=x end
}
function register(list)
 for _,node in ipairs(list) do
  local a=node.attributes
  if a.id then assert(not attrs[a.id],a.id) attrs[a.id]=a end
  if node.children then register(node.children) end
 end
end
"""+part('local manualLeaderNames','local BASIC_LEADERS')+part('Campaign.tracks =','function createGlobalXml')+part('function checkToggle','-- MARK: SETUP')+part('local function ownsManualSeat','function prepareLeaderSelectionCoroutine')+part('function menuStart(_, value, _)','function menuStartSolo()')+"""
local picker={}
Campaign.controls(picker,xml)
register(xml)
register(picker)
for _,c in ipairs(COLOR_LIST) do
 for _,k in ipairs({'manualRow','manualName','manualTitle','manualContinue','manualHeader'}) do attrs[k..c]={} end
end
for _,k in ipairs({'continueMenu','promos','missingExpedition','expeditionLeaders','surpriseShipment'}) do attrs[k]={} end
Campaign.layout()
assert(attrs.historyButton.active and attrs.plotSeatFrame.active)
assert(attrs.manualTitleBlue.text=='Choose Chapter' and attrs.historyButton.text=='Custom Scenario Settings')
assert(attrs.chapterChoiceFrame.offsetXY=='0 206' and attrs.chapterModeFrame.offsetXY=='0 170')
assert(attrs.manualRowGreen.offsetXY=='0 130' and attrs.manualRowBlue.offsetXY=='0 90' and attrs.historyButton.offsetXY=='0 52')
assert(attrs.loadCode.active and not attrs.loadCode.interactable and not attrs.generateCode.active)
assert(attrs.closeCode.onClick=='campaignCodeDone' and attrs.loadCode.onClick=='loadCampaignCode')
showCampaignHistory()
editCampaignCode(nil,'   ','campaignCode')
assert(not attrs.loadCode.interactable)
editCampaignCode(nil,'not a code','campaignCode')
assert(attrs.loadCode.interactable)
campaignCodeDone()
assert(not attrs.historyPanel.active and #messages==0 and options.chapter==2)
makeCampaignCode()
assert(not options.lastCampaignCode and #chat==0)
round=4 manualSeats=nil
Campaign.finish()
assert(#chat==0 and attrs.historyPanel.active and not attrs.campaignCodeFrame.active and attrs.generateCode.active and not attrs.loadCode.active)
assert(Campaign.journal.pastPlots=='13, 21' and Campaign.journal.newPlots=='')
assert(attrs.earned2118.isOn and not attrs.earned2112.isOn)
markChapterBox(nil,nil,'check_2_1')
markChapterBox(nil,nil,'check_2_4')
editChapterScore(nil,'-3.5','sheetScore1')
editChapterScore(nil,'0','sheetScore2')
assert(attrs.tick_2_1.active and attrs.tick_2_4.active and attrs.sheetTotal.text=='-3.5')
attrs.earned2112.isOn=true attrs.rescue3.isOn=true
campaignSetting(nil,'13, 21','newPlots')
makeCampaignCode()
assert(#chat==0)
campaignSetting(nil,'36, 18','newPlots')
makeCampaignCode()
local code=options.lastCampaignCode
assert(#chat==1 and chat[1]:find(code,1,true) and attrs.campaignCode.readOnly)
assert(not attrs.generateCode.active and attrs.closeCode.width==342)
campaignCodeDone()
assert(not attrs.historyPanel.active)
showCampaignHistory() Campaign.finish() makeCampaignCode()
assert(#chat==1 and attrs.campaignCode.text==code and options.chapter==2 and options.unlocked['2112']==nil)
local data=Campaign.decode(' '..code..' ')
assert(not pcall(Campaign.decode,code:lower()))
assert(data.sheet[1].score=='-3.5' and data.sheet[2].score=='0' and data.sheet[3].score=='')
assert(data.sheet[2].checks==9)
assert(data.plotOrigins.p13==1 and data.plotOrigins.p21==1 and data.plotOrigins.p36==2)
assert(attrs.sheetStars1.text=='13,21' and attrs.sheetStars2.text=='36,18')
assert(data.chapter==3 and data.chapterMode=='Student' and data.plotSeat=='Green' and data.assistants[3])
assert(data.unlocked['2118'] and data.unlocked['2112'] and data.pastPlots=='13, 21' and data.newPlots=='36, 18')
assert(data.leaders.Blue==9 and data.leaders.Green==2 and data.expansions.promos and not data.expansions.surpriseShipment)
for i=1,#code do
 local typo=code:sub(1,i-1)..(code:sub(i,i)=='9' and '8' or '9')..code:sub(i+1)
 assert(not pcall(Campaign.decode,typo))
end
print('End review, one chat post, carry-forward, input validation and co-op decode passed')
round=0 Campaign.journal=nil manualSeats={Blue=true,Green=true}
options={campaign=true,chapter=1,chapterMode='Normal',expansions={}}
Player.Green.steam_name,Player.Blue.steam_name='Alex','Sam'
doneLoading=true
Campaign.clearCode()
Campaign.layout()
assert(attrs.chapterCodeFrame.active and not attrs.historyButton.active and not attrs.historyPanel.active)
assert(attrs.manualContinueBlue.text=='Continue')
local before=#messages
editCampaignCode(nil,code..'Q','chapterCode')
assert(#messages==before and attrs.manualContinueBlue.text=='Load Code' and attrs.manualContinueGreen.text=='Load Code')
menuStart(nil,'4')
assert(not attrs.historyPanel.active and #messages==before+1 and messages[#messages]:match('Invalid code'))
assert(options.chapter==1 and Player.Blue.steam_name=='Sam' and Campaign.code==code..'Q')
editCampaignCode(nil,' ','chapterCode')
assert(attrs.manualContinueGreen.text=='Continue')
editCampaignCode(nil,code,'chapterCode')
menuStart(nil,'4')
assert(attrs.historyPanel.active and attrs.campaignCode.text=='' and attrs.chapterCode.text=='' and Campaign.code=='')
assert(attrs.manualContinueBlue.text=='Continue' and attrs.manualContinueGreen.text=='Continue')
assert(not attrs.chapterCodeFrame.active and attrs.historyButton.active and attrs.loadCode.active)
assert(attrs.pastPlots.text=='13, 21' and attrs.newPlots.text=='36, 18' and attrs.rescue3.isOn)
assert(attrs.earned2118.isOn and attrs.earned2112.isOn and not attrs.loadCode.interactable)
campaignCodeDone()
assert(not attrs.historyPanel.active and not setupInProgress)
print('Menu order, inline Load Code, error handling and editable review passed')
assert(options.chapter==3 and options.chapterMode=='Student' and Player.Blue.steam_name=='Alex' and Player.Green.steam_name=='Sam')
assert(boards.Blue.getStateId()==9 and boards.Green.getStateId()==2)
assert(Campaign.readHistory(3) and options.unlocked['2112'] and options.unlocked['2213'] and options.unlocked['2102'] and options.plotCards[1]=='2121' and options.plotCards[2]=='2211')
assert(options.plotSeat=='Green' and options.rescued[1]=='b22096')
assert(attrs.chapterChoice.value==2 and attrs.chapterMode.value==1)
print('Co-op seat swap, leader restore and setup readback passed')
for count=1,2 do
 Player.Green.seated=count==2
 for n=1,6 do
  for _,mode in ipairs({'Normal','Student','Arnakologist'}) do
   local payload={chapter=n,chapterMode=mode,players=count==1 and {'Blue'} or {'Blue','Green'},
    leaders={Blue=9,Green=2},names=data.names,expansions=data.expansions,assistants={},storyMarks={},
    unlocked={},pastPlots='',newPlots=''}
   if n>1 then
    payload.pastPlots='13,15,16,18,19,20,21'
    payload.newPlots='23,25,26,29,30,31,36'
    for i=1,3*n-1 do payload.unlocked[Campaign.earned[i][1]]=true end
   end
   if n>=3 then for i=1,4 do payload.assistants[i]=n~=4 or i<3 end end
   if n>1 then payload.storyMarks=Campaign.unpackPaths(n==6 and 19123480 or 6227216) end
   if n==6 then payload.plotOrigins={p13=1,p15=2,p16=3,p18=4} end
   local saved=Campaign.encode(payload)
   local d=Campaign.decode(saved)
   assert(d.chapter==n and d.chapterMode==mode and #d.players==count)
   assert(Campaign.packPaths(d.storyMarks)==Campaign.packPaths(payload.storyMarks))
   if n==6 then
    assert(d.plotOrigins.p13==1 and d.plotOrigins.p15==2 and d.plotOrigins.p16==3 and d.plotOrigins.p18==4 and d.plotOrigins.p23==5)
    local complete=Campaign.completedPaths(d.storyMarks)
    assert(complete[1] and complete[3] and not complete[6] and d.unlocked['2210'])
   end
   if count==1 then
    Player.Blue.changeColor('Yellow')
    if options.chapter==1 then
     editCampaignCode(nil,saved,'chapterCode')
     menuStart(nil,'4')
    else
     showCampaignHistory()
     editCampaignCode(nil,saved,'campaignCode')
     assert(attrs.loadCode.interactable and attrs.manualContinueBlue.text=='Continue')
     loadCampaignCode()
    end
    assert(attrs.historyPanel.active==(n>1) and options.chapter==n and options.chapterMode==mode)
    assert(attrs.manualContinueBlue.text=='Continue')
    campaignCodeDone()
    assert(not attrs.historyPanel.active and options.chapter==n and options.chapterMode==mode)
    assert(Player.Blue.seated and not Player.Yellow.seated and options.plotSeat==nil)
   end
  end
 end
end
print('All 36 chapter, difficulty and player combinations passed')
local d=Campaign.decode('24_8TI047BU')
assert(Campaign.encode(d)=='24_8TI047BU')
d.chapter=6
d.storyMarks=Campaign.unpackPaths(21772799)
d.pastPlots='21, 13, 23, 20, 16'
d.newPlots='18, 15, 30, 31, 25, 29, 19, 26, 36'
d.plotOrigins={p21=1,p13=2,p23=3,p20=4,p16=4}
for i,score in ipairs({'-8192','-31','0','31.5','32','8191.5'}) do
 d.sheet[i]={checks=i,score=score}
end
local packed=Campaign.encode(d)
local restored=Campaign.decode(packed)
assert(restored.pastPlots==d.pastPlots and restored.newPlots==d.newPlots)
for key,v in pairs(d.plotOrigins) do assert(restored.plotOrigins[key]==v) end
for i,row in ipairs(d.sheet) do
 assert(restored.sheet[i].checks==row.checks and restored.sheet[i].score==row.score)
end
print('Compact map plots, card order, score limits and chapter origins passed')
options.campaign=false
showManualChoices()
assert(attrs.manualTitleBlue.text=='Choose your leader' and not attrs.historyButton.active and not attrs.chapterCodeFrame.active)
assert(not attrs.chapterModeFrame.active and not attrs.chapterChoiceFrame.active and attrs.manualRowBlue.offsetXY=='0 52')
options.campaign=true
Player.Green.seated=false
showManualChoices()
assert(attrs.chapterChoiceFrame.offsetXY=='0 166' and attrs.chapterModeFrame.offsetXY=='0 130')
showCampaignHistory()
editCampaignCode(nil,'24_8TI047BU','campaignCode')
loadCampaignCode()
assert(attrs.historyPanel.active and options.chapter==2 and attrs.earned2118.isOn and attrs.earned2113.isOn)
assert(attrs.circle_h4.active and attrs.circle_f1.active and not attrs.circle_h5.active)
assert(attrs.sheetStars1.text=='16' and attrs.newPlots.text=='16')
markStoryPath(nil,nil,'pathMark_h4')
assert(attrs.sheetStars1.text=='' and attrs.newPlots.text=='')
markStoryPath(nil,nil,'pathMark_h4')
assert(attrs.sheetStars1.text=='16' and attrs.newPlots.text=='16')
assert(attrs.tick_1_1.active and not attrs.tick_1_2.active and attrs.tick_1_3.active and attrs.tick_1_4.active)
assert(attrs.sheetScore1.text=='5' and attrs.sheetTotal.text=='5')
attrs.earned2113.isOn=false
campaignCodeDone()
assert(not attrs.historyPanel.active and not setupInProgress)
local started=false
function uiOff()end
function closeSplashScreen()end
function startLuaCoroutine(g,n) assert(n=='setupGame') started=true end
menuStart(nil,'4')
assert(Campaign.packPaths(options.storyMarks)==57856)
assert(started and options.unlocked['2118'] and not options.unlocked['2113'])
print('Standard picker, solo custom settings, Done and Continue with edited rewards passed')
""")
lua.execute("""
local function empty()end
local vec={__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)
 if type(x)=='table' then x,y,z=x[1],x[2],x[3] end
 return setmetatable({x=x,y=y,z=z},vec)
end
local data={lvl1={},lvl2={}}
local cards={}
for i=1,12 do
 local list=i<=8 and data.lvl1 or data.lvl2
 list[#list+1]={pos=Vector(i,1,i)}
 cards[i]={guid=i}
end
options={chapter=2,chapterMode='Normal'}
seatedPlayerColors={'Blue','Red'}
function getBoardData()return data end
BAG_GUIDS={}
function getObjectFromGUID()return {} end
JSON={decode=function()return {cost=3} end}
SITE_OFFSETS={idolMiddle=Vector(0,0,0),guardian=Vector(0,0.05,0.7)}
local market={getObjects=function()return cards end}
decks={items=market,artifacts=market,idols={}}
local count,locked=0,{}
function campaignTake(stack,p,rot,id)
 if id=='5f46af' or id=='78827c' then
  return {setLock=function(value) locked[id]=value end}
 elseif stack==market then
  count=count+1
  assert(p.x==count and p.y==1 and p.z==count+(count<=8 and 0.95 or 0))
 end
end
function campaignCard()return {setPosition=empty,setRotation=empty,setLock=empty,addTag=empty} end
wait=empty
watchEncounterReward=empty
"""+part('local function takeCampaignSite(','local function campaignFigure')+"""
for _,mode in ipairs({'Normal','Arnakologist'}) do
 options.chapterMode=mode
 count=0
 assert(Campaign.sites({getQuantity=function()return 4 end,setRotation=empty,setPosition=empty}) and count==12)
end
assert(locked['5f46af'])
print('Chapter 2 supply positions and locked research overlay passed')
options.chapter=3
SITE_OFFSETS.idolLeft,SITE_OFFSETS.idolRight=SITE_OFFSETS.idolMiddle,SITE_OFFSETS.idolMiddle
decks.sites1,decks.sites2,decks.guardians={},{},{}
function getObjectFromGUID()return {putObject=empty} end
for _,players in ipairs({{'Blue','Red'},{'Blue','Green','Red'}}) do
 seatedPlayerColors=players
 local sites,guardians={},0
 -- The two level 2 tiles share a GUID. The wrong one appears first.
 local tiles={{guid='4bae7c',gm_notes='jz',index=0},{guid='4bae7c',gm_notes='fsaj',index=1}}
 function decks.sites2.getObjects() return tiles end
 function decks.sites2.takeObject(args)
  assert(args.position.x==12 and args.position.z==12 and args.guid==nil)
  sites[12]=tiles[args.index+1].gm_notes
  return {}
 end
 function campaignTake(stack,p,rot,id)
  if stack==decks.sites1 or stack==decks.sites2 then
   assert(p.z==p.x)
   sites[p.x]=id
  elseif stack==decks.guardians then
   assert(p.z==p.x+SITE_OFFSETS.guardian.z)
   guardians=guardians+1
  end
 end
 assert(Campaign.sites({isDestroyed=function()return false end}))
 assert(guardians==7*(#players-1))
 -- Left column from bottom to top: compass + ruby, tablet + ruby, level II.
 assert(sites[1]=='db2bf3' and sites[5]=='f71379' and sites[9]=='3b6bd8')
 if #players==3 then
  assert(sites[4]=='1d796c' and sites[8]=='b52560' and sites[12]=='fsaj')
 else
  assert(not sites[4] and not sites[8] and not sites[12])
 end
end
print('Chapter 3 tunnel order and co-op level 2 site passed')
options={chapter=4,chapterMode='Normal',researchTrack=2}
RESEARCH_TRACK_DATA=(function()
"""+(Path(__file__).resolve().parents[1]/'src/ResearchTrackData.ttslua').read_text(encoding='utf8')+"""
end)()
"""+part('function Campaign.chapter()', 'function setupCampaignMisc()')+"""
function campaignFigure()end
function Campaign.storyDecks()
 return {getQuantity=function()return (#seatedPlayerColors-1)*4 end,setRotation=empty,setPosition=empty}
end
PLAYER_VARS={Blue={},Green={}}
local blockers={}
BAG_GUIDS.blocking='blocking'
local waveZ={-23.36,-19.26,-10.84,-6.02,2.38}
faceup,facedown='up','down'
for _,players in ipairs({{'Blue','Red'},{'Blue','Green','Red'}}) do
 seatedPlayerColors=players
 local markers=0
 -- The plane, a Twisted Paths site and a Missing Expedition site all use 1eee42.
 local tiles=#players==2 and {'sz','ssi','t3','cssv','ctt'} or {'cssv','ctt','ssi','sz','t3'}
 local guardians,sites={},{}
 function decks.sites1.getObjects()
  local list={}
  for i,notes in ipairs(tiles) do
   list[i]={gm_notes=notes,index=i-1,guid=({ssi='604de9',ctt='4e4290'})[notes] or '1eee42'}
  end
  return list
 end
 function decks.sites1.takeObject(args)
  local p=args.position
  assert(args.guid==nil and args.rotation==facedown and guardians[p.x]<p.y)
  sites[p.x]=table.remove(tiles,args.index+1)
  return {}
 end
 local tilePlaced,glasses,journals=false,{},{}
 function getResearchToken(kind,color)
  if color=='Red' then assert(kind=='magnifying') return {setPosition=empty} end
  if kind=='journal' then return {setPosition=function(p) journals[color]=p end} end
  local glass={pos=Vector(color=='Blue' and 18.37 or 15.23,1.73,-27.1)}
  glasses[color]=glass
  glass.getPosition=function()return glass.pos end
  glass.setPosition=function(p)glass.pos=p end
  glass.setLock=function(v)assert(v~=tilePlaced) glass.locked=v end
  return glass
 end
 locked['78827c']=false
 function getObjectFromGUID(id)
  if id=='blocking' then return blockers end
  return {getPosition=function()return {setAt=function()return Vector(0,2,0) end} end}
 end
 function campaignTake(stack,p,rot,id)
  if stack==decks.guardians then
   assert(rot==facedown and id==nil)
   guardians[p.x]=p.y
  end
  if id=='78827c' then return {setLock=function(v) locked[id]=v end} end
  if id=='3d25c6' then
   for i=1,#players-1 do
    local g=glasses[players[i]]
    assert(g.locked and g.pos.y>p.y and journals[players[i]].z>p.z)
    assert(g.pos.z==p.z)
   end
   tilePlaced=true
  end
  if stack==blockers then
   markers=markers+1
   assert(p.x==7 and p.z==waveZ[markers])
   return {setName=empty,removeTag=empty,setLock=function(v)assert(v==false)end}
  end
 end
 assert(Campaign.chapter() and markers==5 and locked['78827c'] and tilePlaced)
 assert(sites[6]=='cssv' and sites[7]=='ctt')
 if #players==2 then
  assert(glasses.Blue.pos.x==13)
 else
  assert(math.abs(glasses.Blue.pos.x-14.57)<0.001)
  assert(math.abs(glasses.Green.pos.x-11.43)<0.001)
 end
 for _,glass in pairs(glasses) do assert(glass.locked==false) end
end
print('Chapter 4 five movable blockers on the left and locked research overlay passed')
options={chapter=6,chapterMode='Normal',chapterPaths={}}
Campaign.pathCards={}
for i=1,8 do options.chapterPaths[i]=true Campaign.pathCards[i]=i end
local remaining=8
local enc={type='Deck',getQuantity=function()return remaining end,isDestroyed=function()return remaining==1 end}
local placed={}
local function card(id)
 local c={type='Card'}
 c.setPosition=function(p) c.pos=p end
 c.setRotation=function(r) c.rot=r end
 c.addTag=function(tag) assert(tag=='chapterEncounter') placed[id]=c end
 return c
end
function getObjectFromGUID(id) if id==4 then return card(id) end end
function campaignTake(stack,p,rot,id)
 if stack==decks.idols then return end
 assert(stack==enc and remaining>1)
 remaining=remaining-1
 local c=card(id)
 c.setPosition(p)
 c.setRotation(rot)
 return c
end
assert(Campaign.sites(enc))
for i,site in ipairs(data.lvl1) do
 local c=placed[i>4 and i-4 or i+4]
 assert(c.rot.x==0 and c.rot.y==90 and c.rot.z==180)
 assert(c.pos.x==site.pos.x and math.abs(c.pos.z-site.pos.z-1.1)<0.001)
end
print('Chapter 6 portrait encounters including the last loose card passed')
""")
