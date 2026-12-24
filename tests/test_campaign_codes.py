from pathlib import Path
from lupa import LuaRuntime
s=(Path(__file__).resolve().parents[1]/'src/Global.ttslua').read_text(encoding='utf8')
def part(a,b):
 st=s.index(a)
 return s[st:s.index(b,st)]
lua=LuaRuntime()
lua.execute("""
Campaign={}
Hotseat={}
COLOR_LIST={'Blue','Red','Yellow','Green'}
manualSeats={Blue=true,Green=true}
options={campaign=true,chapter=2,chapterMode='Student',expansions={promos=true,missingExpedition=true},plotSeat='Green',basicLeaders={Blue='Prospector'},playerBoards={Blue=9,Green=2},unlocked={['2118']=true,['2213']=true},plotCards={'2102'},rescued={}}
round=0
Player={}
Time={time=1}
Turns={}
local boards,attrs,messages,chat,pickers={},{},{},{},{}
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
  if a.id and a.id:match('^manualChoice%a+$') then pickers[a.id]=node end
  if a.id=='chapterChoice' then
   assert(#node.children==6)
   for i,option in ipairs(node.children) do assert(option.value=='Chapter '..i) end
  end
  if a.id then assert(not attrs[a.id],a.id) attrs[a.id]=a end
  if node.children then register(node.children) end
 end
end
"""+part('local manualLeaderNames','local BASIC_LEADERS')+part('DECK_ZONE_GUIDS ', 'BUTTON_BLOCK_GUID ')+part('local SETUP_LABEL_COLOR','function createGlobalXml')+part('function clickSetupIdol','-- MARK: SETUP')+part('local function ownsManualSeat','function prepareLeaderSelectionCoroutine')+part('function menuStart(_, value, _)','function menuStartSolo()')+"""
local page=leaderSetupPage(xml)
table.insert(xml,page)
register(xml)
register({setupMenuPanel()})
assert(not attrs.planeChoice and not attrs.planeItem and not attrs.planeResources and not attrs.planeCancel)
-- A chapter briefing is private to each human, including in co-op.
do
 local original, seats=options,seatedPlayerColors
 assert(not attrs.chapterRulesButton and not attrs.guideBlueFrame.active)
 for _,color in ipairs({'Blue','Green','Yellow'}) do
  local panel=attrs['guide'..color]
  assert(panel.active~=false and panel.raycastTarget==false)
  assert(panel.allowDragging and panel.restrictDraggingToParentBounds)
  assert(panel.returnToOriginalPositionWhenReleased==false and panel.height==430)
  assert(attrs['guide'..color..'Frame'].rectAlignment=='UpperCenter')
 end
 -- Native drag positions aren't XML offsets. Fail if any guide action touches
 -- the draggable parent, including deactivating it when closing the guide.
 local setAttr=UI.setAttribute
 UI.setAttribute=function(id,k,v)
  assert(not attrs[id].allowDragging,'Changed drag parent '..id..' via '..k)
  setAttr(id,k,v)
 end
 for _,node in ipairs(xml) do
  local a=node.attributes
  if a.id and a.id:match('^guide') then
   assert(#node.children==1 and node.children[1].attributes.id==a.id..'Frame')
   assert(#node.children[1].children>0 and not node.children[1].attributes.active)
  end
 end
 local buttons={}
 local function getObjectFromGUID()return {createButton=function(b) table.insert(buttons,b) end} end
 local function componentUiToggleLabel()return 'Hide UI' end
 local function setupButtonsMisc()end
 local Wait={time=function() end}
"""+part('function setupButtons()', 'function getRightMostEmptyDarkTabletSpot(')+"""
 options={campaign=false}
 Campaign.startGuide(true)
 setupButtons()
 assert(#buttons==2 and buttons[2].label=='Hide UI')
 buttons={}
 options.campaign=true
 setupButtons()
 local toggle,info=buttons[2],buttons[3]
 assert(#buttons==3 and info.label=='Campaign Info' and info.click_function=='openCampaignInfo')
 assert(info.position[1]==toggle.position[1] and info.position[2]==toggle.position[2])
 assert(info.position[3]<toggle.position[3])
 for n=1,6 do
  for _,mode in ipairs({'Normal','Student','Arnakologist'}) do
   for _,coop in ipairs({false,true}) do
    options={campaign=true,chapter=n,chapterMode=mode}
    seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
    Campaign.startGuide(true)
    assert(attrs.guideBlueFrame.active and attrs.guideBlue.visibility=='Blue')
    assert(attrs.guideGreenFrame.active==coop and not attrs.guideYellowFrame.active and not attrs.guideRed)
    local title=attrs.guideBlueTitle.text
    assert(title:find(mode) and title:find('Chapter '..n) and title:find(n==2 and '4 rounds' or '5 rounds'))
    assert(attrs.guideBlueRow1Label.text=='Goal')
    local goal=attrs.guideBlueRow1Body.text
    if n==5 then assert(goal:find('temple') and goal:find('five rounds')) end
    if n==6 and mode=='Arnakologist' then assert(goal:find('reach the temple')) end
    if n==1 then assert(attrs.guideBlueRow2Body.text:find(coop and '2 boots' or '1 boot')) end
    for tab=1,4 do
     local attr=attrs['guideBlueTab'..tab]
     assert(attr.text and attr.onClick=='showChapterRules('..tab..')')
     showChapterRules(Player.Blue,tostring(tab))
     local count=0
     for i=1,6 do
      local row='guideBlueRow'..i
      local a,b=attrs[row..'Label'].text,attrs[row..'Body'].text
      if attrs[row].active then
       count=count+1
       assert(a~='' and b~='' and i==count and #b<=195,b)
      else assert(a=='' and b=='') end
     end
     assert(count>=4 and attrs.guideBlueFrame.height==94+56*count)
     assert(attrs.guideBluePaper.height==attrs.guideBlueFrame.height-6)
     if tab==1 and n>1 then assert(attrs['guideBlueRow'..count..'Label'].text:find('loss')) end
     if tab==4 then assert((attrs.guideBlueRow2Label.text=='Pigeons')==coop) end
     if tab==2 and n==1 then
      local label,rule=attrs.guideBlueRow1Label.text,attrs.guideBlueRow1Body.text
      if mode=='Arnakologist' then
       assert(label=='Overcome (Arnakologist mode)')
       assert(rule:find('owl') and (rule:find('eagle')~=nil)==coop)
       assert(rule:find('main action') and rule:find('twice the cost printed on its tile'))
      else
       assert(label=='Overcome' and rule:find('or an effect') and not rule:find('twice'))
      end
     end
     if tab==3 and n==1 then assert(attrs.guideBlueRow2Body.text:find(coop and '14 coins' or '7 coins')) end
     if coop then assert(attrs.guideGreenRow1Body.text==goal) end
    end
    closeChapterRules(Player.Blue)
    assert(not attrs.guideBlueFrame.active and attrs.guideGreenFrame.active==coop)
    _G[info.click_function](nil,'Blue')
    assert(attrs.guideBlueFrame.active and attrs.guideGreenFrame.active==coop)
    closeChapterRules(Player.Blue)
    if coop then closeChapterRules(Player.Green) end
    Campaign.startGuide(false)
    assert(not attrs.guideBlueFrame.active and not attrs.guideGreenFrame.active)
    _G[info.click_function](nil,'Red')
    _G[info.click_function](nil,'Yellow')
    assert(not attrs.guideYellowFrame.active)
    _G[info.click_function](nil,'Blue')
    assert(not attrs.guideGreenFrame.active)
    assert(attrs.guideBlueFrame.active and attrs.guideBlueRow1Body.text==goal)
    closeChapterRules(Player.Blue)
   end
  end
 end
 -- A Hotseat handoff before setup can leave the reported color out of
 -- sync with the visible panel. Both colors must operate the same window.
 options={campaign=true,chapter=1,chapterMode='Student'}
 seatedPlayerColors={'Green','Blue','Red'}
 Hotseat.campaignTurns=true
 Turns.turn_color='Blue'
 local guard=UI.setAttribute
 local visibilityChanges=0
 UI.setAttribute=function(id,k,v)
  if id=='guideGreen' and k=='visibility' then
   visibilityChanges=visibilityChanges+1
   assert(v=='Green|Blue')
   setAttr(id,k,v)
  else guard(id,k,v) end
 end
 Campaign.startGuide(true)
 assert(visibilityChanges==1 and attrs.guideGreenFrame.active and not attrs.guideBlueFrame.active)
 UI.setAttribute=guard
 local goal=attrs.guideGreenRow1Body.text
 showChapterRules(Player.Blue,'2')
 assert(attrs.guideGreenRow1Body.text~=goal and not attrs.guideBlueFrame.active)
 closeChapterRules(Player.Blue)
 assert(not attrs.guideGreenFrame.active and not attrs.guideBlueFrame.active)
 openCampaignInfo(nil,'Blue')
 assert(attrs.guideGreenFrame.active and attrs.guideGreenRow1Body.text==goal)
 Turns.turn_color='Green'
 closeChapterRules(Player.Green)
 openCampaignInfo(nil,'Red')
 assert(not attrs.guideGreenFrame.active and not attrs.guideBlueFrame.active)
 openCampaignInfo(nil,'Green')
 assert(attrs.guideGreenFrame.active and not attrs.guideBlueFrame.active)
 closeChapterRules(Player.Blue)
 assert(not attrs.guideGreenFrame.active)
 -- Loading mid-chapter leaves the shared guide closed until either player opens it.
 UI.setAttribute=setAttr
 Campaign.startGuide(false)
 UI.setAttribute=guard
 assert(not attrs.guideGreenFrame.active and not attrs.guideBlueFrame.active)
 openCampaignInfo(nil,'Blue')
 assert(attrs.guideGreenFrame.active)
 closeChapterRules(Player.Green)
 assert(not attrs.guideGreenFrame.active)
 Hotseat.campaignTurns=false
 Turns.turn_color=nil
 print("Shared Hotseat guide, mixed seat callbacks, tab changes and close/reopen passed")
 UI.setAttribute=setAttr
 print("All 36 chapter briefings, independent co-op tabs, and close/reopen without resetting drag parents passed")
 options,seatedPlayerColors=original,seats
end
local function selectedLeader(color)
 local picker=pickers['manualChoice'..color]
 return picker.children[tonumber(picker.attributes.value)+1].value
end
showManualChoices()
assert(selectedLeader('Blue')=='Random' and selectedLeader('Green')=='Random')
assert(pickers.manualChoiceBlue.children[12].value=='Random')
assert(attrs.continueMenu.width==820 and attrs.continueMenu.height==480)
Campaign.layout()
assert(attrs.historyButton.active and attrs.plotSeatFrame.active)
assert(attrs.continueMenuTitle.text=='Choose Chapter' and attrs.historyButton.text=='Custom Chapter Settings')
assert(attrs.chapterChoiceFrame.offsetXY=='20 -104' and attrs.chapterModeFrame.offsetXY=='416 -104')
assert(attrs.manualRowGreen.offsetXY=='0 -252' and attrs.manualRowBlue.offsetXY=='0 -200' and attrs.historyButton.offsetXY=='-20 94')
assert(attrs.loadCode.active and not attrs.loadCode.interactable and not attrs.generateCode.active)
for _,n in ipairs({1,3,4,5,6,2}) do
 campaignSetting(nil,'Chapter '..n,'chapterChoice')
 assert(options.chapter==n)
end
-- Notes on Guardians belongs to the second cliff guardian. Check both the
-- setup editor and end-of-chapter review, including an old checked field.
for _,r in ipairs({0,5}) do
 round=r
 Player.Green.seated=false
 setIdol('earned2110',true)
 for n=2,6 do
  Campaign.historyLayout(n)
  assert(not attrs.earned2110.active)
  assert(attrs.earned2113.active and attrs.earned2106.active and attrs.earned2201.active)
  assert(attrs.earned2106.offsetXY==(r==0 and '22 -124' or '10 -59'))
  assert(attrs.earned2201.offsetXY==(r==0 and '220 -124' or '188 -59'))
  assert(attrs.soloGuardianHint.active)
  if r==5 and n==2 then assert(attrs.plotLabel.offsetXY=='12 -126') end
  local solo={}
  assert(Campaign.readHistory(n,solo) and not solo.unlocked['2110'])
  solo.sheet={{checks=14,score='12'}}
  for i=2,6 do solo.sheet[i]={checks=0,score=''} end
  assert(Campaign.readHistory(n,solo) and not solo.unlocked['2110'])
  setIdol('earned2110',false)
  solo.sheet[1]={checks=1,score='-3'}
  assert(Campaign.readHistory(n,solo) and solo.unlocked['2110'])
  setIdol('earned2110',true)
 end
 Player.Green.seated=true
 Campaign.historyLayout(2)
 assert(attrs.earned2110.active and attrs.earned2110Label.text=='Notes on Guardians')
 assert(attrs.earned2106.offsetXY==(r==0 and '220 -124' or '188 -59'))
 if r==5 then assert(attrs.plotLabel.offsetXY=='12 -115') end
 local coop={}
 assert(not attrs.soloGuardianHint.active)
 assert(Campaign.readHistory(2,coop) and coop.unlocked['2110'])
 setIdol('earned2110',false)
 coop.sheet={{checks=1,score=''}}
 for i=2,6 do coop.sheet[i]={checks=0,score=''} end
 assert(Campaign.readHistory(2,coop) and not coop.unlocked['2110'])
end
round=0
print('Solo and co-op reward eligibility, layout and carry-forward passed')
-- Check the most crowded layout with every reward and the co-op recipient.
Campaign.historyLayout(6)
local boxes={}
local function checkBox(id)
 local field=attrs[id]
 assert(field.active~=false,id)
 local x,y=field.offsetXY:match('^(%-?%d+) (%-?%d+)$')
 x,y=tonumber(x),tonumber(y)
 local w,h=field.width,field.height
 if field.rectAlignment:find('Right') then x=x+820-w end
 if field.rectAlignment:find('Center') then x=x+(820-w)/2 end
 y=field.rectAlignment:find('Lower') and 480-y-h or -y
 assert(x>=0 and x+w<=820 and y>=54 and y+h<=480,id)
 for other,b in pairs(boxes) do
  assert(x+w<=b[1] or x>=b[3] or y+h<=b[2] or y>=b[4],id..' overlaps '..other)
 end
 boxes[id]={x,y,x+w,y+h}
end
for _,entry in ipairs(Campaign.earned) do checkBox('earned'..entry[1]) end
for _,id in ipairs({'earnedTitle','plotLabel','pastLabel','newLabel','pastPlotsFrame','newPlotsFrame',
 'plotSeatFrame','recipientLabel','rescueLabel','rescue1','rescue2','rescue3','rescue4','codeTitle',
 'campaignCodeFrame','codeHint','openStoryMap','closeCode','loadCode'}) do checkBox(id) end
Campaign.historyLayout(2)
assert(attrs.closeCode.onClick=='campaignCodeDone' and attrs.loadCode.onClick=='loadCampaignCode')
showCampaignHistory()
assert(not attrs.continueMenu.active and attrs.historyPanel.active and attrs.historyContent.active)
assert(attrs.historyPanel.width==820 and attrs.historyPanel.height==480 and attrs.historyPanel.offsetXY=='0 0')
assert(attrs.historyPaper.active and attrs.historyPaperTitle.text=='Custom Chapter Settings')
assert(attrs.scenarioNumber.text=='Chapter 2' and attrs.loadCode.width==attrs.manualContinueBlue.width)
assert(attrs.earned2118.offsetXY=='22 -96' and attrs.pastPlotsFrame.offsetXY=='-20 -97')
for _,id in ipairs({'pastPlots','newPlots'}) do
 local hint=attrs[id..'Hint']
 assert(hint.text=='13, 21' and hint.color==attrs.campaignCodeHint.color and hint.fontStyle=='Italic')
 assert(attrs[id].placeholder==' ' and attrs[id].textColor~=hint.color)
 focusCampaignField(nil,nil,id)
 assert(not hint.active)
 editPlotHint(nil,'13',id)
 assert(not hint.active)
 campaignSetting(nil,'',id)
 assert(hint.active)
end
toggleStoryMap()
assert(attrs.storyMap.active and not attrs.continueMenu.active and not attrs.historyContent.active and attrs.storyMap.rectAlignment=='MiddleCenter')
toggleStoryMap()
assert(not attrs.storyMap.active and not attrs.continueMenu.active and attrs.historyContent.active)
editCampaignCode(nil,'   ','campaignCode')
assert(not attrs.loadCode.interactable)
editCampaignCode(nil,'not a code','campaignCode')
assert(attrs.loadCode.interactable)
campaignCodeDone()
assert(attrs.continueMenu.active and not attrs.historyPanel.active and #messages==0 and options.chapter==2)
makeCampaignCode()
assert(not options.lastCampaignCode and #chat==0)
round=4 manualSeats=nil
Campaign.finish()
assert(#chat==0 and attrs.historyPanel.active and not attrs.campaignCodeFrame.active and attrs.generateCode.active and not attrs.loadCode.active)
assert(not attrs.historyPaper.active and attrs.historyPanel.width==366 and attrs.storyMap.offsetXY=='-502 0')
assert(attrs.earned2118.offsetXY=='10 -34' and attrs.historyContent.height==attrs.historyPanel.height)
assert(Campaign.journal.pastPlots=='13, 21' and Campaign.journal.newPlots=='')
assert(checkToggle('earned2118') and not checkToggle('earned2112'))
assert(attrs.earned2118Idol.color=='#FFFFFF' and attrs.earned2112Idol.color=='#00000040')
markChapterBox(nil,nil,'check_2_1')
markChapterBox(nil,nil,'check_2_4')
editChapterScore(nil,'-3.5','sheetScore1')
editChapterScore(nil,'0','sheetScore2')
assert(attrs.tick_2_1.active and attrs.tick_2_4.active and attrs.sheetTotal.text=='-3.5')
clickSetupIdol(nil,nil,'earned2112Hit')
clickSetupIdol(nil,nil,'rescue3Hit')
campaignSetting(nil,'13, 21','newPlots')
makeCampaignCode()
assert(#chat==0)
campaignSetting(nil,'36, 18','newPlots')
makeCampaignCode()
local code=options.lastCampaignCode
assert(chat[1]:find('Chapter 3 campaign code',1,true))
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
assert(not attrs.pastPlotsHint.active and not attrs.newPlotsHint.active)
assert(attrs.pastPlots.text=='13, 21' and attrs.newPlots.text=='36, 18' and checkToggle('rescue3'))
assert(checkToggle('earned2118') and checkToggle('earned2112') and not attrs.loadCode.interactable)
campaignCodeDone()
assert(not attrs.historyPanel.active and not setupInProgress)
print('Menu order, inline Load Code, error handling and editable review passed')
assert(options.chapter==3 and options.chapterMode=='Student' and Player.Blue.steam_name=='Alex' and Player.Green.steam_name=='Sam')
assert(boards.Blue.getStateId()==9 and boards.Green.getStateId()==2)
assert(selectedLeader('Blue')=='Prospector' and selectedLeader('Green')=='Falconer')
assert(not next(randomLeaderSeats))
assert(Campaign.readHistory(3) and options.unlocked['2112'] and options.unlocked['2213'] and options.unlocked['2102'] and options.plotCards[1]=='2121' and options.plotCards[2]=='2211')
assert(options.plotSeat=='Green' and options.rescued[1]=='b22096')
assert(messages[#messages]:find('Loaded Chapter 3',1,true))
assert(tonumber(attrs.chapterChoice.value)==2 and tonumber(attrs.chapterMode.value)==1)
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
for _,choice in ipairs(pickers.manualChoiceBlue.children) do assert(choice.value~='Random') end
assert(attrs.continueMenuTitle.text=='Choose your leader' and not attrs.historyButton.active and not attrs.chapterCodeFrame.active)
assert(not attrs.chapterModeFrame.active and not attrs.chapterChoiceFrame.active and attrs.manualRowBlue.offsetXY=='0 -118')
options.campaign=true
Player.Green.seated=false
showManualChoices()
assert(attrs.chapterChoiceFrame.offsetXY=='20 -104' and attrs.chapterModeFrame.offsetXY=='416 -104')
showCampaignHistory()
editCampaignCode(nil,'24_8TI047BU','campaignCode')
loadCampaignCode()
assert(not attrs.earned2110.active)
assert(attrs.historyPanel.active and options.chapter==2 and checkToggle('earned2118') and checkToggle('earned2113'))
assert(attrs.circle_h4.active and attrs.circle_f1.active and not attrs.circle_h5.active)
assert(attrs.sheetStars1.text=='16' and attrs.newPlots.text=='16' and not attrs.newPlotsHint.active)
markStoryPath(nil,nil,'pathMark_h4')
assert(attrs.sheetStars1.text=='' and attrs.newPlots.text=='' and attrs.newPlotsHint.active)
markStoryPath(nil,nil,'pathMark_h4')
assert(attrs.sheetStars1.text=='16' and attrs.newPlots.text=='16' and not attrs.newPlotsHint.active)
assert(attrs.tick_1_1.active and not attrs.tick_1_2.active and attrs.tick_1_3.active and attrs.tick_1_4.active)
assert(attrs.sheetScore1.text=='5' and attrs.sheetTotal.text=='5')
clickSetupIdol(nil,nil,'earned2113Hit')
campaignCodeDone()
assert(not attrs.historyPanel.active and not setupInProgress)
local started=false
function uiOff()end
function closeSplashScreen()end
function startLuaCoroutine(g,n) assert(n=='setupGame') started=true end
menuStart(nil,'4')
assert(Campaign.packPaths(options.storyMarks)==57856)
assert(started and options.unlocked['2118'] and not options.unlocked['2113'])
assert(options.unlocked['2110'],'Solo code with Chapter 1 goal must add Notes on Guardians')
print('Standard picker, solo custom settings, Done and Continue with edited rewards passed')
-- Use the same seat resolution step as Continue, before the market reserves starting cards.
TEST_VARS={defineSeated=false}
function wait() end
local function resolve()
"""+part('  seatedPlayers = TEST_VARS.defineSeated and TEST_VARS.seatedPlayers or getSeatedPlayers()', '  local occupied = {}')+"""
end
setupInProgress=false
local function pick(color,value) pickManualLeader(Player[color],value,'manualChoice'..color) end
local seen={}
math.randomseed(123)
for i=1,200 do
 Player.Green.seated=i>100
 showManualChoices()
 assert(selectedLeader('Blue')=='Random')
 resolve()
 local blue,green=boards.Blue.getStateId(),boards.Green.getStateId()
 assert(blue>=1 and blue<=10)
 seen[blue]=true
 if Player.Green.seated then assert(green>=1 and green<=10 and green~=blue) end
end
for i=1,10 do assert(seen[i]) end
for i=1,10 do
 showManualChoices()
 pick('Blue','Captain')
 pick('Blue','Random')
 pick('Green',manualLeaderNames[i])
 assert(selectedLeader('Blue')=='Random' and selectedLeader('Green')==manualLeaderNames[i])
 resolve()
 assert(boards.Green.getStateId()==i and boards.Blue.getStateId()~=i and boards.Blue.getStateId()~=11)
end
showManualChoices()
pick('Green','Base')
assert(selectedLeader('Green')=='Base')
resolve()
assert(boards.Green.getStateId()==11 and boards.Blue.getStateId()~=11)
print('Random campaign leaders, manual picks, Base exclusion and distinct co-op assignments passed')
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
"""+part('local function campaignTile(','local function campaignFigure')+"""
for _,mode in ipairs({'Normal','Arnakologist'}) do
 options.chapterMode=mode
 count=0
 assert(Campaign.sites({getQuantity=function()return 4 end,setRotation=empty,setPosition=empty}) and count==12)
end
assert(locked['5f46af'])
print('Chapter 2 supply positions and locked research overlay passed')
"""+part('function Campaign.chapter()', 'function setupCampaignMisc()')+"""
options={chapter=3,chapterMode='Normal',researchTrack=1}
RESEARCH_TRACK_DATA={}
solo={acquiredStuffPositions={templeTileGold={-62.10,1.93,10.15}}}
faceup='up'
function getResearchToken()return {} end
function Campaign.storyDecks()return {isDestroyed=function()return false end} end
SITE_OFFSETS.idolLeft,SITE_OFFSETS.idolRight=SITE_OFFSETS.idolMiddle,SITE_OFFSETS.idolMiddle
decks.sites1,decks.sites2,decks.guardians={},{},{}
function getObjectFromGUID()
 return {putObject=empty,getData=function() return {ContainedObjects={
  {Tags={'temple'},Description='2'},{Tags={'temple'},Description='11'}
 }} end}
end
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
 local expected={[12.125]=-16.234,[13.261]=-7.586,[13.674]=4.45}
 local stacks={}
 function spawnObjectData(args)
  if args.data.Description~='2' then return end
  local p=args.position
  assert(expected[p.x]==p.z and args.rotation==faceup)
  local count=stacks[p.x] or 0
  assert(math.abs(p.y-(1.66+count*0.25))<0.001)
  stacks[p.x]=count+1
 end
 assert(Campaign.chapter())
 for x in pairs(expected) do assert(stacks[x]==#players-1) end
 assert(guardians==7*(#players-1))
 -- Left column from bottom to top: compass + ruby, tablet + ruby, level II.
 assert(sites[1]=='db2bf3' and sites[5]=='f71379' and sites[9]=='3b6bd8')
 if #players==3 then
  assert(sites[4]=='1d796c' and sites[8]=='b52560' and sites[12]=='fsaj')
 else
  assert(not sites[4] and not sites[8] and not sites[12])
 end
end
print('Chapter 3 tunnel order, co-op level 2 site and solo/co-op temple stacks passed')
options={chapter=4,chapterMode='Normal',researchTrack=2}
RESEARCH_TRACK_DATA=(function()
"""+(Path(__file__).resolve().parents[1]/'src/ResearchTrackData.ttslua').read_text(encoding='utf8')+"""
end)()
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
 c.getPosition=function() return c.pos end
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
 local c=card(id or remaining)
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
"""+part('function Campaign.encounterAt(pos)','function Campaign.guarded(pos)')+"""
function getObjectFromGUID() return {putObject=function(o) assert(o==enc) end} end
function getObjectsWithTag(tag)
 assert(tag=='chapterEncounter')
 local result={}
 for _,c in pairs(placed) do table.insert(result,c) end
 return result
end
-- Match the spacing of the real board so adjacent sites cannot share a pickup radius.
for level,sites in ipairs({data.lvl1,data.lvl2}) do
 for i,site in ipairs(sites) do
  site.pos=Vector(((i-1)%4)*7,1.6,level==2 and 10 or (i>4 and 0 or -10))
 end
end
for _,n in ipairs({1,5}) do
 options.chapter=n
 remaining,placed=10,{}
 assert(Campaign.sites(enc) and remaining==2)
 for level,sites in ipairs({data.lvl1,data.lvl2}) do
  for i,site in ipairs(sites) do
   local c=Campaign.encounterAt(site.pos)
   local expected=n==1 and (level==2 or i%4==1 or i%4==0) or (n==5 and level==1)
   assert((c~=nil)==expected)
   if c then
    assert(c.rot.x==0 and c.rot.y==90 and c.rot.z==180)
    assert(math.abs(c.pos.z-site.pos.z-(level==2 and 0.5 or 1.1))<0.001)
    assert(c.pos.x==site.pos.x)
   end
  end
 end
end
print('Chapter 1 and 5 portrait encounters and site detection passed')
""")

# A two-card stack collapses into its last card without a reliable GUID lookup.
LuaRuntime().execute("""
local function noop() end
local vec={__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)
 return setmetatable({x=x,y=y,z=z,setAt=function(v,k,n) v[k]=n return v end},vec)
end
local Campaign,options,PLAYER_VARS={},{},{}
local seatedPlayerColors
local faceup,facedown='front','back'
local BAG_GUIDS={campaignItems='bag'}
local wait=noop
local enc={setPosition=noop,shuffle=noop}
local objects={bag={putObject=noop}}
local function getObjectFromGUID(id) return objects[id] end
local seats={Blue={51.5,8.5},Green={51.5,-32.5},Yellow={-51.5,-32.5}}
for c,p in pairs(seats) do
 PLAYER_VARS[c]={playAreaZoneGuid=c}
 objects[c]={getPosition=function() return Vector(p[1],2.4,p[2]) end}
end
for _,id in ipairs({'40e930','c7741d','18e055','ea2b73','695842'}) do objects[id]=enc end
"""+part('local function campaignTake(', 'function Campaign.prepare(')+part('Campaign.soloOverview =', 'local function campaignCard(')+"""
for chapter=1,6 do
 options.chapter=chapter
 for _,colors in ipairs({{'Blue','Red'},{'Blue','Green','Red'},{'Yellow','Blue','Red'},{'Green','Yellow','Red'}}) do
  seatedPlayerColors=colors
  local pair,placed={spawning=true},{}
  function objects.bag.takeObject(args)
   if args.guid=='0ac1dc' then return enc end
   if args.guid~='20c269' then return {takeObject=noop} end
   placed[2]=args
   return pair
  end
  function pair.takeObject(args)
   assert(not pair.spawning and not placed[1])
   placed[1]=args
  end
  local run=coroutine.wrap(Campaign.storyDecks)
  if #colors==3 then
   assert(run()==0 and not placed[1])
   pair.spawning=false
   assert(run()==enc)
   for i=1,2 do
    local pos=seats[colors[i]]
    local p=placed[i].position
    assert(p.x==pos[1]-13 and p.y==2 and p.z==pos[2])
    assert(placed[i].rotation==facedown and placed[i].smooth==false)
   end
  else
   assert(run()==enc and not next(placed))
  end
 end
end
local function token(ready)
 local obj={is_face_down=ready}
 obj.setRotation=function(rot)
  assert(not obj.is_face_down and rot==facedown)
  obj.is_face_down=true
 end
 return obj
end
local a,b='77cc69','8eb89a'
local first,second=token(false),token(true)
objects[a],objects[b]=first,second
options.campaign=false
Campaign.refreshPigeons()
assert(not first.is_face_down)
options.campaign=true
seatedPlayerColors={'Green','Red'}
Campaign.refreshPigeons()
assert(not first.is_face_down)
seatedPlayerColors={'Blue','Green','Red'}
Campaign.refreshPigeons()
assert(first.is_face_down and second.is_face_down)
first.is_face_down,second.is_face_down=false,false
Campaign.refreshPigeons()
assert(first.is_face_down and second.is_face_down)
objects[a],objects[b]=nil,nil
local function stack(x,y)
 local pile=token(false)
 pile.type='Deck'
 pile.getQuantity=function()return 2 end
 pile.getObjects=function()return {{guid=x},{guid=y}} end
 return pile
end
local unrelated,pigeons=stack('item1','item2'),stack(b,a)
function getObjects()return {unrelated,pigeons} end
Campaign.refreshPigeons()
assert(pigeons.is_face_down and not unrelated.is_face_down)
print('Pigeons dealt ready in all co-op chapters, refreshed in place separately or stacked, skipped in solo')
""")

LuaRuntime().execute("""
local function noop() end
local vec={__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)
 return setmetatable({x=x,y=y,z=z,setAt=function(v,k,n) v[k]=n return v end},vec)
end
local camp=Vector(-12.5,1.6,-20.4)
local buttons={}
local BoardSpaces={moves={},buttons={},hide=noop}
local board={
 createButton=function(b)
  b.index=#buttons
  buttons[#buttons+1]=b.click_function
  BoardSpaces.buttons[b.click_function]=b
 end,
 getButtons=function()
  local list={}
  for i,name in ipairs(buttons) do list[i]=BoardSpaces.buttons[name] end
  return list
 end,
 removeButton=function(index)
  assert(index==#buttons-1 and index>=4)
  BoardSpaces.buttons[table.remove(buttons)]=nil
 end,
 isDestroyed=function()return false end
}
BoardSpaces.board=board
local data={camp={{pos=camp,reward='cc'},{pos=camp,reward='ss'}}}
SITE_OFFSETS={spotLeft=Vector(-1.1,0,-3.54),spotRight=Vector(1.1,0,-3.54),below=Vector(0,0,-1.42)}
boardButtonIndex=0
convertGlobalPosToBoard=function(p)return p end
Campaign={}
options={campaign=true,chapter=1}
Hotseat={actor=function(c) return c end,log=noop}
doneLoading=true
function isSeated() return true end
function getPlayerName(c) return c end
local moves,grants,notices=0,0,0
local function closed()
 return #buttons==4 and not Campaign.planePrompt
end
local available=true
function getAvailableArcheologist()
 if available then return {setPositionSmooth=function() moves=moves+1 end} end
end
printToAll=noop
function broadcastToAll(msg)
 assert(msg:find('Left%-click Take / Buy'))
 notices=notices+1
end
local reward
function deliverRewards(_,_,r) grants=grants+1 reward=r end
facedown=Vector(0,180,180)
"""+part('function Campaign.putOnDeck','-- Chapter 2 begins')+part('function Campaign.planeAt','function getSitePawns')+part('function getBoardFuncName','function addSiteButton')+part('  -- camp site buttons','  -- lvl 1 site buttons')+"""
for _,count in ipairs({4,7}) do
 local owner,removed,awards=nil,false,0
 local markers={}
 for i=1,count do
  markers[i]={type='Tile',getName=function()return 'Repair' end,getPosition=function()return Vector(0,i,0)end,
   destruct=function()assert(i==#markers) table.remove(markers) end}
 end
 local site={hasTag=function(t)return t=='site1'end,getGMNotes=function()return count==4 and 'cssv' or 'ssi' end,
  destruct=function()assert(not removed) removed=true end}
 local plane={hasTag=function()return false end,getName=function()return 'Repaired Plane'end,
  setLock=function(lock)assert(not lock)end,setRotation=function(r)assert(r==facedown)end,
  setPosition=function(p)assert(p.y>1.6) awards=awards+1 end}
 local decked=false
 local deck={getBounds=function()return {center={y=2},size={y=1}} end,
  putObject=function(c)assert(c==plane) decked=true end}
 PlayermatApi={getZonePosition=function(c,z)assert(z=='Deck') owner=c return Vector(10,1.6,0)end}
 SearchLib={atPosition=function(_,filter)
  if filter=='isCardOrDeck' and count==7 then return {deck} end
  return {}
 end,inArea=function(p,_,_,filter)
  assert(p.x==camp.x and math.abs(p.z-camp.z-0.95)<0.01)
  if filter=='isCard' then return {site,plane} end
  local matches={}
  for _,m in ipairs(markers) do if filter(m) then matches[#matches+1]=m end end
  return matches
 end}
 for i=1,count do
  local color=count==7 and i%2==1 and 'Green' or 'Blue'
  local click=_G[buttons[3+i%2]]
  local m,g,n=moves,grants,notices
  click(board,color)
  assert(#buttons==7 and Campaign.planePrompt.color==color)
  local choices=BoardSpaces.buttons
  assert(choices.planeResources.label==(count==4 and '1 coin +\\n2 compasses' or '2 compasses'))
  assert(choices.planeItem.label=='1 free item' and choices.planeCancel.label=='Cancel')
  local right=camp.x-3.5
  for j=5,7 do
   local btn=choices[buttons[j]]
   assert(btn.position.x-btn.width/1000>right)
   right=btn.position.x+btn.width/1000
   assert(right<camp.x+3.5)
   assert(btn.position.z+btn.height/1000 < choices[buttons[3]].position.z-0.52)
   assert(btn.position.z-btn.height/1000 > -28)
  end
  _G[buttons[6]](board,color=='Blue' and 'Green' or 'Blue')
  click(board,color)
  assert(#buttons==7)
  _G[buttons[7]](board,color)
  assert(closed())
  componentUiLowered=true
  click(board,color)
  assert(closed())
  componentUiLowered=false
  click(board,color)
  available=false
  _G[buttons[5]](board,color)
  assert(closed())
  available=true
  assert(#markers==count-i+1 and moves==m and grants==g and notices==n)
  click(board,color)
  local item=i%2==0
  local choose=_G[buttons[item and 6 or 5]]
  choose(board,color)
  choose(board,color)
  assert(closed() and #markers==count-i and moves==m+1)
  if item then
   assert(notices==n+1 and grants==g)
  else
   assert(notices==n and grants==g+1 and reward==(count==4 and 'css' or 'ss'))
  end
  if i<count then assert(not removed and awards==0) else assert(removed and owner==color) end
 end
 for i=3,4 do
  _G[buttons[i]](board,'Blue')
  assert(closed() and reward=='ss' and awards==1 and decked==(count==7))
 end
end
print('Chapter 1 on-board reward placement, cancellation, repairs, deck ownership and restored camp passed')
""")

LuaRuntime().execute("""
local function noop() end
function Vector(x,y,z)
 if type(x)=='table' then return Vector(x[1],x[2],x[3]) end
 return setmetatable({x,y,z,setAt=function(v,k,n) v[k]=n return v end},
   {__add=function(a,b) return Vector(a[1]+b[1],a[2]+b[2],a[3]+b[3]) end})
end
Campaign={}
doneLoading=true
facedown='down'
tableY=1
Hotseat={actor=function(c)return c end}
JSON={decode=function(data)return data end}
local logs,quantity,md,tag,owner,stack,awards
local finishMove,deliver,settled,moving,merged
local soda={isDestroyed=function()return false end,addTag=function(t)tag=t end,removeTag=function(t)assert(t==tag) tag=nil end,
 setRotation=function(r)assert(r==facedown)end,
 setPosition=function(pos)awards=awards+1 end}
local function reward(i,x,z)assert(i==4) return soda end
function getObjectsWithTag(t) return t==tag and {soda} or {} end
function broadcastToAll(msg)
 if msg:find('Customer of the Year',1,true) then logs[#logs+1]=msg end
end
broadcastToColor=noop
function getPlayerName(c) return c end
Wait={time=function(fn,seconds)
 if seconds==0.25 then
  assert(not moving and not deliver and (not stack or merged))
  deliver=fn
 else fn() end
end,condition=function(fn,ready)
 assert(not ready() and not finishMove)
 finishMove=function() moving=false assert(ready()) fn() end
end}
function getObjectFromGUID()
 return {getQuantity=function()return quantity end,takeObject=function()quantity=quantity-1 end,
 getPosition=function()return Vector(1,2,3)end}
end
trashObject=noop
PLAYER_VARS={}
for _,c in ipairs({'Blue','Green','Red'}) do PLAYER_VARS[c]={resourceBags={s='s',c='c'}} end
local item={type='Card',getName=function()return 'Test' end,getGMNotes=function()return md end}
item.isSmoothMoving=function()return moving end
item.isDestroyed=function()return false end
item.setLock=noop
item.setRotation=function(rot)assert(rot==facedown)end
item.setPositionSmooth=function(pos)
 if md.type=='Item' and stack then assert(pos.y==1.5) end
 moving=true
end
function drawCardFromPosition()return item end
PlayermatApi={getZonePosition=function(c)return Vector(c=='Blue' and 10 or 20,1,0) end}
SearchLib={atPosition=function(p)
 if not stack and not settled then return {} end
 return {{type='Deck',isDestroyed=function()return false end,
  getBounds=function()return {center={y=2},size={y=1}} end,
  putObject=function(obj)
   if obj==item then merged=true return {type='Deck'} end
   assert(obj==soda and not tag and settled and not moving)
   owner=p[1]==10 and 'Blue' or 'Green'
   stack='topped'
  end}}
end}
local function require(name)
 if name=='util/SearchLib' then return SearchLib end
 return {start=function(fn)fn()end,yieldSeconds=noop}
end
local lib=(function()
"""+(Path(__file__).resolve().parents[1]/'src/util/DeckLib.ttslua').read_text(encoding='utf8')+"""
end)()
-- Lua test cards are tables, so pass a one-element list to the real deck helper.
DeckLib={placeOrMergeIntoDeck=function(card,...)
 assert(card==item)
 lib.placeOrMergeIntoDeck({card},...)
end}
"""+part('function Campaign.putOnDeck','-- Chapter 2 begins')+part('function getMetaData(card)','-- i goes from 1 to 6')+part('function isSeated(playerColor)','function listToText')+"""
local function buy(c,cost,kind,paid)
 md={type=kind or 'Item',cost=cost}
 settled,merged=false,false
 local prior=awards
 buyFromMarket(c,{},paid~=false)
 assert(awards==prior and not deliver)
 if finishMove then
  finishMove()
  finishMove=nil
  assert(awards==prior)
  settled=true
  if deliver then deliver() deliver=nil end
 end
end
for _,coop in ipairs({false,true}) do
 options={campaign=true,chapter=1,playerBoards={}}
 seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
 logs,quantity,owner,stack,awards={},0,nil,coop,0
"""+part('    Campaign.itemCoins = 0','    reward(5,26,10)')+"""
 buy('Blue',3) -- rejected
 quantity=100
 buy('Red',3)
 buy('Blue',3,'Item',false)
 buy('Blue',3,'Artifact')
 buy('Blue',0)
 options.chapter=2
 buy('Blue',3)
 options.chapter=1
 options.campaign=false
 buy('Blue',3)
 options.campaign=true
 assert(#logs==0 and awards==0)
 buy('Blue',4)
 buy('Blue',3)
 if coop then
  assert(logs[2]:find('7/14',1,true) and awards==0)
  buy('Green',2)
  buy('Blue',3)
  buy('Green',3)
  assert(#logs==5 and logs[5]:find('15/14',1,true) and owner=='Green' and stack=='topped')
 else
  assert(#logs==2 and logs[2]:find('7/7',1,true) and owner=='Blue' and stack=='topped')
 end
 assert(logs[#logs]:find('Soda Pop',1,true))
 local count=#logs
 buy('Blue',3)
 assert(#logs==count and awards==1)
end
print('Chapter 1 Soda Pop payments, shared progress, buyer and delayed top placement passed')
""")
