from pathlib import Path
from lupa import LuaRuntime
s=(Path(__file__).resolve().parents[1]/'src/Global.ttslua').read_text(encoding='utf8')
def part(a,b):
 st=s.index(a)
 return s[st:s.index(b,st)]
titles=part('Campaign.achievementNames =','Campaign.earned =')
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
Wait={frames=function(fn) fn() end,condition=function(fn,ready) assert(ready()) fn() end}
local xml,art={},{}
UI={
 getCustomAssets=function()return art end,
 setCustomAssets=function(list)art=list end,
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
"""+part('local manualLeaderNames','local BASIC_LEADERS')+part('DECK_ZONE_GUIDS ', 'BUTTON_BLOCK_GUID ')+part('local assistantSlots =', 'function BoardSpaces.addAssistantSlots(')+part('local function watchEncounterReward(', 'function onLoad(saveState)')+part('function Campaign.putOnDeck','-- Chapter 2 begins')+part('function getMetaData(card)','-- Chapter 1 shares')+part('local function weaponCards(', 'function Campaign.weaponDropped(')+part('local SETUP_LABEL_COLOR','function createGlobalXml')+part('function clickSetupIdol','-- MARK: SETUP')+part('local function ownsManualSeat','function prepareLeaderSelectionCoroutine')+part('function menuStart(player, value, _)','function menuStartSolo()')+"""
-- Exercise the picker, editor, and all six chapters in the same fixture.
local page=leaderSetupPage()
Campaign.history(xml)
Campaign.guideControls(xml)
table.insert(xml,page)
table.insert(xml,SetupParts.loadingBackdrop('previewBackdrop'))
table.insert(xml,Scoreboard.panel())
register(xml)
do
 local players={}
 for i,color in ipairs(COLOR_LIST) do
  players[i]={name=color,color=color,total=0}
  for _,track in ipairs({7,1}) do
   options.researchTrack=track
   for _,preview in ipairs({false,true}) do
    Scoreboard.fill(players,preview)
    local expected=480+(track==7 and 80 or 0)+(preview and 0 or 76)
    assert(attrs.scoreboard.height==expected and attrs.scoreBorder.height==expected)
    assert(attrs.scorePaper.height==expected-6 and attrs.scorePaperBody.height==expected-32)
    assert(attrs.scoreActions.active==not preview and attrs.scoreRecalculate.active==not preview)
    assert(attrs['ScoreboardRow-altars'].active==(track==7))
    assert(attrs['ScoreboardRow-total'].offsetXY=='0 '..-(track==7 and 498 or 418))
    for j=1,4 do
     local slot=attrs['nameSlot'..j]
     assert(slot.active==(j<=i))
     if slot.active then
      assert(slot.width==528/i and slot.offsetXY==(172+(j-1)*slot.width)..' 0')
     end
    end
   end
  end
 end
 options.researchTrack=nil
 print('Passed centered scoreboard layouts for 1-4 players and Spider Temple')
end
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
  local id='guide'..color..'Close'
  local hit,frame=attrs[id],attrs[id..'Frame']
  assert(hit.onClick=='closeChapterRules' and hit.tooltip=='Close' and not hit.text)
  assert(attrs[id..'Icon'].image=='arnakExile' and frame.rectAlignment=='UpperRight')
  local top=-tonumber(frame.offsetXY:match(' (%-?%d+)$'))
  assert(top>=3 and top+frame.height<49,'Close overlaps the frame or tabs')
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
 assert(#buttons==3 and buttons[2].label=='Hide UI' and buttons[3].label=='Scores')
 assert(buttons[3].click_function=='toggleScoreboardButton' and buttons[3].position[1]~=buttons[2].position[1])
 buttons={}
 options.campaign=true
 setupButtons()
 local toggle,info=buttons[2],buttons[3]
 assert(#buttons==4 and buttons[4].label=='Scores' and info.label=='Campaign Info' and info.click_function=='openCampaignInfo')
 assert(not checkToggle('preview1') and not checkToggle('time1'))
 options.scorePreview=checkToggle('preview1')
 buttons={}
 setupButtons()
 assert(not options.scorePreview and #buttons==3 and buttons[3].label=='Campaign Info')
 clickSetupIdol(nil,nil,'preview1Hit')
 assert(checkToggle('preview1'))
 assert(info.position[1]==toggle.position[1] and info.position[2]==toggle.position[2])
 assert(info.position[3]<toggle.position[3])
 -- Campaign book pp. 12, 16, 20, 26, 30, 35. The heading and the physical
 -- reward are deliberately different, including the Chapter 6 point awards.
 local achievements={
  {{'Repair the Plane','Repaired Plane'},{'Customer of the Year','Soda Pop'},{'Climb to the Summit','Owl Idol'}},
  {{'Search Everywhere','Radio Transceiver'},{'Beastrider','Saddle'},{'Chart the Path','Map to the Temple'}},
  {{'Find Your Courage','Improvised Weapon'},{'Pack of Guardians','Wicker Cart'},{'Artifact Expertise','Spectacles'}},
  {{'Explore the Temple','Dinghy'},{'Lairs in the Deep',"Guardian's Blessing"},{'Swift Rescue','Mantle of Dusk'}},
  {{'Big Spender',"Jeweler's Loupe"},{'Ambush the Convoy','Flare Gun'},{'Fated Confrontation','Scepter of Kar-Kal'}},
  {{'Pave the Way','Motorcycle'},{'Break the Spell','Gong of Awakening'},{'Control the Guardians','Sacred Branch'}}
 }
 for n=1,6 do
  for _,mode in ipairs({'Normal','Student','Arnakologist'}) do
   for _,coop in ipairs({false,true}) do
    options={campaign=true,chapter=n,chapterMode=mode}
    seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
    if n>1 then
     for _,entry in ipairs({{}, {score='',checks=2}, {score='-3',checks=1}, {score='-10',checks=1}, {score=-10,checks=15}}) do
      options.sheet={[n-1]=entry}
      Campaign.startGuide(true)
      for i=1,6 do assert(not attrs['guideBlueRow'..i..'Label'].text:find('loss')) end
     end
     options.sheet={[n-1]={score='-10',checks=14}}
    end
    Campaign.startGuide(true)
    assert(attrs.guideBlueFrame.active and attrs.guideBlue.visibility=='Blue')
    assert(attrs.guideGreenFrame.active==coop and not attrs.guideYellowFrame.active and not attrs.guideRed)
    local title=attrs.guideBlueTitle.text
    assert(title:find(mode) and title:find('Chapter '..n) and title:find(n==2 and '4 rounds' or '5 rounds'))
    assert(attrs.guideBlueRow1Label.text=='Goal')
    local goal=attrs.guideBlueRow1Body.text
    if n==4 then
     local start=attrs.guideBlueRow3Body.text
     assert(start:find('Crashed Plane') and start:find('White Tree') and start:find('after Round II'))
     assert(start:find(mode=='Student' and '2 idols' or '1 idol'))
     assert(attrs.guideBlueRow2Body.text:find('automatically') and attrs.guideBlueRow4Body.text:find('1 Fear'))
    end
    if n==5 then assert(goal:find('temple') and goal:find('five rounds')) end
    if n==6 then
     if mode=='Arnakologist' then assert(goal:find('reach the temple')) end
     local hint='Resolve each encounter before or after the site effect, then reveal the guardian.'
     assert(attrs.guideBlueRow4Body.text==hint)
     options.storyMarks=Campaign.unpackPaths(21772799)
     Campaign.configure()
     Campaign.startGuide(true)
     assert(attrs.guideBlueRow4Body.text==hint)
    end
    if n==1 then
     local cost=coop and 'every 2 sites discovered and 2 boot icons. You can split the cost.' or 'each site discovered and 1 boot icon.'
     assert(attrs.guideBlueRow2Body.text:find('for '..cost,1,true))
     assert(attrs.guideBlueRow3Label.text=='Fog controls' and attrs.guideBlueRow3Body.text:find('row 6'))
     assert(attrs.guideBlueRow5Label.text=='At the cliff')
     if mode~='Normal' then assert(attrs.guideBlueRow6Label.text==mode) end
    end
    if n==1 or n==2 then
     local row=n==1 and 3 or (mode=='Normal' and 5 or 6)
     local hint=attrs['guideBlueRow'..row..'Body'].text
     assert(hint:find('Left-click',1,true) and hint:find('Right-click',1,true) and hint:find('discard bag'),hint)
     if n==2 then assert(hint:find('rescue')) end
    end
    for tab=1,4 do
     local attr=attrs['guideBlueTab'..tab]
     assert(attr.text and attr.onClick=='showChapterRules('..tab..')')
     showChapterRules(Player.Blue,tostring(tab))
     local count=0
     for i=1,6 do
      local row='guideBlueRow'..i
      local a,b=attrs[row..'Label'].text,attrs[row..'Body'].text
      assert((attrs[row..'Label'].active~=false)==attrs[row].active,row)
      assert((attrs[row..'Body'].active~=false)==attrs[row].active,row)
      if attrs[row].active then
       count=count+1
       assert(a~='' and b~='' and i==count and #b<=195,b)
       -- One briefing per mode, including difficulty and previous-loss reminders.
       if not coop then
        local body=b:lower()
        for _,phrase in ipairs({"each player","per player","both players","either player","both convoys","your combined","one convoy"}) do
         assert(not body:find(phrase,1,true),b)
        end
       end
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
     if tab==3 then
      for i,pair in ipairs(achievements[n]) do
       local row='guideBlueRow'..i
       assert(attrs[row..'Label'].text:match('^[^\\n]+')==pair[1],pair[1])
       assert(attrs[row..'Body'].text:find(pair[2],1,true),pair[2])
       assert(attrs['check_'..n..'_'..(i+1)].tooltip=='Chapter '..n..' '..pair[1])
      end
      assert(count==(n>=2 and n<=4 and 4 or 5) and not attrs.guideBlueRow6.active)
      local last='guideBlueRow'..count
      assert(attrs[last..'Label'].text=='Final scoring' and attrs[last..'Body'].text:find('Calculate Scores'))
      if n<2 or n>4 then assert(attrs.guideBlueRow4Label.text=='Reward cards') end
      local rule=attrs.guideBlueRow4Body.text
      if n==6 then
       assert(rule:find('1 second') and rule:find('on top of'))
       assert((rule:find('choose who',1,true)~=nil)==coop,rule)
       assert(attrs.guideBlueRow3Body.text:find(coop and "both players' play areas" or 'your play area'))
      end
      if n==1 then
       assert(attrs.guideBlueRow2Body.text:find(coop and '14 coins' or '7 coins'))
       assert(attrs.guideBlueRow2Body.text:find('Special Delivery'))
       assert(rule:find('Soda Pop') and rule:find('Owl Idol'))
       assert((rule:find('Choose who gets Owl Idol')~=nil)==coop)
      elseif n>=2 and n<=4 then
       assert(not attrs.guideBlueRow5.active and not attrs.guideBlueRow5Label.active and not attrs.guideBlueRow5Body.active)
       if n==3 then
        assert(attrs.guideBlueRow1Body.text:find('Regular Fear returns to the supply'))
       else
        assert(attrs.guideBlueRow1Body.text:find(coop and 'choose who gets it' or 'top of your deck'))
       end
      elseif n==5 then
       assert(attrs.guideBlueRow1Body.text:find('Manually adjust as needed%.%s*$'))
       assert(rule=='Rewards are automated, manual adjustments are fine',rule)
       assert(attrs.guideBlueRow2Body.text:find(coop and 'either convoy back from 5' or 'the convoy back from 3',1,true))
      elseif n==6 then
       assert(attrs.guideBlueRow5Body.text:find('achievement points'))
      end
     end
     if coop then assert(attrs.guideGreenRow1Body.text==goal) end
    end
    _G[attrs.guideBlueClose.onClick](Player.Blue)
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
 -- Reproduce the shorter Chapter 5 page even if a blank text update
 -- leaves the previous string on screen.
 options={campaign=true,chapter=5,chapterMode='Normal'}
 seatedPlayerColors={'Blue','Red'}
 Campaign.startGuide(true)
 local write=UI.setAttribute
 UI.setAttribute=function(id,k,v)
  if k~='text' or v~='' then write(id,k,v) end
 end
 for _,tab in ipairs({3,1,3,2}) do
  showChapterRules(Player.Blue,tostring(tab))
  local scoring=tab==3
  assert(attrs.guideBlueFrame.height==94+56*(scoring and 5 or 4))
  if scoring then
   assert(attrs.guideBlueRow5Label.text=='Final scoring' and attrs.guideBlueRow5Body.text:find('Calculate Scores'))
  end
  assert((attrs.guideBlueRow5Label.active~=false)==scoring,'Final scoring label outside guide')
  assert((attrs.guideBlueRow5Body.active~=false)==scoring,'Final scoring text outside guide')
 end
 UI.setAttribute=write
 closeChapterRules(Player.Blue)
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
 _G[attrs.guideGreenClose.onClick](Player.Blue)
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
assert(attrs.continueMenu.width==820 and attrs.continueMenu.height==450)
assert(attrs.continueMenuPaper.height==444 and attrs.continueMenuBorder.height==450)
assert(attrs.randomHint.active and not attrs.manualBlueStarters.interactable)
assert(attrs.manualBlueBoard.text=='Base board' and attrs.manualBlueAid.text=='Turn guide')
Campaign.layout()
assert(attrs.historyButton.active and attrs.plotSeatFrame.active)
assert(attrs.continueMenuTitle.text=='Campaign Setup' and attrs.historyButton.text=='Custom Chapter Settings')
assert(attrs.chapterChoiceFrame.offsetXY=='20 -96' and attrs.chapterModeFrame.offsetXY=='416 -96')
assert(attrs.manualRowGreen.offsetXY=='0 -236' and attrs.manualRowBlue.offsetXY=='0 -178' and attrs.historyButton.offsetXY=='-20 82')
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
  if r==5 and n==2 then assert(attrs.plotLabel.offsetXY=='12 -90') end
  local solo={}
  assert(Campaign.readHistory(n,solo) and not solo.unlocked['2110'])
  solo.sheet={{checks=14,score='-10'}}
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
 'campaignCodeFrame','codeHint','storyProgress','openStoryMap','closeCode','loadCode'}) do checkBox(id) end
assert(attrs.openStoryMap.text=='Story Paths' and attrs.storyProgress.text=='0 of 8 story paths complete')
-- The review moves Story Paths into the Load Code slot. Check it against every
-- visible field, including the last row of rewards in a two-player finale.
Campaign.setupHistoryFooter(true)
for _,id in ipairs({'codeTitle','campaignCodeFrame','codeHint','loadCode','openStoryMap','storyProgress'}) do boxes[id]=nil end
checkBox('storyProgress')
checkBox('openStoryMap')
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
-- Keep Back usable if the full-resolution campaign sheet is still loading.
do
 local setAssets,wait=UI.setCustomAssets,Wait.condition
 local finish
 UI.setCustomAssets=function(list) setAssets(list) UI.loading=true end
 Wait.condition=function(fn,ready)
   if ready() then fn() else finish=fn end
 end
 toggleStoryMap()
 assert(UI.loading and finish and attrs.storyMap.active and not attrs.storySheetArt.active)
 toggleStoryMap()
 assert(not attrs.storyMap.active and attrs.historyContent.active)
 UI.setCustomAssets,Wait.condition,UI.loading=setAssets,wait,false
 finish()
 assert(not attrs.storyMap.active and attrs.storySheetArt.active and not attrs.sheetCover.active)
end
toggleStoryMap()
assert(attrs.storyMap.active and not attrs.continueMenu.active and not attrs.historyContent.active and attrs.storyMap.rectAlignment=='MiddleCenter')
-- Progress follows the map without changing the button caption.
do
 local route={'m1','m2','mp','m4','mh','m6'}
 for _,key in ipairs(route) do markStoryPath(nil,nil,'pathMark_'..key) end
 assert(attrs.storyProgress.text=='1 of 8 story paths complete' and attrs.openStoryMap.text=='Story Paths')
 Time.time=Time.time+0.5
 for i=#route,1,-1 do markStoryPath(nil,nil,'pathMark_'..route[i]) end
 assert(attrs.storyProgress.text=='0 of 8 story paths complete')
end
-- Manual scores other than -10 check the goal. Only removing the goal forces -10.
do
 local count=#chat
 for i=1,6 do
  local field='sheetScore'..i
  local goal='check_'..i..'_1'
  local achievement='check_'..i..'_2'
  markChapterBox(nil,nil,achievement)
  editChapterScore(nil,'1.25',field)
  assert(options.sheet[i].checks==2 and attrs.sheetTotal.text=='')
  editChapterScore(nil,'-10',field)
  assert(options.sheet[i].checks==2 and attrs.sheetTotal.text=='-10')
  local value=({'-8','0','8','-3,5','-9.5','-12.5'})[i]
  editChapterScore(nil,value,field)
  assert(options.sheet[i].checks==3 and attrs['tick_'..i..'_1'].active)
  assert(attrs[field].text==value:gsub(',','.') and attrs.sheetTotal.text==attrs[field].text)
  editChapterScore(nil,'-10',field)
  assert(options.sheet[i].checks==3 and attrs.sheetTotal.text=='-10')
  editChapterScore(nil,'-11',field)
  assert(options.sheet[i].checks==3 and attrs.sheetTotal.text=='-11')
  markChapterBox(nil,nil,goal)
  assert(options.sheet[i].checks==2 and attrs[field].text=='-10' and attrs.sheetTotal.text=='-10' and #chat==count)
  markChapterBox(nil,nil,goal)
  Time.time=Time.time+0.49
  markChapterBox(nil,nil,achievement)
  assert(options.sheet[i].checks==2)
  Time.time=Time.time+0.01
  markChapterBox(nil,nil,achievement)
  assert(options.sheet[i].checks==0)
  editChapterScore(nil,'',field)
  assert(options.sheet[i].score=='' and attrs.sheetTotal.text=='' and #chat==count)
 end
 -- A bad value in a different column must not block a correction.
 editChapterScore(nil,'bad','sheetScore1')
 markChapterBox(nil,nil,'check_3_1')
 editChapterScore(nil,'6','sheetScore3')
 Time.time=Time.time+0.5
 markChapterBox(nil,nil,'check_3_1')
 assert(attrs.sheetScore3.text=='-10' and attrs.sheetTotal.text=='' and attrs.pathHint.text:find('Check Chapter 1'))
 editChapterScore(nil,'','sheetScore1')
 assert(attrs.sheetTotal.text=='-10' and #chat==count)
 editChapterScore(nil,'','sheetScore3')
 chat={}
 print('Passed all six Goal checks, manual loss correction, negative wins, totals and blanks')
end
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
-- Every chapter can be tracked in the guide or via earned cards.
do
 local original,oldSeats=options,seatedPlayerColors
 Vector=function(x,y,z)return {x=x,y=y,z=z} end
 SearchLib={atPosition=function()return {} end,inArea=function()return {} end}
 MAIN_BOARD_DATA={base={lvl1={},lvl2={}}}
 local noPieces=function()return {} end
 local guarded=false
 Campaign.guarded=function()return guarded end
 getBoardData=function()return {lvl1={{},{},{},{},{},{},{},{}},lvl2={{},{},{},{}}} end
 PLAYER_VARS={Blue={allZoneGuid='B',playAreaZoneGuid='PB'},Green={allZoneGuid='G',playAreaZoneGuid='PG'}}
 local groups,zones={},{}
 getObjectsWithTag=function(tag)return groups[tag] or {} end
 getObjectFromGUID=function(id)return {getObjects=function()return zones[id] or {} end} end
 getLocalIdolSlotPositions=noPieces
 RESEARCH_TRACK_DATA={[5]={rows={{z=4},{z=1},{z=-3},{z=-7},{z=-11},{z=-18}}},[6]={site1pos={10,2,-11}}}
 local function piece(name,x,z,tag)
  return {type='Card',setLock=function() end,isDestroyed=function()return false end,
    getName=function()return name end,getPosition=function()return Vector(x,2,z)end,
    isSmoothMoving=function() return false end,hasTag=function(t)return tag==t end}
 end
 groups.campaign={piece('Professor Kutil',9,6),piece('Professor Kutil',12,6)}
 groups.idol={piece('',9,-5),piece('',12,-5),piece('',14,-15),piece('',17,-15)}
 seatedPlayerColors={'Blue','Green','Red'}
 for n=1,6 do
  options={campaign=true,chapter=n,researchTrack=Campaign.tracks[n],chapterMode='Normal',unlocked={},playerBoards={},expansions={}}
  Campaign.journal=nil
  Campaign.startGuide(false)
  showChapterRules(Player.Blue,'3')
  assert(attrs.guideBlueRow1Hit.active and attrs.guideBlueRow1MarkFrame.active)
  assert(attrs.guideBlueRow1MarkInset.image=='arnakSetupIdol')
  showChapterRules(Player.Blue,'1')
  assert(not attrs.guideBlueRow1MarkFrame.active)
  showChapterRules(Player.Blue,'3')
  toggleAchievement(Player.Blue,'1')
  assert(attrs.guideGreenRow1Mark.color=='#FFFFFF')
  local first=Campaign.achievementId(1)
  assert(options.achievements[first])
  if n==1 then assert(first=='2118' and Campaign.achievementId(2)=='2106' and Campaign.achievementId(3)=='2201') end
  round=Campaign.lastRound()-1
  local standings={{color='Green',total=63,templeOrder=1},{color='Red',total=67,templeOrder=3},{color='Blue',total=58,templeOrder=2}}
  local cards={['2113']=true,['2110']=true,[Campaign.achievementId(3)]=true}
  Campaign.recordFinalScore(standings,cards)
  assert(not Campaign.journal)
  round=round+1
  Campaign.finish()
  local entry=Campaign.journal.sheet[n]
  assert(entry.score=='' and entry.checks==2)
  Campaign.recordFinalScore(standings,cards)
  local result=n==6 and '1.5' or '-6.5'
  assert(entry.score==result and entry.checks==11 and attrs['sheetScore'..n].text==result)
  assert(messages[#messages]:find('Chapter '..n..' won'))
  assert(entry.checks==11 and entry.score==result)
  if n==6 then
    local prior=#chat
    makeCampaignCode()
    assert(not options.lastCampaignCode and #chat==prior and not attrs.generateCode.active)
    assert(attrs.scoreCode.text=='Campaign Overview' and attrs.journalButton.text=='Overview')
    UI.setAttribute('scoreboard','active',true)
    UI.setAttribute('scoreActions','active',true)
    openScoreCampaign(Player.Blue,nil,'scoreCode')
    assert(attrs.campaignOverview.active and not attrs.historyContent.active)
    assert(attrs.overviewTitle.text=='Campaign won' and attrs.overviewScore6.text==result)
    assert(attrs.overviewEarned6.text=='2 / 3' and attrs.overviewTotal.text==attrs.sheetTotal.text)
    toggleStoryMap()
    assert(attrs.storyMap.active and not attrs.campaignOverview.active)
    toggleStoryMap()
    assert(attrs.campaignOverview.active)
    campaignCodeDone()
    assert(attrs.scoreboard.active and not attrs.historyPanel.active)
    entry=Campaign.journal.sheet[n]  -- Opening Paths rebuilds the sheet.
  end
  if n<6 then assert(checkToggle('earned'..first) and checkToggle('earned'..Campaign.achievementId(3))) end
  Time.time=Time.time+0.5
  markChapterBox(nil,nil,'check_'..n..'_3')
  assert(entry.checks==15 and entry.score==(n==6 and '5.5' or result))
  markChapterBox(nil,nil,'check_'..n..'_1')
  assert(messages[#messages]:find('Chapter '..n..' lost'))
  assert(entry.checks==14 and entry.score=='-10')
  if n==6 then
    showCampaignHistory()
    assert(attrs.overviewTitle.text=='Chapter 6 lost' and attrs.overviewScore6.text=='-10')
    campaignCodeDone()
  end
  local prior=#chat
  editChapterScore(nil,'-12','sheetScore'..n)
  Campaign.recordFinalScore(standings,cards)
  assert(entry.checks==15 and entry.score=='-12' and Campaign.journal.won)
  Time.time=Time.time+0.5
  markChapterBox(nil,nil,'check_'..n..'_1')
  editChapterScore(nil,'-8','sheetScore'..n)
  assert(#chat==prior and attrs['sheetScore'..n].text=='-8' and entry.score=='-8')
  assert(attrs.codeTitle.text:find('won',1,true) and attrs.codeTitle.text:find('Score -8',1,true))
  Campaign.recordFinalScore(standings,cards)
  assert(entry.checks==15 and entry.score=='-8')
  Time.time=Time.time+0.5
  markChapterBox(nil,nil,'check_'..n..'_1')
  assert(entry.checks==14 and entry.score=='-10')
  Time.time=Time.time+0.5
  markChapterBox(nil,nil,'check_'..n..'_1')
  toggleAchievement(Player.Green,'3')
  Campaign.recordFinalScore(standings,cards)
  assert(entry.checks==7 and entry.score==(n==6 and '0.5' or result))
  editChapterScore(nil,'12','sheetScore'..n)
  Campaign.recordFinalScore(standings,cards)
  assert(entry.score=='12')
  -- An unmet goal defaults to an accepted loss even with a better VP total.
  Campaign.journal=nil
  guarded=true
  standings[1].templeOrder=9
  standings[1].total=100
  local originalIdols=groups.idol
  groups.idol={}
  Campaign.recordFinalScore(standings,cards)
  assert(Campaign.journal.sheet[n].score=='-10' and Campaign.journal.sheet[n].checks%2==0)
  assert(messages[#messages]:find('Chapter '..n..' lost'))
  guarded=false
  groups.idol=originalIdols
  if n==4 then
    -- Moving pieces to the temple after a defeat must not change a recount.
    Campaign.journal=nil
    options.chapterLossRound,options.tideRound,round=2,2,2
    local prior=#messages
    standings[1].templeOrder=1
    assert(Campaign.lastRound()==2 and not Campaign.goalMet(standings,2))
    Campaign.recordFinalScore(standings,cards)
    assert(Campaign.journal.sheet[n].score=='-10' and Campaign.journal.sheet[n].checks%2==0)
    assert(#messages==prior and attrs.journalButton.active and not attrs.historyPanel.active and not attrs.storyMap.active)
    Scoreboard.fill(standings,false)
    attrs.scoreboard.active=true
    assert(attrs.historyPanel.rectAlignment=='MiddleCenter' and attrs.historyPanel.offsetXY=='0 0')
    assert(attrs.storyMap.rectAlignment=='MiddleCenter' and attrs.storyMap.offsetXY=='0 0')
    assert(attrs.storyMapBack.text=='Back' and attrs.closeCode.text=='Back')
    assert(attrs.scoreCampaignResult.text==attrs.codeTitle.text and attrs.codeTitle.text:find('lost'))
    openScoreCampaign(Player.Blue,nil,'scorePaths')
    assert(not attrs.scoreboard.active and attrs.storyMap.active and not attrs.historyContent.active)
    markStoryPath(nil,nil,'pathMark_h1')
    assert(attrs.circle_h1.active)
    toggleStoryMap()
    assert(attrs.scoreboard.active and not attrs.historyPanel.active and not attrs.storyMap.active)
    openScoreCampaign(Player.Blue,nil,'scoreCode')
    assert(not attrs.scoreboard.active and attrs.historyContent.active and not attrs.storyMap.active)
    toggleStoryMap()
    assert(not attrs.historyContent.active and attrs.storyMap.active and attrs.circle_h1.active)
    toggleStoryMap()
    assert(attrs.historyPanel.active and attrs.historyContent.active and not attrs.storyMap.active)
    campaignCodeDone()
    assert(attrs.scoreboard.active and not attrs.historyPanel.active and not options.lastCampaignCode)
    closeScoreboard()
    assert(not attrs.scoreboard.active and not attrs.historyPanel.active and not attrs.storyMap.active)
    print('Passed campaign paths, editable marks, code, nested Back and exile close')
    attrs.scoreboard.active=true
    showCampaignHistory()
    assert(attrs.historyPanel.active and not attrs.storyMap.active and not attrs.scoreboard.active)
    toggleStoryMap()
    assert(attrs.storyMap.active and attrs.sheetScore4.text=='-10')
    campaignCodeDone()
    assert(not attrs.storyMap.active and not attrs.historyPanel.active)
    Campaign.recordFinalScore(standings,cards)
    assert(Campaign.journal.sheet[n].score=='-10' and #messages==prior and not attrs.historyPanel.active)
    -- No panels when the last tide is pending, on a final loss, or on reload with a code.
    options.chapterLossRound,options.tideRound,round=nil,4,5
    Campaign.journal=nil
    Campaign.finish()
    assert(not attrs.historyPanel.active)
    options.chapterLossRound,options.tideRound=5,5
    Campaign.recordFinalScore(standings,cards)
    assert(attrs.journalButton.active and not attrs.historyPanel.active and not attrs.storyMap.active)
    options.lastCampaignCode='saved'
    Campaign.finish()
    assert(not attrs.historyPanel.active and attrs.journalButton.active)
    assert(not attrs.scorePaths.active and attrs.scoreCode.offsetXY=='0 0')
    attrs.scoreboard.active=true
    openScoreCampaign(Player.Blue,nil,'scoreCode')
    assert(attrs.campaignCode.readOnly and attrs.historyPanel.active and not attrs.scoreboard.active)
    campaignCodeDone()
    assert(attrs.scoreboard.active)
    closeScoreboard()
    showCampaignHistory()
    assert(attrs.historyPanel.active and attrs.campaignCode.text=='saved' and not attrs.storyMap.active)
    campaignCodeDone()
    options.lastCampaignCode=nil
    print('Passed on-demand journal, map and code after early and final Chapter 4 losses')
  elseif n==5 then
    -- Even if both players got there first, reaching the temple ends play.
    Campaign.journal=nil
    options.chapterLossRound,round=3,3
    standings[1].templeOrder,standings[3].templeOrder=1,2
    local prior=#messages
    assert(Campaign.lastRound()==3)
    Campaign.recordFinalScore(standings,cards)
    assert(Campaign.journal.sheet[n].score=='-10' and not Campaign.journal.won)
    assert(#messages==prior and not attrs.historyPanel.active and not attrs.storyMap.active)
  end
 end
 options={campaign=true,chapter=2,unlocked={}}
 Campaign.journal=nil
 round=4
 Campaign.recordFinalScore({{color='Blue',total=66,guardian=15,templeOrder=1},{color='Red',total=60}},{})
 assert(Campaign.journal.sheet[2].score=='6' and Campaign.journal.sheet[2].checks==5 and checkToggle('earned2115'))
 assert(not Campaign.goalMet({{color='Red',templeOrder=1},{color='Blue',templeOrder=2}},1))
 -- Check real board predicates, including achievements that disappear by scoring.
 Campaign.journal=nil
 local function begin(n,coop)
  groups,zones={},{}
  round=1
  options={campaign=true,chapter=n,chapterMode='Normal',researchTrack=Campaign.tracks[n]}
  seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
  Campaign.startGuide(false)
  showChapterRules(Player.Blue,'3')
 end
 -- Rescue IDs survive upgrades and later replacements. Only a settled
 -- assistant in a human slot can add to the campaign history.
 do
  local function assistant(id,x)
   local a=piece('',x,6,'assistant')
   a.getGUID=function()return id end
   return a
  end
  assistantSlots={Blue={{pos=Vector(40,2,6)}},Green={{pos=Vector(-40,2,6)}},Red={{pos=Vector(-55,2,6)}}}
  for _,n in ipairs({2,4}) do
   begin(n,true)
   options.achievements={}
   for i=1,3 do options.achievements[Campaign.achievementId(i)]=true end
   if n==4 then options.rescued={'51ad0d','edfd74'} end
   local a,b=assistant(n==2 and '51ad0d' or 'b22096',40),assistant(n==2 and 'edfd74' or '8e4638',-40)
   a.held_by_color='Blue'
   b.isSmoothMoving=function()return true end
   groups.assistant={a,b,assistant('b22096',-55),assistant('8e4638',12)}
   Campaign.checkAchievements()
   assert(#options.rescued==n-2)
   a.held_by_color=nil
   a.is_face_down=true
   Campaign.checkAchievements()
   Campaign.checkAchievements()
   assert(#options.rescued==n-1)
   groups.assistant={assistant('normal',40),b}
   b.isSmoothMoving=function()return false end
   round=Campaign.lastRound()
   Campaign.finish()
   assert(#options.rescued==n)
   for i=1,4 do assert(checkToggle('rescue'..i)==(i<=n)) end
   clickSetupIdol(nil,nil,'rescue1Hit')
   Campaign.checkAchievements()
   Campaign.finish()
   assert(not checkToggle('rescue1'))
   Campaign.journal=nil
  end
  begin(3,false)
  groups.assistant={assistant('b22096',40)}
  Campaign.checkAchievements()
  assert(not options.rescued)
  assistantSlots={}
  print('Chapter 2 and 4 assistant identities, prior rescues, last-second rescues and manual corrections passed')
 end
 -- The two purchase counters share the values used by scripted purchases.
 for _,coop in ipairs({false,true}) do
  for _,n in ipairs({1,5}) do
   begin(n,coop)
   local row=n==1 and 2 or 1
   local key=n==1 and 'itemCoins' or 'marketCount'
   local limit=(n==1 and 7 or 6)*(coop and 2 or 1)
   local reward=Campaign.achievementId(row)
   local prefix='guideBlueRow'..row
   local function adjust(who,action)
    local id='guide'..who..'Row'..row..action
    _G[attrs[id].onClick](Player[who],nil,id)
   end
   assert(attrs[prefix..'More'].active and not attrs[prefix..'Less'].interactable)
   assert(attrs[prefix..'Hit'].width==538 and attrs[prefix..'Body'].width==386)
   assert(not attrs['guideBlueRow'..(3-row)..'More'].active)
   adjust('Blue','Less')
   assert((options[key] or 0)==0)
   if coop then showChapterRules(Player.Green,'3') end
   adjust('Blue','More')
   assert(options[key]==1 and attrs[prefix..'Label'].text:find('1 / '..limit))
   if coop then assert(attrs['guideGreenRow'..row..'Label'].text==attrs[prefix..'Label'].text) end
   showChapterRules(Player.Blue,'1')
   assert(not attrs[prefix..'More'].active and attrs[prefix..'Body'].width==466)
   adjust('Blue','More')
   assert(options[key]==1)
   options[key]=limit-1
   Campaign.startGuide(false)
   showChapterRules(Player.Blue,'3')
   if coop then showChapterRules(Player.Green,'3') end
   local originalPut=Campaign.putOnDeck
   Campaign.putOnDeck=function() error('Manual progress must leave the card in place') end
   local prior=#chat
   adjust(coop and 'Green' or 'Blue','More')
   adjust('Blue','More')
   assert(options[key]==limit and options.achievements[reward] and #chat==prior+1)
   assert(chat[#chat]:find(n==1 and 'Customer of the Year' or 'Big Spender',1,true)==1)
   assert(chat[#chat]:find(n==1 and 'Soda Pop' or "Jeweler's Loupe",1,true))
   assert(chat[#chat]:find(coop and "either player's deck" or 'your deck',1,true))
   assert(chat[#chat]:find('without playing it',1,true) and chat[#chat]:find('Click - to undo',1,true))
   assert(not attrs[prefix..'More'].interactable and attrs[prefix..'Less'].interactable)
   Campaign.checkAchievements()
   assert(#chat==prior+1)
   adjust('Blue','Less')
   assert(options[key]==limit-1 and options.achievements[reward]==nil)
   Campaign.journal={sheet={[n]={checks=0}}}
   adjust('Blue','More')
   assert(#chat==prior+2 and options.achievements[reward])
   adjust('Blue','Less')
   assert(options[key]==limit-1 and options.achievements[reward]==nil)
   Campaign.journal=nil
   for _,mark in ipairs({true,false}) do
    Campaign.setAchievement(row,mark)
    adjust('Blue','More')
    assert(attrs[prefix..'Less'].interactable)
    adjust('Blue','Less')
    assert(options[key]==limit-1 and options.achievements[reward]==mark)
   end
   options.achievements[reward]=nil
   Campaign.putOnDeck=originalPut
   options[key]=limit
   Campaign.checkAchievements()
   assert(options.achievements[reward] and not attrs[prefix..'More'].interactable)
   assert(attrs[prefix..'Less'].interactable==(n==5))
   adjust(coop and 'Green' or 'Blue','Less')
   if n==5 then
    assert(chat[#chat]:find("Big Spender earned! Put Jeweler's Loupe on top of ",1,true)==1)
    -- Even an automatic Big Spender completion is reversible, including from the other seat.
    assert(options[key]==limit-1 and options.achievements[reward]==nil)
    assert(attrs[prefix..'More'].interactable)
    assert(attrs[prefix..'Label'].text:find((limit-1)..' / '..limit,1,true))
    if coop then assert(attrs.guideGreenRow1Label.text==attrs[prefix..'Label'].text) end
    Campaign.checkAchievements()
    assert(not options.achievements[reward])
    adjust('Blue','More')
    assert(options.achievements[reward] and options[key]==limit)
    -- An explicit mark change after reaching the target is independent of the tally.
    toggleAchievement(Player.Blue,'1')
    adjust('Blue','Less')
    assert(options[key]==limit-1 and options.achievements[reward]==false)
    adjust('Blue','More')
    toggleAchievement(Player.Blue,'1')
    adjust('Blue','Less')
    assert(options[key]==limit-1 and options.achievements[reward]==true)
   else
    assert(options[key]==limit and options.achievements[reward])
   end
   options.lastCampaignCode='saved'
   showChapterRules(Player.Blue,'3')
   assert(not attrs[prefix..'More'].active and not attrs[prefix..'Less'].active)
   local frozen=options[key]
   adjust('Blue','Less')
   assert(options[key]==frozen)
  end
 end
 print('Shared manual purchase progress, undo, bounds and reward checks passed')
 local function pile(tag,count)
  local list={}
  for i=1,count do list[i]=piece('',50,i,tag) end
  return list
 end
 -- Exercise the real placement path and the recipient buttons for Chapters 1-2.
 do
  local find,zone,decode,down=SearchLib.atPosition,PlayermatApi.getZonePosition,JSON,facedown
  local physics,waitTime=Physics,Wait.time
  local card,awards,recipient,locked,covered,tagged,timer,delay
  local function setup(n,coop,id,x,z)
   begin(n,coop)
   awards,recipient,locked,tagged,covered,timer=0,nil,false,false,false,nil
   card=piece(id,x,z)
   card.getGMNotes=function()return {id=id} end
   card.setRotation=function(r)assert(r==facedown) end
   card.setPositionSmooth=function(p,collide)assert(collide==false and p.y>2.5) end
   SearchLib.atPosition=function(p,filter)
    if filter=='isCard' then
     assert(p.x==x and p.z==z)
     return {card}
    end
    assert(filter=='isCardOrDeck')
    if p.x==8 and p.z==38 then return {} end
    assert(p.owner=='Blue' or p.owner=='Green')
    return {{isDestroyed=function()return false end,getBounds=function()return {center={y=2},size={y=1}} end,
     putObject=function(c)
      assert(c==card and not locked and not tagged)
      awards,recipient=awards+1,p.owner
     end}}
   end
  end
  JSON={decode=function(data)return data end}
  facedown='down'
  PlayermatApi.getZonePosition=function(color,name)
   assert(name=='Deck' and color~='Red')
   return {owner=color,setAt=function(p,k,v)p[k]=v return p end}
  end
  local function claim(key,name)
   assert(awards==0 and attrs[key..'Choice'].active and attrs[key..'Title'].text=='Who gets '..name..'?')
   local button=key..'Player2'
   local fn,arg=attrs[button].onClick:match('^(%a+)%((%d+)%)$')
   _G[fn](Player.Blue,arg,button)
   _G[fn](Player.Green,arg,button)
   assert(awards==1 and recipient=='Green' and not attrs[key..'Choice'].active)
  end
  local function tile(value)
   local obj=piece('Tile',48,8,'temple')
   obj.type='Generic'
   obj.getDescription=function()return tostring(value) end
   return obj
  end
  for _,value in ipairs({6,11}) do
   setup(1,false,'2201',26,10)
   zones.B={tile(2),tile(value)}
   zones.B[2].held_by_color='Blue'
   Campaign.checkAchievements()
   assert(not options.achievements and awards==0)
   zones.B[2].held_by_color=nil
   Campaign.checkAchievements()
   Campaign.checkAchievements()
   assert(options.achievements['2201'] and awards==1 and recipient=='Blue')
   assert(attrs.guideBlueRow3Mark.color=='#FFFFFF')
  end
  setup(1,true,'2201',26,10)
  zones.B,zones.G={tile(6),tile(11)},{tile(2)}
  Campaign.checkAchievements()
  assert(not options.achievements and not attrs.owlIdolChoice.active)
  zones.G={tile(6)}
  Campaign.checkAchievements()
  claim('owlIdol','Owl Idol')

  local prior=#chat
  for _,coop in ipairs({false,true}) do
   for _,info in ipairs({{'guardian','2115',-8,3,6,'saddle','Saddle'},
                          {'idol','2108',1,2,3,'templeMap','Map to the Temple'}}) do
    local tag,id,z,soloCount,teamCount,key,name=table.unpack(info)
    setup(2,coop,id,-26,z)
    zones.B=pile(tag,soloCount-1)
    if coop then zones.G=pile(tag,teamCount-soloCount) end
    Campaign.checkAchievements()
    assert(not options.achievements and awards==0)
    table.insert(zones.B,piece('',50,8,tag))
    Campaign.checkAchievements()
    Campaign.checkAchievements()
    assert(options.achievements[id])
    if coop then claim(key,name) else assert(awards==1 and recipient=='Blue') end
   end
  end
  setup(2,false,'2108',-26,1)
  card.held_by_color='Blue'
  zones.B=pile('idol',2)
  Campaign.checkAchievements()
  assert(awards==0 and options.achievements['2108'])
  setup(2,false,'2115',-26,-8)
  Campaign.setAchievement(2,false)
  zones.B=pile('guardian',3)
  Campaign.checkAchievements()
  assert(awards==0 and options.achievements['2115']==false)

  -- A single loose encounter still covers the radio. Put it back during
  -- the delay, then take it again. Only the uninterrupted second counts.
  Wait.time=function(fn,seconds)assert(not timer) timer,delay=fn,seconds end
  local function tick(seconds)
   assert(timer and delay==seconds)
   local fn=timer
   timer=nil
   fn()
  end
  Physics={cast=function()
   if covered then return {{hit_object={type='Card'}}} end
   return {{hit_object=card}}
  end}
  local function watch()
   locked,tagged,covered=true,true,true
   card.getPosition=function()
    return setmetatable({},{__add=function()return Vector(26,2,-11) end})
   end
   card.setLock=function(v)locked=v end
   card.isDestroyed=function()return false end
   card.hasTag=function(t)return tagged and t=='underEncounters' end
   card.removeTag=function(t)assert(t=='underEncounters') tagged=false end
   watchEncounterReward(card)
   tick(1)
   assert(locked and tagged and not options.achievements)
   covered=false
   tick(0.5)
  end
  for _,coop in ipairs({false,true}) do
   setup(2,coop,'2112',26,-11)
   watch()
   assert(locked and not options.achievements)
   covered=true
   tick(1)
   assert(awards==0 and locked and not options.achievements)
   covered=false
   tick(0.5)
   assert(awards==0 and not options.achievements)
   tick(1)
   assert(not timer and not locked and not tagged and options.achievements['2112'])
   if coop then
    Campaign.startGuide(false)
    claim('radio','Radio Transceiver')
   else assert(awards==1 and recipient=='Blue') end
  end
  assert(#chat==prior,'Unexpected Chapter 2 reward chat')
  for _,coop in ipairs({false,true}) do
   setup(4,coop,'2107',26,-11)
   watch()
   assert(locked and tagged and awards==0 and not options.achievements)
   tick(1)
   assert(not timer and not locked and not tagged and options.achievements['2107'])
   if coop then claim('dinghy','Dinghy') else assert(awards==1 and recipient=='Blue') end

   for _,info in ipairs({{3,'2116',-8,'wickerCart','Wicker Cart'},
                          {3,'2117',1,'spectacles','Spectacles'},
                          {4,'2207',-8,'guardianBlessing',"Guardian's Blessing"},
                          {4,'2203',1,'mantle','Mantle of Dusk'}}) do
    local n,id,z,key,name=table.unpack(info)
    setup(n,coop,id,-26,z)
    if id=='2117' then
     zones.PB=pile('artifact',5)
     if coop then zones.PG=pile('artifact',5) end
     getVpValue=function()return 1,'Artifact' end
     for _,zone in pairs(zones) do for _,obj in ipairs(zone) do obj.getGMNotes=function()return 'artifact' end end end
     zones.PB[1].held_by_color='Blue'
     Campaign.checkAchievements()
     zones.PB[1].held_by_color=nil
    elseif id=='2203' then
     groups.campaign={piece('Professor Kutil',9,6)}
     if coop then table.insert(groups.campaign,piece('Professor Kutil',12,6)) end
     round=5
     Campaign.checkAchievements()
     round=4
    else
     zones.B=pile('guardian',3)
     if coop then zones.G=pile('guardian',4) end
     Campaign.checkAchievements()
     table.insert(zones.B,piece('',50,8,'guardian'))
     if n==4 then zones.B[4].is_face_down=true end
    end
    assert(not options.achievements and awards==0)
    Campaign.checkAchievements()
    Campaign.checkAchievements()
    assert(options.achievements[id])
    if coop then
     Campaign.startGuide(false)
     claim(key,name)
    else assert(awards==1 and recipient=='Blue') end
   end
  end
  assert(#chat==prior,'Unexpected reward chat')
  print('Chapter 3 and 4 rewards, delayed Dinghy, Swift Rescue deadline and co-op recipients passed')
  do
   local oldVp,oldSpot,oldLocation,oldFace=getVpValue,OTHER_EXILED_SPOT,getCardBoardLocation,faceup
   getVpValue=function(md)return 0,md.type,md.id end
   faceup='up'
   OTHER_EXILED_SPOT={pos=Vector(-26.5,2,47),rot='side'}
   getCardBoardLocation=function(kind) assert(kind=='Fear') return Vector(0,2,40) end
   for _,coop in ipairs({false,true}) do
    for _,mode in ipairs({'mixed','pile','loose','stray','undo','withdraw'}) do
     setup(3,coop,'2104',8,38)
     local lookup=SearchLib.atPosition
     local target=coop and 12 or 6
     local items,returned,exiled={},0,0
     local function remove(obj)
      for i,x in ipairs(items) do if x==obj then table.remove(items,i) return end end
     end
     local function fear(hidden)
      local obj=piece(hidden and 'Hidden Fear' or 'Fear',8,38)
      obj.getGMNotes=function()return {id=hidden and '1024' or '0000',type=hidden and 'Starter' or 'Fear'}end
      obj.isDestroyed=function()return false end
      obj.setRotation=function(rot)assert(rot==(hidden and 'side' or 'up')) end
      obj.setPositionSmooth=function(_,collide)assert(collide==false) remove(obj) end
      return obj
     end
     local function stack(list)
      local deck=piece('',8,38)
      deck.type='Deck'
      deck.getQuantity=function()return #list end
      deck.getObjects=function()
       local entries={}
       for i,c in ipairs(list) do
        entries[i]={index=i-1,gm_notes=c.getGMNotes(),nickname=c.getName()}
       end
       return entries
      end
      deck.isDestroyed=function()return false end
      deck.setRotation=function(rot)assert(rot=='up')end
      deck.setPositionSmooth=function(_,collide)assert(collide==false) remove(deck)end
      deck.takeObject=function(args)
       local obj=table.remove(list,args.index+1)
       if #list==1 then remove(deck) table.insert(items,list[1]) end
       if obj~=card then obj.setRotation(args.rotation) end
       args.callback_function(obj)
      end
      return deck
     end
     SearchLib.atPosition=function(p,filter)
      if p.x==8 and p.z==38 then
       local hits={}
       for _,obj in ipairs(items) do
        if filter=='isCardOrDeck' or filter=='is'..obj.type then table.insert(hits,obj) end
       end
       return hits
      elseif p.owner then return lookup(p,filter) end
      assert(p.z==40 or p.z==47)
      return {{getBounds=function()return {center={y=2},size={y=1}} end,isDestroyed=function()return false end,
       putObject=function(obj)
        if p.z==47 then
         assert(obj.getName()=='Hidden Fear')
         exiled=exiled+1
        elseif obj.type=='Deck' then
         for _,e in ipairs(obj.getObjects()) do assert(e.nickname=='Fear') returned=returned+1 end
        else assert(obj.getName()=='Fear') returned=returned+1 end
       end}}
     end
     items={card}
     for i=1,target do items[#items+1]=fear(i==1) end
     Campaign.checkAchievements()
     assert(options.weaponComplete and options.weaponDelivery and awards==0 and delay==1)
     assert(exiled==0 and returned==0 and not options.weaponPending)
     if mode=='undo' then
      Campaign.setAchievement(1,false)
     elseif mode=='withdraw' then
      table.remove(items)
     elseif mode=='mixed' or mode=='stray' then
      -- Simulate TTS combining everything during the delay, then reloading.
      if mode=='stray' then
       local extra=piece('Unrelated',8,38)
       extra.getGMNotes=function()return {id='9999',type='Item'} end
       table.insert(items,extra)
      end
      items={stack(items)}
      timer=nil
      Campaign.startGuide(false)
     elseif mode=='pile' then
      local hidden=table.remove(items,2)
      table.remove(items,1)
      items={card,stack(items),hidden}
     end
     tick(1)
     if mode=='undo' or mode=='withdraw' then
      assert(exiled==0 and returned==0 and awards==0 and not options.weaponPending)
      assert(not options.achievements['2104'])
     else
      assert(exiled==1 and returned==target-1 and not options.weaponDelivery)
      assert(options.achievements['2104'] and options.weaponCount==target)
      if coop then claim('weapon','Improvised Weapon') else assert(awards==1 and recipient=='Blue') end
      Campaign.checkAchievements()
      assert(not timer and awards==1)
     end
    end
   end
   getVpValue,OTHER_EXILED_SPOT,getCardBoardLocation,faceup=oldVp,oldSpot,oldLocation,oldFace
   print('Improvised Weapon delayed placement, loose, mixed and split stacks, Hidden Fear, reload and corrections passed')
  end
  for _,coop in ipairs({false,true}) do
   for i,info in ipairs({{'2114',-26,1,'motorcycle','Motorcycle'},
                         {'2212',25,11,'gong','Gong of Awakening'},
                         {'2205',-26,-8,'sacredBranch','Sacred Branch'}}) do
    local id,x,z,key,name=table.unpack(info)
    setup(6,coop,id,x,z)
    local before=#chat
    Campaign.earnedNow(i)
    Campaign.earnedNow(i)
    assert(awards==0 and options[key..'Delivery'] and not options[key..'Pending'])
    assert(chat[#chat]==Campaign.achievementNames[6][i]..' earned!')
    tick(1)
    if coop then claim(key,name) else assert(awards==1 and recipient=='Blue') end
    assert(#chat==before+1 and not options[key..'Delivery'])
   end
  end
  setup(6,false,'2114',-26,1)
  Campaign.earnedNow(1)
  Campaign.setAchievement(1,false)
  tick(1)
  assert(awards==0)
  setup(6,false,'2205',-26,-8)
  Campaign.earnedNow(3)
  timer=nil
  Campaign.startGuide(false)
  tick(1)
  assert(awards==1)
  print('Chapter 6 delayed rewards, announcements, co-op choices, undo and reload passed')
  SearchLib.atPosition,PlayermatApi.getZonePosition,JSON,facedown=find,zone,decode,down
  Physics,Wait.time=physics,waitTime
  print('Owl Idol, Radio Transceiver, Saddle and Map to the Temple solo and co-op rewards passed')
 end
 begin(1,true)
 groups.research={piece('Blue Magnifying Glass',9,6),piece('Green Magnifying Glass',12,6)}
 zones.B,zones.G=pile('temple',1),pile('temple',1)
 zones.B[1].getDescription=function()return '11' end
 zones.G[1].getDescription=function()return '2' end
 Campaign.checkAchievements()
 assert(not options.achievements)
 zones.G[1].getDescription=function()return '6' end
 Campaign.checkAchievements()
 assert(options.achievements['2201'])
 begin(2,true)
 zones.B,zones.G=pile('guardian',3),pile('guardian',3)
 for _,obj in ipairs(pile('idol',3)) do table.insert(zones.B,obj) end
 local slots=getLocalIdolSlotPositions
 getLocalIdolSlotPositions=function()return {Vector(50,2,2)} end
 boards.Blue.positionToWorld=function(p)return p end
 boards.Green.positionToWorld=boards.Blue.positionToWorld
 Campaign.checkAchievements()
 assert(options.achievements['2115'] and not options.achievements['2108'])
 getLocalIdolSlotPositions=slots
 Campaign.checkAchievements()
 assert(options.achievements['2108'])
 begin(3,false)
 zones.B=pile('guardian',4)
 zones.B[4].is_face_down=true
 zones.PB=pile('artifact',5)
 getVpValue=function()return 1,'Artifact' end
 for _,obj in ipairs(zones.PB) do obj.getGMNotes=function()return 'artifact' end end
 Campaign.checkAchievements()
 assert(options.achievements['2117'] and not options.achievements['2116'])
 assert(attrs.guideBlueRow2Label.text:find('3 / 4'))
 zones.PB={}
 zones.B[4].is_face_down=false
 Campaign.checkAchievements()
 assert(options.achievements['2116'] and options.achievements['2117'])
 begin(4,false)
 round=5
 groups.campaign={piece('Professor Kutil',9,6)}
 zones.B=pile('guardian',4)
 Campaign.checkAchievements()
 assert(options.achievements['2207'] and not options.achievements['2203'])
 round=4
 Campaign.checkAchievements()
 assert(options.achievements['2203'])
 begin(5,false)
 MAIN_BOARD_DATA.base.lvl1={{pos=Vector(-17,2,-11)},{pos=Vector(-10,2,-9)}}
 local markers={piece('Fear',-17,-11),piece('Fear',-17,-11),piece('Fear',-10,-9)}
 SearchLib.inArea=function()return markers end
 -- Fated Confrontation. Use the real deck placement and award exactly once.
 do
  local find,zone,decode,down=SearchLib.atPosition,PlayermatApi.getZonePosition,JSON,facedown
  local awards,rotation,height,lookups=0,nil,nil,0
  local scepter=piece('Scepter of Kar-Kal',25,-5)
  scepter.getGMNotes=function()return {id='2210',type='Artifact'} end
  scepter.setRotation=function(r)rotation=r end
  scepter.setPositionSmooth=function(p,collide)assert(collide==false) height=p.y end
  local available={scepter}
  local deck={isDestroyed=function()return false end,getBounds=function()return {center={y=2},size={y=1}} end,
   putObject=function(card)
    assert(card==scepter and rotation=='down' and height>2.5)
    awards=awards+1
   end}
  facedown='down'
  JSON={decode=function(data)return data end}
  PlayermatApi.getZonePosition=function(player,name)
   assert(player=='Blue' and name=='Deck')
   return {setAt=function(p,k,value)p[k]=value return p end}
  end
  SearchLib.atPosition=function(pos,filter)
   if filter=='isCardOrDeck' then return {deck} end
   assert(filter=='isCard' and pos.x==25 and pos.z==-5)
   lookups=lookups+1
   return available
  end
  local convoy=piece('Supply convoy',10,-11+1.45)
  -- Leave the middle clear for the rival. The player's glass can sit
  -- near the right edge on the lower reward strip of the hidden tile.
  local glass=piece('Blue Magnifying Glass',10+2.7,-11-3.1)
  local function arrange(coop)
   begin(5,coop)
   groups.campaign={convoy}
   groups.research={glass,piece('Red Magnifying Glass',10,-11)}
  end
  arrange(false)
  local prior=#chat
  -- Neither the rival's red glass nor a convoy on the next site qualifies.
  groups.research[1]=piece('Blue Magnifying Glass',10,-11-6.2)
  Campaign.checkAchievements()
  groups.research[1]=glass
  groups.campaign[1]=piece('Supply convoy',3.72,-2.03+1.45)
  Campaign.checkAchievements()
  assert(not options.achievements and #chat==prior and lookups==0)
  groups.campaign[1]=convoy
  glass.held_by_color='Blue'
  Campaign.checkAchievements()
  glass.held_by_color=nil
  convoy.isSmoothMoving=function()return true end
  Campaign.checkAchievements()
  convoy.isSmoothMoving=function()return false end
  assert(not options.achievements and #chat==prior and lookups==0)
  Campaign.checkAchievements()
  Campaign.checkAchievements()
  Campaign.startGuide(false)
  Campaign.checkAchievements()
  assert(options.achievements['2210'] and not options.achievements['2111'])
  assert(awards==1 and lookups==1 and #chat==prior+1)
  assert(chat[#chat]=='Fated Confrontation earned! Scepter of Kar-Kal is on top of your deck.')
  arrange(false)
  Campaign.setAchievement(3,false)
  Campaign.checkAchievements()
  assert(options.achievements['2210']==false and lookups==1)
  arrange(false)
  Campaign.checkAchievements(true)
  assert(options.achievements['2210'] and lookups==1)
  -- Already taken, wrong card, held card or moving reward. Preserve the mark.
  local other=piece('Other card',25,-5)
  other.getGMNotes=function()return {id='2111'} end
  for _,state in ipairs({'absent','other','held','moving'}) do
   arrange(false)
   available=state=='absent' and {} or {state=='other' and other or scepter}
   scepter.held_by_color=state=='held' and 'Blue' or nil
   scepter.isSmoothMoving=function()return state=='moving' end
   prior=#chat
   Campaign.checkAchievements()
   Campaign.checkAchievements()
   assert(options.achievements['2210'] and awards==1 and #chat==prior+1)
   assert(chat[#chat]=='Fated Confrontation earned! Put Scepter of Kar-Kal on top of your deck.')
  end
  -- Require both humans and both convoys, allowing either player to gain it.
  arrange(true)
  prior=#chat
  local before=lookups
  groups.campaign[2]=piece('Supply convoy',12.1,-11+1.45)
  Campaign.checkAchievements()
  assert(not options.achievements)
  groups.research[3]=piece('Green Magnifying Glass',10-2.7,-11+3.1)
  groups.campaign[2]=piece('Supply convoy',5,-11)
  Campaign.checkAchievements()
  assert(not options.achievements)
  groups.campaign[2]=piece('Supply convoy',12.1,-11+1.45)
  Campaign.checkAchievements()
  Campaign.checkAchievements()
  assert(options.achievements['2210'] and awards==1 and lookups==before and #chat==prior+1)
  assert(chat[#chat]=="Fated Confrontation earned! Put Scepter of Kar-Kal on top of either player's deck.")
  SearchLib.atPosition,PlayermatApi.getZonePosition,JSON,facedown=find,zone,decode,down
  begin(5,false)
 end
 -- Ambush the Convoy uses distinct sites and shares one choice across both screens.
 do
  local find,zone,decode,down=SearchLib.atPosition,PlayermatApi.getZonePosition,JSON,facedown
  local flare=piece('Flare Gun',-26,1)
  local loupe=piece("Jeweler's Loupe",-26,21)
  local awards,available,rotation,height,recipient,top=0,{flare}
  flare.getGMNotes=function()return {id='2111',type='Item'} end
  flare.setRotation=function(r)rotation=r end
  flare.setPositionSmooth=function(p,collide)assert(collide==false) height=p.y end
  loupe.getGMNotes=function()return {id='2120',type='Item'} end
  loupe.setRotation,loupe.setPositionSmooth=flare.setRotation,flare.setPositionSmooth
  JSON={decode=function(data)return data end}
  facedown='down'
  PlayermatApi.getZonePosition=function(color,name)
   assert(name=='Deck' and color~='Red')
   return {owner=color,setAt=function(p,k,value)p[k]=value return p end}
  end
  SearchLib.atPosition=function(pos,filter)
   if filter=='isCard' then
    if pos.x==-26 and pos.z==21 then return {loupe} end
    assert(pos.x==-26 and pos.z==1)
    return available
   end
   assert(filter=='isCardOrDeck')
   return {{isDestroyed=function()return false end,getBounds=function()return {center={y=2},size={y=1}} end,
    putObject=function(card)
     assert((card==flare or card==loupe) and rotation=='down' and height>2.5)
     awards,recipient,top=awards+1,pos.owner,card
    end}}
  end
  local function click(who,id)
   local fn,arg=attrs[id].onClick:match('^(%a+)%((%d+)%)$')
   _G[fn](Player[who],arg,id)
  end
  Campaign.checkAchievements()
  assert(not options.achievements and awards==0) -- two markers on the same site
  table.insert(markers,piece('Fear',10,-11))
  Campaign.checkAchievements()
  Campaign.checkAchievements()
  assert(options.achievements['2111'] and awards==1 and recipient=='Blue' and not attrs.flareGunChoice.active)
  assert(chat[#chat]=='Ambush the Convoy earned! Flare Gun is on top of your deck.')
  begin(5,false)
  Campaign.checkAchievements(true)
  assert(options.achievements['2111'] and awards==1)
  begin(5,false)
  Campaign.setAchievement(2,false)
  Campaign.checkAchievements()
  assert(options.achievements['2111']==false and awards==1)
  begin(5,false)
  flare.held_by_color='Blue'
  Campaign.checkAchievements()
  flare.held_by_color=nil
  assert(awards==1 and chat[#chat]:find('Ambush the Convoy earned! Put Flare Gun',1,true)==1)

  begin(5,true)
  MAIN_BOARD_DATA.base.lvl2={{pos=Vector(-17,2,5)},{pos=Vector(-10,2,5)}}
  table.insert(markers,piece('Fear',-17,5))
  Campaign.checkAchievements()
  assert(not options.achievements and not attrs.flareGunChoice.active)
  table.insert(markers,piece('Fear',-10,5))
  for seat,color in ipairs({'Blue','Green'}) do
   local prior=#chat
   Campaign.checkAchievements()
   Campaign.checkAchievements()
   assert(options.achievements['2111'] and options.flareGunPending and #chat==prior+1)
   assert(attrs.flareGunChoice.active and attrs.flareGunChoice.visibility=='Blue|Green')
   assert(attrs.flareGunPlayer1.text=='Alex' and attrs.flareGunPlayer2.text=='Sam')
   assert(chat[#chat]=='Ambush the Convoy earned! Choose who gets Flare Gun.')
   attrs.flareGunChoice.active=false
   Campaign.startGuide(false)
   click('Red','flareGunPlayer1')
   assert(attrs.flareGunChoice.active and awards==seat)
   click(seat==1 and 'Green' or 'Blue','flareGunPlayer'..seat)
   click(color,'flareGunPlayer'..(3-seat))
   Campaign.startGuide(false)
   Campaign.checkAchievements()
   assert(awards==seat+1 and recipient==color and #chat==prior+2)
   assert(chat[#chat]=="Flare Gun is on top of "..getPlayerName(color).."'s deck.")
   assert(not options.flareGunPending and not attrs.flareGunChoice.active)
   begin(5,true)
  end
  Campaign.checkAchievements()
  Campaign.setAchievement(2,false)
  click('Green','flareGunPlayer2')
  assert(not attrs.flareGunChoice.active and awards==3 and not options.flareGunPending)
  begin(5,true)
  Campaign.checkAchievements()
  click('Blue','flareGunClose')
  assert(not attrs.flareGunChoice.active and awards==3 and options.achievements['2111'])
  begin(5,true)
  Campaign.checkAchievements()
  available={} -- the card was taken by hand while the choice was open
  click('Blue','flareGunPlayer2')
  assert(not attrs.flareGunChoice.active and awards==3 and not options.flareGunPending)
  assert(chat[#chat]=="Put Flare Gun on top of either player's deck.")
  -- Hotseat can report the same name twice, and either seat can start.
  begin(5,true)
  available={flare}
  Hotseat.campaignTurns,Player.Green.steam_name=true,'Alex'
  seatedPlayerColors={'Green','Blue','Red'}
  Campaign.startGuide(false)
  Campaign.checkAchievements()
  assert(attrs.flareGunPlayer1.text=='Alex (Green)' and attrs.flareGunPlayer2.text=='Alex (Blue)')
  click('Blue','flareGunPlayer1')
  assert(recipient=='Green' and awards==4 and not attrs.flareGunChoice.active)
  Hotseat.campaignTurns,Player.Green.steam_name=false,'Sam'

  -- Drive actual market purchases through the guide, the placement callback,
  -- the one-second delay and the same recipient buttons as Flare Gun.
  do
"""+part('function Campaign.recordItemPurchase(', '-- i goes from 1 to 6')+"""
   local originalGet,originalTime,actor,loaded=getObjectFromGUID,Wait.time,Hotseat.actor,doneLoading
   local placed,timer,timeout,kind
   local market=piece('Journal',0,0)
   market.getGMNotes=function()return {type=kind,cost=3} end
   market.getGUID=function()return 'market' end
   doneLoading,tableY=true,1
   Hotseat.actor=function(c)return c end
   function drawCardFromPosition()return market end
   function getObjectFromGUID()
    return {getQuantity=function()return 3 end,takeObject=function()end,getPosition=function()return {0,2,0} end}
   end
   function trashObject()end
   Wait.time=function(fn,seconds)
    if seconds==1 then assert(not timer) timer=fn
    elseif seconds==4 then timeout=fn
    else fn() end
   end
   DeckLib={placeOrMergeIntoDeck=function(card,p,r,below,shuffle,interrupt,onPlaced)
    assert(card==market and not timer)
    if kind=='Item' then assert(p.owner=='Blue' and below) else assert(not below) end
    placed=onPlaced
   end}
   local savedMarkers=markers
   markers={}
   PLAYER_VARS.Blue.resourceBags={c='coins',s='compasses'}
   local function complete(coop,cardType,take)
    begin(5,coop)
    options.marketCount,options.playerBoards=coop and 11 or 5,{}
    placed,timer,timeout,kind=nil,nil,nil,cardType
    local prior=#chat
    buyFromMarket('Blue',{},not take,6)
    Campaign.checkAchievements()
    assert(options.marketCount==(coop and 12 or 6) and options.achievements['2120'])
    assert(not timer and not attrs.loupeChoice.active)
    if take then
     assert(not placed and not options.loupeDelivery and #chat==prior+1)
     assert(chat[#chat]:find("Big Spender earned! Put Jeweler's Loupe on top of ",1,true))
    else
     assert(#chat==prior and placed and options.loupeDelivery)
     placed()
     assert(timer and #chat==prior and not attrs.loupeChoice.active)
    end
   end
   complete(false,'Item')
   assert(awards==4)
   timer()
   timer()
   timeout()
   Campaign.checkAchievements()
   assert(awards==5 and recipient=='Blue' and top==loupe and not options.loupeDelivery)
   assert(chat[#chat]=="Big Spender earned! Jeweler's Loupe is on top of your deck.")
   complete(false,'Artifact')
   -- Reload between purchase and delivery, after the original timer is lost.
   timer=nil
   Campaign.startGuide(false)
   timer()
   assert(awards==6 and recipient=='Blue' and top==loupe)
   complete(false,'Item')
   adjustPurchaseCount(Player.Blue,nil,'guideBlueRow1Less')
   timer()
   assert(awards==6 and not options.loupeDelivery and options.marketCount==5)
   complete(false,'Item')
   loupe.held_by_color='Blue'
   timer()
   loupe.held_by_color=nil
   assert(awards==6 and chat[#chat]=="Big Spender earned! Put Jeweler's Loupe on top of your deck.")
   for _,coop in ipairs({false,true}) do complete(coop,'Item',true) end

   complete(true,'Item')
   timer()
   assert(awards==6 and chat[#chat]=="Big Spender earned! Choose who gets Jeweler's Loupe.")
   assert(options.loupePending and attrs.loupeChoice.active and attrs.loupeChoice.visibility=='Blue|Green')
   assert(attrs.loupeTitle.text=="Who gets Jeweler's Loupe?" and attrs.loupePlayer2.text=='Sam')
   Campaign.earnedNow(2,Campaign.flareGunPosition())
   attrs.loupeChoice.active=false
   Campaign.startGuide(false)
   assert(attrs.flareGunChoice.active and attrs.loupeChoice.active)
   assert(attrs.flareGunChoice.offsetXY~=attrs.loupeChoice.offsetXY)
   click('Red','loupePlayer1')
   click('Blue','loupePlayer2')
   click('Green','loupePlayer1')
   assert(awards==7 and recipient=='Green' and top==loupe and not options.loupePending)
   assert(chat[#chat]=="Jeweler's Loupe is on top of Sam's deck.")
   assert(attrs.flareGunChoice.active and not attrs.loupeChoice.active)
   click('Green','flareGunPlayer1')
   assert(awards==8 and recipient=='Blue' and top==flare)
   complete(true,'Artifact')
   timer()
   click('Green','loupePlayer1')
   assert(awards==9 and recipient=='Blue' and top==loupe)
   complete(true,'Item')
   timer()
   Campaign.setAchievement(1,false)
   click('Green','loupePlayer2')
   assert(awards==9 and not attrs.loupeChoice.active and not options.loupePending)
   -- An item that never settles gets a single manual fallback. Late callbacks
   -- must not move the Loupe or present a second choice.
   begin(5,false)
   options.marketCount,options.playerBoards=5,{}
   timer,timeout,kind=nil,nil,'Item'
   buyFromMarket('Blue',{},true,6)
   local prior=#chat
   timeout()
   placed()
   timer()
   assert(awards==9 and #chat==prior+1 and not options.loupeDelivery)
   assert(chat[#chat]=="Big Spender earned! Put Jeweler's Loupe on top of your deck.")
   markers=savedMarkers
   getObjectFromGUID,Wait.time,Hotseat.actor,doneLoading=originalGet,originalTime,actor,loaded
   print('Big Spender delayed Buy, Take, co-op choices, concurrent rewards, corrections and reload passed')
  end
  SearchLib.atPosition,PlayermatApi.getZonePosition,JSON,facedown=find,zone,decode,down
 end
 begin(5,false)
 Campaign.checkAchievements()
 assert(options.achievements['2111'])
 assert(chat[#chat]:find('Ambush the Convoy earned! Put Flare Gun',1,true)==1)
 print('Ambush the Convoy solo placement, co-op deck choice, reload, manual overrides and duplicate clicks passed')
 begin(6,false)
 groups.campaign={piece('Doctor Havran',10,-5)}
 groups.research={piece('Blue Journal',17,-5)}
 options.discoveredSites={['1:1']=true,['1:5']=true,['2:1']=true}
 zones.B=pile('guardian',9)
 local savedTimer=Wait.time
 Wait.time=function(_,delay)assert(delay==1)end
 Campaign.checkAchievements()
 Wait.time=savedTimer
 assert(options.achievements['2114'] and options.achievements['2212'] and options.achievements['2205'])
 groups.idol={piece('',10,-5),piece('',18,-15)}
 assert(Campaign.goalMet({{color='Blue',templeOrder=9}},1))
 options.chapterMode='Arnakologist'
 assert(not Campaign.goalMet({{color='Blue',templeOrder=9}},1))
 options,seatedPlayerColors,Campaign.journal=original,oldSeats,nil
 chat={}
 print('Live team achievements, transient play areas, rescue timing and convoy markers passed')
 print('All six chapter results, half points, losses, finale bonuses and shared achievements passed')
end
round=4 manualSeats=nil
do
 -- Follow an actual rescue through confirmation, code loading and the next setup.
 local lookup=getObjectsWithTag
 local pos=Vector(40,2,6)
 assistantSlots.Blue={{pos=pos}}
 getObjectsWithTag=function(tag)
  if tag~='assistant' then return lookup(tag) end
  return {{type='Card',getGUID=function()return 'b22096' end,
    getPosition=function()return pos end,isSmoothMoving=function()return false end}}
 end
 Campaign.finish()
 assistantSlots.Blue=nil
 getObjectsWithTag=lookup
end
assert(attrs.journalButton.active and not attrs.historyPanel.active and not attrs.storyMap.active)
showCampaignHistory()
assert(#chat==0 and attrs.historyPanel.active and not attrs.campaignCodeFrame.active and attrs.generateCode.active and not attrs.loadCode.active)
assert(not attrs.historyPaper.active and attrs.historyPanel.width==366 and attrs.storyMap.offsetXY=='0 0' and not attrs.storyMap.active)
assert(attrs.earned2118.offsetXY=='10 -34' and attrs.historyContent.height==attrs.historyPanel.height)
assert(Campaign.journal.pastPlots=='13, 21' and Campaign.journal.newPlots=='')
assert(checkToggle('earned2118') and not checkToggle('earned2112'))
assert(attrs.earned2118Idol.color=='#FFFFFF' and attrs.earned2112Idol.color=='#00000040')
Time.time=Time.time+0.5
markChapterBox(nil,nil,'check_2_1')
markChapterBox(nil,nil,'check_2_4')
markChapterBox(nil,nil,'check_1_1')
editChapterScore(nil,'-3.5','sheetScore1')
editChapterScore(nil,'0','sheetScore2')
assert(attrs.tick_2_1.active and attrs.tick_2_4.active and attrs.sheetTotal.text=='-3.5')
clickSetupIdol(nil,nil,'earned2112Hit')
assert(checkToggle('rescue3'))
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
assert(data.sheet[2].checks==11 and data.unlocked['2108'])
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
assert(attrs.chapterCodeFrame.offsetXY=='-20 82' and attrs.chapterCodeFrame.width==578)
assert(attrs.manualContinueBlue.text=='Start')
local function checkLoadingCode(click,button,backdrop)
 local frames,nextFrame=Wait.frames
 Wait.frames=function(fn) assert(not nextFrame) nextFrame=fn end
 click()
 click()
 assert(nextFrame and button.text=='Loading...' and backdrop.active)
 assert(attrs.openStoryMap.text=='Story Paths' and attrs.manualContinueGreen.text~='Loading...')
 Wait.frames=frames
 local history,restore=SetupParts.withHistory
 SetupParts.withHistory=function(done) restore=done end
 nextFrame()
 SetupParts.withHistory=history
 if restore then
  assert(button.text=='Loading...' and backdrop.active and setupInProgress)
  assert(button==attrs.loadCode and attrs.historyPanel.active or button==attrs.manualContinueBlue and attrs.continueMenu.active)
  restore()
 end
 assert(button.text~='Loading...' and not backdrop.active and not SetupParts.pendingPreview)
end
local before=#messages
editCampaignCode(nil,code..'Q','chapterCode')
assert(#messages==before and attrs.manualContinueBlue.text=='Load Code' and attrs.manualContinueGreen.text=='Load Code')
checkLoadingCode(function() menuStart(Player.Blue,'4') end,attrs.manualContinueBlue,attrs.previewBackdrop)
assert(attrs.manualContinueBlue.text=='Load Code')
assert(not attrs.historyPanel.active and #messages==before+1 and messages[#messages]:match('Invalid code'))
assert(options.chapter==1 and Player.Blue.steam_name=='Sam' and Campaign.code==code..'Q')
editCampaignCode(nil,' ','chapterCode')
assert(attrs.manualContinueGreen.text=='Start')
editCampaignCode(nil,code,'chapterCode')
checkLoadingCode(function() menuStart(Player.Blue,'4') end,attrs.manualContinueBlue,attrs.previewBackdrop)
assert(attrs.historyPanel.active and attrs.campaignCode.text=='' and attrs.chapterCode.text=='' and Campaign.code=='')
assert(attrs.manualContinueBlue.text=='Start' and attrs.manualContinueGreen.text=='Start')
assert(not attrs.chapterCodeFrame.active and attrs.historyButton.active)
local function checkReview(review)
 for _,id in ipairs({'codeTitle','campaignCodeFrame','codeHint','loadCode'}) do
  assert(attrs[id].active==not review,id)
 end
 assert(attrs.openStoryMap.active and attrs.openStoryMap.text=='Story Paths' and attrs.storyProgress.active)
 assert((attrs.openStoryMap.offsetXY==attrs.loadCode.offsetXY)==review)
end
checkReview(true)
toggleStoryMap()
assert(attrs.storyMap.active)
toggleStoryMap()
assert(attrs.historyContent.active)
checkReview(true)
assert(not attrs.pastPlotsHint.active and not attrs.newPlotsHint.active)
assert(attrs.pastPlots.text=='13, 21' and attrs.newPlots.text=='36, 18' and checkToggle('rescue3'))
assert(checkToggle('earned2118') and checkToggle('earned2112') and not attrs.loadCode.interactable)
campaignCodeDone()
assert(not attrs.historyPanel.active and not setupInProgress)
showCampaignHistory()
checkReview(false)
assert(not attrs.loadCode.interactable and attrs.campaignCode.text=='' and checkToggle('rescue3'))
campaignCodeDone()
print('Menu order, inline Load Code, error handling and editable review passed')
assert(options.chapter==3 and options.chapterMode=='Student' and Player.Blue.steam_name=='Alex' and Player.Green.steam_name=='Sam')
assert(boards.Blue.getStateId()==11 and boards.Green.getStateId()==11)
assert(selectedLeader('Blue')=='Prospector' and selectedLeader('Green')=='Falconer')
assert(manualLeaders.Blue==9 and manualLeaders.Green==2)
assert(Campaign.readHistory(3) and options.unlocked['2112'] and options.unlocked['2213'] and options.unlocked['2102'] and options.plotCards[1]=='2121' and options.plotCards[2]=='2211')
assert(options.plotSeat=='Green' and options.rescued[1]=='b22096')
-- The order of these portraits also determines the rescue bits in existing codes.
for i,portrait in ipairs({{'51ad0d','Cartographer'}, {'edfd74','Tough Guy'}, {'b22096','Rich Captain'}, {'8e4638','Safari Lady'}}) do
 assert(Campaign.rescued[i][1]==portrait[1] and attrs['rescue'..i..'Label'].text==portrait[2])
end
assert(checkToggle('rescue3'))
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
     checkReview(false)
     editCampaignCode(nil,saved,'campaignCode')
     assert(attrs.loadCode.interactable and attrs.manualContinueBlue.text=='Start')
     loadCampaignCode()
    end
    assert(attrs.historyPanel.active==(n>1) and options.chapter==n and options.chapterMode==mode)
    if n>1 then
     checkReview(true)
     local count=0
     for _ in pairs(Campaign.completedPaths(payload.storyMarks)) do count=count+1 end
     assert(attrs.storyProgress.text==count..' of 8 story paths complete')
    end
    assert(attrs.manualContinueBlue.text=='Start')
    campaignCodeDone()
    assert(not attrs.historyPanel.active and options.chapter==n and options.chapterMode==mode)
    assert(Player.Blue.seated and not Player.Yellow.seated and options.plotSeat==nil)
    if n==6 then
     Campaign.configure()
     for i=1,8 do assert(options.chapterPaths[i]==Campaign.completedPaths(payload.storyMarks)[i]) end
    end
   end
  end
 end
end
print('All 36 chapter, difficulty and player combinations passed')
-- The same co-op code on a shared Hotseat computer must keep native seats.
do
 local originalBlue,originalGreen=Player.Blue.changeColor,Player.Green.changeColor
 local function unexpectedMove() error('Hotseat restore changed a player color') end
 Player.Blue.changeColor,Player.Green.changeColor=unexpectedMove,unexpectedMove
 Player.Blue.steam_id,Player.Green.steam_id='shared','shared'
 Player.Blue.steam_name,Player.Green.steam_name='Sam','Alex'
 showCampaignHistory()
 editCampaignCode(nil,code,'campaignCode')
 checkLoadingCode(loadCampaignCode,attrs.loadCode,attrs.historyBackdrop)
 assert(options.chapter==3 and options.plotSeat=='Blue')
 assert(manualLeaders.Blue==2 and manualLeaders.Green==9)
 assert(Player.Blue.steam_name=='Sam' and Player.Green.steam_name=='Alex')
 campaignCodeDone()
 Player.Blue.steam_name,Player.Green.steam_name='Alex','Sam'
 Player.Blue.steam_id,Player.Green.steam_id=nil,nil
 Player.Blue.changeColor,Player.Green.changeColor=originalBlue,originalGreen
end
-- A legacy code with one achievement and a -8 loss still loads. Keep both saved values.
do
 local prior=#chat
 Player.Green.seated=false
 showCampaignHistory()
 editCampaignCode(nil,'bad!','campaignCode')
 checkLoadingCode(loadCampaignCode,attrs.loadCode,attrs.historyBackdrop)
 assert(attrs.historyPanel.active and attrs.historyContent.active and Campaign.code=='bad!' and attrs.loadCode.interactable)
 editCampaignCode(nil,'48_3WsjCo9lGOwl8l','campaignCode')
 checkLoadingCode(loadCampaignCode,attrs.loadCode,attrs.historyBackdrop)
 campaignCodeDone()
 assert(options.chapter==4 and Campaign.readHistory(4))
 assert(options.sheet[3].score=='-8' and options.sheet[3].checks==2)
 assert(attrs.sheetScore3.text=='-8' and #chat==prior)
 local fixed=Campaign.decode('48_3WsjCo9lGOwl8l')
 fixed.sheet=options.sheet
 local nextSheet=Campaign.decode(Campaign.encode(fixed)).sheet
 assert(nextSheet[3].score=='-8' and nextSheet[3].checks==2)
 print('Passed legacy campaign loss preservation and code round trip')
 assert(Campaign.hasLossPenalty(4) and not Campaign.hasLossPenalty(3))
 savedChapterFourSheet=options.sheet
 Player.Green.seated=true
end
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
do
 local previous=options
 for n=2,6 do
  for _,bits in ipairs({0,1,14,15}) do
   local input=Campaign.decode('24_8TI047BU')
   input.chapter=n
   input.sheet={[n-1]={score='-10',checks=bits}}
   options=Campaign.decode(Campaign.encode(input))
   assert(Campaign.hasLossPenalty(n)==(bits%2==0))
   assert(not Campaign.hasLossPenalty(n-1))
  end
 end
 options=previous
end
print('Accepted losses and wins at -10 survived campaign code round trips')
options.campaign=false
showManualChoices()
for _,color in ipairs({'Blue','Green'}) do
 local choices=pickers['manualChoice'..color].children
 assert(choices[#choices-1].value=='Base' and choices[#choices].value=='Random')
end
assert(attrs.continueMenuTitle.text=='Choose your leader' and not attrs.historyButton.active and not attrs.chapterCodeFrame.active)
assert(not attrs.chapterModeFrame.active and not attrs.chapterChoiceFrame.active and attrs.manualRowBlue.offsetXY=='0 -97' and attrs.manualRowGreen.offsetXY=='0 -155')
options.campaign=true
Player.Green.seated=false
showManualChoices()
assert(attrs.chapterChoiceFrame.offsetXY=='20 -96' and attrs.chapterModeFrame.offsetXY=='416 -96')
showCampaignHistory()
editCampaignCode(nil,'24_8TI047BU','campaignCode')
loadCampaignCode()
assert(not attrs.earned2110.active and not attrs.soloGuardianHint)
assert(attrs.historyPanel.active and options.chapter==2 and checkToggle('earned2118') and checkToggle('earned2113'))
assert(attrs.circle_h4.active and attrs.circle_f1.active and not attrs.circle_h5.active)
assert(attrs.sheetStars1.text=='16' and attrs.newPlots.text=='16' and not attrs.newPlotsHint.active)
markStoryPath(nil,nil,'pathMark_h4')
assert(attrs.sheetStars1.text=='' and attrs.newPlots.text=='' and attrs.newPlotsHint.active)
markStoryPath(nil,nil,'plotMark_h4')
assert(attrs.sheetStars1.text=='')
Time.time=Time.time+0.5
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
print('Standard picker, solo custom settings, Done and Start with edited rewards passed')
-- Use the same seat resolution step as Start, before the market reserves starting cards.
TEST_VARS={defineSeated=false}
options.leaders="choose"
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
-- Standard four-player picker. Random is resolved after reserving every named pick.
options.campaign=false
Player.Red.seated,Player.Yellow.seated=true,true
showManualChoices()
pick('Green','Random')
pick('Blue','Baroness')
pick('Red','Mystic')
pick('Yellow','Mechanic')
assert(selectedLeader('Green')=='Random' and attrs.manualGreenRandom.active)
assert(not attrs.manualGreenBoard.active and not attrs.manualGreenStarters.active)
for _,entry in ipairs(pickers.manualChoiceGreen.children) do
 assert(entry.value~='Baroness' and entry.value~='Mystic' and entry.value~='Mechanic')
end
for i=1,50 do
 resolve()
 assert(boards.Blue.getStateId()==3 and boards.Red.getStateId()==6 and boards.Yellow.getStateId()==8)
 local state=boards.Green.getStateId()
 assert(state>=1 and state<=10 and state~=3 and state~=6 and state~=8)
end
pick('Blue','Random')
pick('Green','Base')
assert(selectedLeader('Green')=='Base' and attrs.manualGreenBoard.active and not attrs.manualGreenRandom.active)
resolve()
assert(boards.Green.getStateId()==11 and boards.Blue.getStateId()~=11)
-- The smallest enabled expansion leaves exactly four eligible non-Base leaders.
options.components={expeditionLeaders=false,missingExpedition=true}
for _,color in ipairs(COLOR_LIST) do pick(color,'Random') end
for i=1,50 do
 resolve()
 local used={}
 for _,color in ipairs(COLOR_LIST) do
  local state=boards[color].getStateId()
  assert(state>=7 and state<=10 and not used[state])
  used[state]=true
 end
end
-- Even a stale picker with fewer eligible leaders must never substitute Base.
options.components.missingExpedition=false
local original={}
for _,color in ipairs(COLOR_LIST) do original[color]=boards[color].getStateId() end
assert(not SetupParts.applyManualLeaders(COLOR_LIST))
assert(messages[#messages]:find('Not enough leaders'))
for _,color in ipairs(COLOR_LIST) do assert(boards[color].getStateId()==original[color]) end
print('Passed mixed and all-random standard leader choices with expansion filtering')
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
local count,locked,alignedChapter2=0,{},false
faceup='up'
function campaignTake(stack,p,rot,id)
 if id=='5f46af' or id=='78827c' then
  assert(id=='5f46af' and rot==faceup and p.x==19.982 and p.y==1.52 and p.z==-14.622)
  return {setLock=function(value) locked[id]=value end, setPosition=function(pos)
   assert(locked[id] and pos.x==19.982 and pos.y==1.52 and pos.z==-14.622)
   alignedChapter2=true
  end}
 elseif stack==market then
  count=count+1
  assert(p.x==count and p.y==1 and p.z==count+(count<=8 and 0.95 or 0))
 end
end
function campaignCard()return {setPosition=empty,setRotation=empty,setLock=empty,addTag=empty} end
wait=empty
watchEncounterReward=empty
"""+part('function Campaign.owlIdolPosition()', '-- Store evidence in options')+part('local function campaignTile(','local function campaignFigure')+"""
for _,mode in ipairs({'Normal','Arnakologist'}) do
 options.chapterMode=mode
 count,locked['5f46af'],alignedChapter2=0,false,false
 assert(Campaign.sites({getQuantity=function()return 4 end,setRotation=empty,setPosition=empty}) and count==12)
 assert(locked['5f46af'] and alignedChapter2)
end
print('Chapter 2 supply positions and locked research overlay passed')
"""+part('function getLocalIdolSlotPositions(', 'function getGlobalPosForIdolSlot(')+part('function Campaign.chapter()', 'function setupCampaignMisc()')+"""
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
local fearTiles=0
-- Blue Baroness mat faces 180 degrees. The largest local x is leftmost.
PlayermatApi.getPlayermats=function(color)
 assert(color=='Blue')
 return {
  getSnapPoints=function()return {
   {tags={'idol'},position=Vector(0.255,0,0)},
   {tags={'idol'},position=Vector(1.524,0,0)},
   {tags={'idol'},position=Vector(1.126,0,0)},
   {tags={'idol'},position=Vector(0.655,0,0)}
  }end,
  positionToWorld=function(p)return Vector(51-p.x,1,0)end
 }
end
function campaignFear(p,rot)
 assert(p.x==51-1.524 and rot==faceup)
 fearTiles=fearTiles+1
end
faceup,facedown='up','down'
for _,players in ipairs({{'Blue','Red'},{'Blue','Green','Red'}}) do
 seatedPlayerColors=players
 options.sheet=#players==2 and savedChapterFourSheet or nil
 fearTiles=0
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
 local tilePlaced,tideLocked,glasses,journals=false,false,{},{}
 function getResearchToken(kind,color)
  if color=='Red' then assert(kind=='magnifying') return {setPosition=empty} end
  if kind=='journal' then return {setPosition=function(p) journals[color]=p end} end
  local glass={pos=Vector(color=='Blue' and 18.37 or 15.23,1.73,-27.1)}
  glasses[color]=glass
  glass.getPosition=function()return glass.pos end
  glass.setPosition=function(p)glass.pos=p end
  glass.setLock=function(v)
   assert(v~=tilePlaced)
   if not v then assert(tideLocked, 'Tide must be locked before releasing the glass') end
   glass.locked=v
  end
  return glass
 end
 locked['78827c']=false
 local aligned=false
 function getObjectFromGUID(id)
  if id=='blocking' then return blockers end
  return {getPosition=function()return {setAt=function()return Vector(0,2,0) end} end}
 end
 function campaignTake(stack,p,rot,id)
  if stack==decks.guardians then
   assert(rot==facedown and id==nil)
   guardians[p.x]=p.y
  end
  if id=='78827c' then
   assert(rot==faceup and p.x==19.962 and p.y==1.529 and p.z==-6.333)
   return {setLock=function(v) locked[id]=v end, setPosition=function(pos)
    assert(locked[id] and pos.x==19.962 and pos.y==1.529 and pos.z==-6.333)
    aligned=true
   end}
  end
  if id=='3d25c6' then
   for i=1,#players-1 do
    local g=glasses[players[i]]
    assert(g.locked and g.pos.y>p.y and journals[players[i]].z>p.z)
    assert(g.pos.z==p.z)
   end
   assert(rot==facedown)
   tilePlaced=true
   return {setLock=function(v) tideLocked=v end}
  end
  if stack==blockers then
   markers=markers+1
   assert(p.x==7 and p.z==waveZ[markers])
   return {setName=empty,removeTag=empty,setLock=function(v)assert(v==false)end}
  end
 end
 assert(Campaign.chapter() and markers==5 and locked['78827c'] and aligned and tilePlaced and tideLocked)
 assert(fearTiles==(#players==2 and 1 or 0))
 assert(sites[6]=='cssv' and sites[7]=='ctt')
 if #players==2 then
  assert(glasses.Blue.pos.x==13)
 else
  assert(math.abs(glasses.Blue.pos.x-14.57)<0.001)
  assert(math.abs(glasses.Green.pos.x-11.43)<0.001)
 end
 for _,glass in pairs(glasses) do assert(glass.locked==false) end
end
print('Chapter 4 loss code, Baroness leftmost Fear tile, five wave markers and research overlay passed')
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
local Physics={cast=function()return {} end}
function getAvailableArcheologist()
 if available then return {
  setVelocity=noop,setAngularVelocity=noop,setRotationSmooth=noop,
  getBoundsNormalized=function()return {size={y=2.088},offset={y=0}} end,
  setPositionSmooth=function(p) assert(p.y>2.57) moves=moves+1 end
 } end
end
printToAll=noop
function broadcastToAll(msg)
 assert(msg:find('Left%-click Take / Buy'))
 notices=notices+1
end
local reward
function deliverRewards(_,_,r) grants=grants+1 reward=r end
facedown=Vector(0,180,180)
"""+titles+part('function Campaign.putOnDeck','-- Chapter 2 begins')+part('function Campaign.planeAt','function getSitePawns')+part('function BoardSpaces.campsFlooded()', 'function BoardSpaces.refresh()')+part('function getBoardFuncName','function addSiteButton')+part('  -- camp site buttons','  -- lvl 1 site buttons')+"""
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
  setLock=noop,setRotation=function(r)assert(r==facedown)end,
  isDestroyed=function()return false end,isSmoothMoving=function()return false end,
  setPositionSmooth=function(p,collide)assert(collide==false and p.y>1.6) awards=awards+1 end}
 Wait={condition=function(done,ready) assert(ready()) done() end}
 local decked=false
 local deck={isDestroyed=function()return false end,getBounds=function()return {center={y=2},size={y=1}} end,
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
round=1
facedown='down'
tableY=1
Hotseat={actor=function(c)return c end}
JSON={decode=function(data)return data end}
local logs,quantity,md,tag,owner,stack,awards
local finishMove,deliver,settled,moving,merged
local soda={isDestroyed=function()return false end,addTag=function(t)tag=t end,removeTag=function(t)assert(t==tag) tag=nil end,
 setRotation=function(r)assert(r==facedown)end,
 setLock=noop,isSmoothMoving=function()return moving end,
 setPositionSmooth=function(pos,collide)assert(collide==false) moving=true awards=awards+1 end}
local function reward(i,x,z)assert(i==4) return soda end
function getObjectsWithTag(t) return t==tag and {soda} or {} end
function broadcastToAll(msg)
 if msg:find('Customer of the Year',1,true) or msg:find('Big Spender',1,true) then logs[#logs+1]=msg end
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
local item={type='Card',getName=function()return md.id=='1117' and 'Army Belt' or 'Test' end,getGMNotes=function()return md end}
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
"""+titles+part('function Campaign.putOnDeck','-- Chapter 2 begins')+part('function Campaign.loupePosition()', 'function Campaign.flareGunPosition()')+part('function getMetaData(card)','-- i goes from 1 to 6')+part('function isSeated(playerColor)','function listToText')+"""
local function buy(c,cost,kind,paid,id)
 md={type=kind or 'Item',cost=cost,id=id}
 settled,merged=false,false
 local prior=awards
 buyFromMarket(c,{},paid~=false)
 assert(awards==prior and not deliver)
 if finishMove then
  finishMove()
  finishMove=nil
  assert(awards==prior)
  settled=true
  if deliver then
   deliver()
   deliver=nil
   assert(moving and finishMove and stack~='topped' and Campaign.incoming[c]==1)
   finishMove()
   assert(Campaign.incoming[c]==0)
   finishMove=nil
  end
 end
end
for _,coop in ipairs({false,true}) do
 options={campaign=true,chapter=1,playerBoards={}}
 seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
 logs,quantity,owner,stack,awards={},0,nil,coop,0
"""+part('    options.itemCoins = 0','    campaignCard(Campaign.rewards[n][5]')+"""
 buy('Blue',3) -- rejected
 quantity=100
 options.achievements={['2106']=true}
 options.itemCoins=coop and 14 or 7
 buy('Blue',2)
 assert(awards==0 and #logs==0 and tag)
 options.achievements=nil
 options.itemCoins=0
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
 assert(#logs==count and awards==1 and options.achievements['2106'])
 options.chapter=5
 local target,displayed,earned=coop and 12 or 6,0,0
 logs={}
 Campaign.showProgress=function(i) assert(i==1) displayed=options.marketCount end
 local onPlaced=false
 Campaign.earnedNow=function(i,pos)
  assert(i==1 and options.marketCount==target and pos[1]==-26 and pos[3]==21)
  earned=earned+1
  Campaign.trackAchievement('2120')
  return function()
   assert(not moving and merged and not onPlaced)
   onPlaced=true
  end
 end
 buy('Red',3)
 buy('Blue',2)
 -- Two failed purchases followed by a successful 4-coin Army Belt.
 for coins=2,4 do
  quantity=coins
  buy('Blue',4,'Item',true,'1117')
  if coins<4 then assert(displayed==0 and #logs==0 and not options.marketCount) end
 end
 assert(quantity==0 and options.marketCount==1 and displayed==1 and #logs==1)
 assert(logs[1]:find('Big Spender: 1/'..target..' cards.',1,true))
 for i=2,target-1 do
  buy('Blue',3,'Artifact',false)
  assert(displayed==i and #logs==i and logs[i]:find('takes Test',1,true))
 end
 assert(not options.achievements['2120'] and earned==0)
 quantity=10
 buy(coop and 'Green' or 'Blue',4)
 assert(options.achievements['2120'] and displayed==target and earned==1 and onPlaced)
 assert(logs[target]:find(target..'/'..target,1,true))
 buy('Blue',3)
 assert(options.marketCount==target and #logs==target and earned==1)
end
print('Chapter 1 Soda Pop payments, shared progress, buyer and delayed top placement passed')
print("Chapter 5 Army Belt purchase, immediate Big Spender progress, free Take and shared targets passed")
""")

# Count loose cards, stacks, and automatic exiles from the same physical pile.
lua.execute("""
Campaign={}
function Vector(x,y,z) return {x=x,y=y,z=z} end
function areaOwner() end
local pile,logs,dest={},0,nil
Wait.time=function(fn,delay) assert(delay==1) end
SearchLib={atPosition=function(p) assert(p.x==8 and p.z==38) return pile end}
DeckLib={placeOrMergeIntoDeck=function(o,p) dest=p end}
PlayermatApi={getZonePosition=function()return Vector(51,2,10) end}
function printToAll(message)
 assert(message:find('Find Your Courage',1,true)==1)
 if message:find('earned!',1,true) then assert(message:find('Improvised Weapon',1,true)) end
 logs=logs+1
end
function getCardBoardLocation() return 'reserve' end
function Campaign.showProgress()end
JSON={decode=function(s) return {id=s:sub(2),type=s=='{0000' and 'Fear' or 'Starter'} end}
"""+titles+part('function getVpValue(', 'function findPurpleSiteActionCard(')+part('function getMetaData(card)', '-- Chapter 1 shares')+part('function Campaign.weaponPosition()', '-- Chapter 2 begins')+part('local function weaponCards(', 'function returnToBottom(')+"""
local function card(id,x)
 return {type='Card',getGMNotes=function()return '{'..id end,getName=function()return '' end,
         getPosition=function()return Vector(x or 0,2,10)end,isSmoothMoving=function()return false end}
end
round=1
for _,humans in ipairs({1,2}) do
 seatedPlayerColors=humans==1 and {'Blue','Red'} or {'Blue','Green','Red'}
 options={campaign=true,chapter=3,playerBoards={Blue=1}}
 local stack={{gm_notes='{2104'},{gm_notes='{1111'},{gm_notes='{1024'}}
 pile={{type='Deck',getObjects=function()return stack end,getQuantity=function()return #stack end,isSmoothMoving=function()return false end},card('0000')}
 for i=1,humans*6-3 do table.insert(stack,{gm_notes='{0000'}) end
 assert(Campaign.checkWeapon() and options.weaponCount==humans*6-1)
 local before=logs
 Campaign.checkWeapon()
 assert(logs==before and not options.achievements)
 exile(card('0000'),'Blue')
 assert(dest.x==8 and dest.z==38)
 exile(card('1024'),'Blue')
 assert(dest.x==8)
 options.playerBoards.Blue=6
 exile(card('0000'),'Blue')
 assert(dest.x==51)
 exile(card('0000',51),'Blue')
 assert(dest.x==8)
 table.insert(stack,{gm_notes='{0000'})
 Campaign.checkWeapon()
 assert(options.weaponComplete and options.achievements['2104'] and options.weaponCount==6*humans)
 before=logs
 Campaign.checkWeapon()
 exile(card('0000'),'Blue')
 assert(dest.x==51 and logs==before)
 exile(card('0000',51),'Blue')
 assert(dest=='reserve')
 options.chapter=2
 options.weaponComplete=nil
 exile(card('0000'),'Blue')
 assert(dest.x==51)
 exile(card('0000',51),'Blue')
 assert(dest=='reserve')
end
print('Chapter 3 manual Fear stacks, auto exile, Hidden Fear, rituals and thresholds passed')

-- Exercise the Exile menu for all four standard seats and a shared hotseat.
local function allowed()return true end
local function audit()end
local function subject()return 'card' end
local active
local Hotseat={actor=function(c)return active or c end}
"""+part('function addExileMenu(object)', '-- TTS shares object menus')+"""
local function chooseExile(c,o)
 local select
 o.addContextMenuItem=function(label,fn)assert(label=='Exile') select=fn end
 o.getTags=function()return {}end
 addExileMenu(o)
 assert(select)
 select(c)
end
local seats={Blue=51,Red=-51,Green=52,Yellow=-52}
local angle
PlayermatApi.getZonePosition=function(c,k)
 assert(k=='Ritual' and seats[c])
 return Vector(seats[c],1.6,10)
end
DeckLib.placeOrMergeIntoDeck=function(o,p,r)dest,angle=p,r end
OTHER_EXILED_SPOT={pos='other'}
for seat,x in pairs(seats) do
 options={solo=false,campaign=false,playerBoards={[seat]=6}}
 for _,id in ipairs({'0000','1024'}) do
  chooseExile(seat,card(id))
  assert(dest.x==x and dest.z==10 and angle.y==90 and angle.z==0)
  chooseExile(seat,card(id,x))
  assert(dest==(id=='0000' and 'reserve' or 'other'))
 end
 chooseExile(seat,card('1013'))
 assert(dest=='other')
 exile(card('0000'))
 assert(dest=='reserve')
end
options={solo=true,campaign=false,playerBoards={Blue=6,Green=1,Red=6}}
chooseExile('Green',card('0000'))
assert(dest=='reserve')
chooseExile('Red',card('0000'))
assert(dest=='reserve')
active='Blue'
chooseExile('Green',card('0000'))
assert(dest.x==51)
local removed=false
exile({type='Tile',destruct=function()removed=true end},'Blue')
assert(removed)
print('Passed Mystic Fear exile through the menu, all seats, hotseat, ritual spending and automatic cleanup')
""")

# End-of-round and scoring entry points with the real Snake Temple coordinates.
LuaRuntime().execute("""
Campaign={checkAchievements=function()end,finish=function()end}
"""+part('function Campaign.lastRound()', '-- Keep the original control IDs')+"""

function Vector(x,y,z)
 if type(x)=='table' then x,y,z=x[1],x[2],x[3] end
 return {x=x,y=y,z=z}
end
RESEARCH_TRACK_DATA=(function()
"""+(Path(__file__).resolve().parents[1]/'src/ResearchTrackData.ttslua').read_text(encoding='utf8')+"""
end)()
local waves={-23.36,-19.26,-10.84,-6.02,2.38}
local rows={-23.36,-19.26,-15.03,-10.84,-6.02,-1.92,2.38,6}
local logs,moves,books,received={},{},{},{Blue=0,Green=0}
local supply,tiles,scored,previews=4,0,0,0
local function log(m) logs[#logs+1]=m end
printToAll,broadcastToAll=log,log
local function noop()end
local function no()return false end
wait,resolveFearFromGuardians,refillRowCoroutine,resetScoringButton=noop,noop,noop,noop
doneLoading,roundReady,tableY,facedown=true,true,1.5,'down'
function isSeated(c)return c=='Blue' or c=='Green' end
local glasses,kutils,held={Blue=8,Green=8},{8,8},nil
rows[0]=-27.3
function getPlayerName(c)return c end
local function token(row,name,hand)
 if row then return {isSmoothMoving=no,held_by_color=hand,getName=function()return name end,
     getPosition=function()return Vector(13,2,rows[row])end} end
end
function getResearchToken(kind,c)
 assert((kind=='journal' or kind=='magnifying') and c~='Red')
 if kind=='journal' then return token(books[c]) end
 return token(glasses[c],'Glass',held==c and c or nil)
end
function getObjectsWithTag(tag)
 assert(tag=='campaign')
 local figures={token(1,'Other')}
 for _,r in ipairs(kutils) do figures[#figures+1]=token(r,'Professor Kutil') end
 return figures
end
local passed,control,losses=true,{},0
function allPlayersPassed()return passed end
getRivalDrawStack,checkTentResets,findRivalButton=no,noop,noop
local MessageQueue={flushPending=noop}
Hotseat={syncTurnOrder=noop}
BUTTON_BLOCK_GUID='controls'
local tile={setLock=function(v) assert(v) end,setRotation=function(r) assert(r==facedown) end,
 setPositionSmooth=function(p,collide,fast) assert(collide==false and fast and p.x==13 and p.z==waves[round]) moves[#moves+1]=p.z end}
function getCardBoardLocation(kind)assert(kind=='Fear')return 'supply' end
local function piece()
 return {isSmoothMoving=no,isDestroyed=no,setPositionSmooth=function(p)
  local c=p[3]==8.5 and 'Blue' or 'Green'
  assert(p[1]==68 and (p[3]==8.5 or p[3]==-32.5))
  received[c]=received[c]+1
 end}
end
function drawCardFromPosition(pos)
 assert(pos=='supply')
 if supply>0 then supply=supply-1 return piece() end
end
BAG_GUIDS={fear='bag',blocking='waveBag'}
local function marker(x,z,name,held)
 return {getName=function()return name end,held_by_color=held,getPosition=function()return Vector(x,2,z)end}
end
local markers,returned={},0
for i,z in ipairs(waves) do markers[i]=marker(7,z,'Wave') end
function getObjects()
 local objects={marker(8.6,waves[round],'Wave'),marker(7,waves[round],'Wave','Blue'),marker(7,waves[round],'Other')}
 for i=#waves,1,-1 do if not markers[i].gone then table.insert(objects,markers[i]) end end
 return objects
end
local waveBag={putObject=function(obj)
 assert(obj==markers[round] and not obj.gone and moves[round]==waves[round])
 obj.gone=true
 returned=returned+1
end}
PLAYER_VARS={Blue={playAreaZoneGuid='Blue'},Green={playAreaZoneGuid='Green'}}
function getObjectFromGUID(id)
 if id=='controls' then return {editButton=function(b)control=b end,getButtons=function()return {} end} end
 if id=='3d25c6' then return tile end
 if id=='waveBag' then return waveBag end
 if id=='bag' then return {takeObject=function() tiles=tiles+1 return piece() end} end
 assert(isSeated(id))
 return {getPosition=function()return {51.5,2.4,id=='Blue' and 8.5 or -32.5}end}
end
function calculateScores(preview)
 if preview then previews=previews+1 return end
 if options.chapterLossRound then
  assert(roundReady and not setupInProgress and Campaign.lastRound()==round)
  losses=losses+1
  return
 end
 assert(moves[5] and received.Blue==7 and received.Green==1)
 scored=scored+1
end
UI={getAttribute=no,setAttribute=noop}
Wait={time=function(f) f()end}
buttonLabels={ready1='ready',ready2='again',confirm='confirm',busy='busy'}
function startLuaCoroutine(_,name) assert(_G[name]()==1) end
"""+part('  local function settled(obj)','  local function chambersFilled(needed)')+part(
 'Campaign.tideRows=', 'function Campaign.drawLossFear(')+part(
 'function getFearCard(playerColor)', '-- helper function to get the metadata')+part(
 'function Campaign.raiseTide()', '-- helper function to detect if a player has a faceup miners helmet')+part(
 'local function roundComplete()', 'function setupButtons()')+part(
 'refreshRoundControls = function()', '-- MARK: ROUNDS')+part(
 'function nextRoundButton(', '-- this attempts to find the first instance')+part(
 'local function rivalPawns()', 'function setupStartingResources()')+part(
 'function nextRoundCoroutine()', '  Hotseat.restoreTurnOrder()')+"""
 return 1
end
"""+part('function scoreAfterTideCoroutine()', 'function resetScoringButton(')+part(
 'function toggleScoreboardButton(', '-- MARK: EVENTS')+"""
options={campaign=true,chapter=4,researchTrack=2,solo=true}
seatedPlayerColors={'Blue','Green','Red'}
books.Blue,books.Green=3,4
for r=1,4 do
 round=r
 nextRoundCoroutine()
 setupInProgress=false
 assert(#moves==r and options.tideRound==r and returned==r)
 for i,marker in ipairs(markers) do assert((marker.gone==true)==(i<=r)) end
 assert(not table.concat(logs):find('Coastal flooding'), 'Flood announced during tide cleanup')
 if r==3 then assert(received.Blue==1 and received.Green==0) end
end
assert(received.Blue==3 and received.Green==1 and supply==0)
assert(table.concat(logs):find('Blue gains 2 Fear') and table.concat(logs):find('Green gains 1 Fear'))
round,books.Green=5,7
local b={label='ready'}
local zone={getButtons=function()return {b}end,editButton=function(a)b.label=a.label end}
toggleScoreboardButton(nil,'Blue')
calculateScoresButton(zone,'Blue')
assert(previews==1 and b.label=='confirm' and #moves==4 and tiles==0 and returned==4)
calculateScoresButton(zone,'Blue')
assert(scored==1 and tiles==4 and #moves==5 and returned==5)
-- Simulate a loaded save and another score count.
options={campaign=true,chapter=4,researchTrack=2,tideRound=options.tideRound}
b.label='confirm'
calculateScoresButton(zone,'Blue')
assert(scored==2 and #moves==5 and tiles==4 and returned==5)
seatedPlayerColors={'Blue','Red'}
options.tideRound=nil
round,books.Blue=3,2
nextRoundCoroutine()
assert(received.Blue==9 and tiles==6)
tile,books.Blue,round=nil,nil,4
markers[4].gone=false
nextRoundCoroutine()
assert(not markers[4].gone and returned==5)
assert(tiles==6 and table.concat(logs):find('manually') and table.concat(logs):find('by hand'))
local count=#logs
for _,o in ipairs({{campaign=false,chapter=4},{campaign=true,chapter=2}}) do
 options=o
 nextRoundCoroutine()
 assert(#logs==count and not options.tideRound)
end
print('Chapter 4 tide, one wave per rise, solo and co-op notebook Fear, supply fallback, final scoring and recount passed')

-- Never proceed to cleanup or Round III flooding on a loss or a paused rise.
resolveFearFromGuardians=function() error('continued after tide stop') end
refillRowCoroutine=function() error('changed the market after tide stop') end
Player={Blue={getHandObjects=function()return {} end},Green={getHandObjects=function()return {} end},
 Red={getHandObjects=function()return {} end}}
tile={setLock=noop,setRotation=noop,setPositionSmooth=function(p,collide,fast)
 assert(collide==false and fast and p.z==waves[round])
 moves[round]=p.z
end}
local function reset(r,blue,green,figures)
 options={campaign=true,chapter=4,researchTrack=2,solo=true}
 round,roundReady,setupInProgress,passed=r,true,false,true
 seatedPlayerColors=green and {'Blue','Green','Red'} or {'Blue','Red'}
 glasses,kutils,logs={Blue=blue,Green=green},figures,{}
 for i,m in ipairs(markers) do m.gone=i<r end
end
local function lose(who)
 local before,w=losses,returned
 if round==5 then b.label='confirm' calculateScoresButton(zone,'Blue')
 else nextRoundButton(nil,'Blue') end
 assert(options.chapterLossRound==round and losses==before+1 and returned==w+1)
 local joined=table.concat(logs)
 assert(joined:find('Chapter 4 lost (-10)',1,true) and joined:find('caught '..who,1,true) and tiles==6)
 assert(not joined:find('The tide rose',1,true))
 if round<5 then assert(control.click_function=='calculateScoresButton' and control.label==buttonLabels.ready2 and control.width>0) end
 nextRoundButton(nil,'Blue')
 assert(losses==before+1 and returned==w+1)
end
reset(1,0,nil,{4})
lose("Blue's magnifying glass")
reset(2,3,2,{4,4})
lose("Green's magnifying glass")
-- Even after reload, flipping a tent or moving the glass cannot resume the chapter.
passed,roundReady,glasses.Green=false,false,8
local before=losses
refreshRoundControls()
refreshRoundControls()
assert(losses==before+1 and roundReady and control.click_function=='calculateScoresButton')
reset(3,5,5,{5,4})
lose('Professor Kutil')
reset(4,6,nil,{4})
lose('Professor Kutil')
reset(1,1,nil,{4})
held='Blue'
local old=returned
nextRoundButton(nil,'Blue')
assert(not options.tideRound and roundReady and returned==old and table.concat(logs):find('Tide paused'))
assert(control.click_function=='nextRoundButton' and #logs==1)
held=nil
lose("Blue's magnifying glass")
reset(5,8,8,{8})
b.label='confirm'
calculateScoresButton(zone,'Blue')
assert(not options.tideRound and table.concat(logs):find('Tide paused'))
kutils={8,7}
lose('Professor Kutil')
reset(5,7,nil,{8})
lose("Blue's magnifying glass")
print('Chapter 4 solo and co-op tide defeat, start, ties, retries, reload and final rise passed')
""")

# Chapter 6 guardian reminders and the live Havran pile, including its last card.
LuaRuntime().execute("""
local vec={__add=function(a,b)return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)
 if type(x)=='table' then x,y,z=x[1],x[2],x[3] end
 return setmetatable({x=x,y=y,z=z},vec)
end
local function noop()end
local function still()return false end
local function guardian()return {type='Card',hasTag=function(t)return t=='guardian' end} end
local board={lvl1={},lvl2={},camp={{pos=Vector(10,1,0)}}}
for i=1,8 do table.insert(i<=5 and board.lvl1 or board.lvl2,{pos=Vector(i,1,0)}) end
local piles,tiles,guards,draws,removed,warnings,remaining,stack
local function place(p,rot)
 assert(p.y==1.05 and p.z==0.7 and rot==faceup and not guards[p.x])
 assert(not removed[round])
 guards[p.x]={guardian()}
 draws[#draws+1]=p.x
end
local function loose(x)
 local obj={type='Card',is_face_down=true,isSmoothMoving=still,getPosition=function()return Vector(x,2,-5)end}
 obj.setRotation=function(rot)obj.rotation=rot obj.is_face_down=false end
 obj.setPositionSmooth=function(p,collide,fast)assert(collide==false and fast) place(p,obj.rotation) remaining=remaining-1 end
 return obj
end
function getObjectsWithTag(t)return piles[t] or {} end
function getBoardData()return board end
function getMarketPos(i)return Vector(i,1.65,25)end
function campaignFear(p)
 local n=p.x-0.5
 assert(n==2 or n==3)
 local t={type='Tile',getName=function()return 'Fear'end}
 t.addTag=function(k)piles[k]={t}end
 t.destruct=function()assert(n==round and not removed[n])removed[n]=true end
 return t
end
function broadcastToAll()warnings=warnings+1 end
function wait()end
local glass={setPosition=function(p)assert(p==RESEARCH_TRACK_DATA[5].templePositions[1])end,
 setLock=function(v)assert(v)end}
function getResearchToken(kind,color)assert(kind=='magnifying' and color=='Red')return glass end
function getObjectFromGUID()return {setPosition=noop,putObject=noop}end
function campaignFigure()return {setColorTint=noop}end
function spawnObjectData(args)
 if args.data.pos.x~=16 then return {} end
 remaining=args.data.count
 stack={type='Deck',is_face_down=true,isSmoothMoving=still,getQuantity=function()return remaining end}
 stack.addTag=function(tag)piles[tag]={stack}end
 stack.takeObject=function(args)
  assert(remaining>=2 and args.smoothViaHelper)
  place(args.position,args.rotation)
  remaining=remaining-1
  if remaining==1 then
   piles.havranGuardians={}
   stack.remainder=loose(16)
   table.insert(piles.guardian,stack.remainder)
  end
  return guardian()
 end
 return stack
end
local function setupDeckPile(_,_,a,b,pos)return {pos=pos,count=b-a+1}end
local cards={}
for i=1,22 do cards[i]={} end
decks={guardians={getData=function()return {ContainedObjects=cards}end,getScale=noop,
 getPosition=function()return Vector(-20,1,0)end,getRotation=noop,destruct=noop}}
faceup,facedown='up','down'
DECK_ZONE_GUIDS,BAG_GUIDS={},{}
SITE_OFFSETS={guardian=Vector(0,0.05,0.7)}
RESEARCH_TRACK_DATA={[5]={templePositions={Vector(9,2,6)}}}
solo={acquiredStuffPositions={templeTileGold={-50,2,9}}}
Campaign={rewards={[6]={}},storyDecks=noop,sites=function()return true end}
BoardSpaces={drawSmooth=function(deck,p,rot)
 return deck.takeObject({position=p,rotation=rot,smoothViaHelper=true})
end}
campaignTile,campaignCard=noop,noop
SearchLib={
 atPosition=function(p,f)assert(f=='isSite')return tiles[p.x] or {}end,
 inArea=function(p)return guards[p.x] or {}end}
""" + part('local function moveSetupCardsToTrack(', '-- The campaign book omits') +
    part('function Campaign.gongPosition()', '-- Store evidence in options') +
    part('function Campaign.chapter()', '-- Chapter 4 counts up') +
    part('function Campaign.guarded(', 'function Campaign.putOnDeck(') +
    part('function Campaign.havranStack()', '-- helper function to detect if a player has') +
    'function advance()\n' + part('  round = round + 1', '  if options.campaign and options.chapter==2 and round==4') + """
end
local function site(i)
 tiles[i]={{type='Card',isSmoothMoving=still}}
end
for _,coop in ipairs({false,true}) do
 seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
 options={chapter=6,campaign=true,researchTrack=5,discoveredSites={['1:5']=true}}
 round=1
 piles,tiles,guards,draws,removed,warnings={guardian={loose(45)}},{},{},{},{},0
 assert(Campaign.chapter() and remaining==(coop and 18 or 9))
 assert(piles.guardianReminder2 and piles.guardianReminder3 and piles.havranGuardians[1]==stack)
 for _,i in ipairs({1,2,3,4,6,7,8,10})do site(i)end
 tiles[3][1].is_face_down=true
 tiles[4][1].held_by_color='Blue'
 guards[2]={guardian()}
 guards[7]={{type='Deck',hasTag=still,getObjects=function()return {{tags={'guardian'}}}end}}
 Campaign.repopulateSites()
 assert(#draws==0 and not removed[2])
 advance()
 assert(table.concat(draws,',')=='1,6,8' and removed[2] and not removed[3])
 guards[1]=nil
 Campaign.repopulateSites()
 assert(#draws==3)
 tiles[3][1].is_face_down=false
 if coop then remaining=2 else
  piles.havranGuardians={}
  table.insert(piles.guardian,loose(16))
  remaining=1
 end
 advance()
 assert(remaining==0 and removed[3] and draws[4]==1 and not guards[5])
 assert((coop and draws[5]==3 and warnings==0) or (not coop and #draws==4 and warnings==1))
 advance()
 assert(round==4 and not removed[4])
 options.chapter=5
 round=2
 Campaign.repopulateSites()
 assert(options.guardianRound==3)
end
print('Chapter 6 round II and III guardians, site checks, stack exhaustion and separate reminders passed')
""")
