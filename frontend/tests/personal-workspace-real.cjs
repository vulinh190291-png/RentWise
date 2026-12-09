// Runs only inside the fresh Compose journey, after its real synthetic account has logged in.
const assert = require('node:assert/strict');
const { randomBytes } = require('node:crypto');
const path = require('node:path');
const { mkdir } = require('node:fs/promises');

module.exports = async function personalJourney({page, base, accessToken, ok}) {
  const library = page.locator('.personal-library');
  const article = page.locator('.article-actions');
  const type = 'story/beijing';
  const publicStory = '/explore/stories/beijing';
  const living = 'room-to-breathe';
  const pair = {left:'beijing', right:'shanghai'};
  const swap = {left:pair.right, right:pair.left};
  // The browser runner, service containers and DB run on one host. Instants must survive
  // different JDBC/session time zones, not merely sort in the right order.
  function checkInstant(value, since) {
    const millis=Date.parse(value);
    assert.ok(Number.isFinite(millis) && millis >= since-2000 && millis <= Date.now()+2000,
      'personal record time outside its observed request window');
  }
  async function api(token, method, route, payload, expected = 200) {
    const res = await page.request.fetch(base+'/api/me/'+route, {
      method, data:payload, headers:token ? {Authorization:'Bearer '+token} : {},
    });
    assert.equal(res.status(),expected,method+' '+route.split('/')[0]);
    assert.match(res.headers()['cache-control'] || '', /no-store/);
    if (expected === 200) return (await res.json()).data;
  }
  const call = (...args) => api(accessToken,...args);
  const button = (scope, name) => scope.getByRole('button',{name,exact:true});
  async function action(method, route, click) {
    const [response] = await Promise.all([
      page.waitForResponse(res => new URL(res.url()).pathname === '/api/me/'+route
        && res.request().method() === method), click(),
    ]);
    assert.equal(response.status(),200,'browser '+method+' '+route.split('/')[0]);
    return (await response.json()).data;
  }
  async function shot(filename) {
    const dir = process.env.WORKSPACE_SCREENSHOTS;
    if (!dir) return;
    await mkdir(dir,{recursive:true});
    await page.evaluate(()=>document.fonts.ready);
    await library.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}));
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.screenshot({path:path.join(dir,filename),animations:'disabled'});
  }
  await api(null,'GET','favorites',undefined,401);
  await page.setViewportSize({width:1440,height:900});
  assert.equal((await call('GET','reading-preference')).enabled,false);
  await page.goto(base+publicStory);
  const startedFavorite=Date.now();
  await action('PUT','favorites/'+type,()=>button(article,'收藏本文').click());
  checkInstant((await call('GET','favorites')).items[0].updatedAt,startedFavorite);
  const repeats=await Promise.all(Array.from({length:4},()=>call('PUT','favorites/'+type)));
  assert.ok(repeats.every(x=>x.saved));
  assert.equal((await call('GET','favorites?type=story&page=0&size=1')).total,1);
  assert.equal((await call('GET','reading-history')).total,0);
  await page.goto(base+'/dashboard');
  await button(library,'我的收藏').click();
  await library.locator('a[href="'+publicStory+'"]').waitFor();
  await action('DELETE','favorites/'+type,()=>library.getByRole('button',{name:/^取消收藏/}).click());
  await Promise.all([call('PUT','favorites/'+type),call('PUT','favorites/'+type)]);
  assert.equal((await call('GET','favorites')).total,1);
  await Promise.all([call('DELETE','favorites/'+type),call('DELETE','favorites/'+type)]);
  assert.equal((await call('GET','favorites')).total,0);
  ok('private favorites: authenticated UI, concurrent saves, list and repeat removal');

  await button(library,'最近阅读').click();
  const preference=library.getByRole('checkbox',{name:'记录最近阅读'});
  await action('PUT','reading-preference',()=>preference.check());
  const visit=async (ref,route)=>action('PUT','reading-history/'+ref,()=>page.goto(base+route));
  const startedReading=Date.now();
  await visit(type,publicStory);
  const first=(await call('GET','reading-history')).items[0];
  checkInstant(first.updatedAt,startedReading);
  await visit('living/'+living,'/living/'+living);
  await visit(type,publicStory);
  const revisited=await call('GET','reading-history');
  assert.equal(revisited.total,2);
  assert.equal((await call('GET','reading-history?type=living')).total,1);
  assert.equal(revisited.items[0].contentId,'beijing');
  assert.ok(Date.parse(revisited.items[0].updatedAt)>Date.parse(first.updatedAt));
  await page.goto(base+'/dashboard');
  await button(library,'最近阅读').click();
  await library.locator('a[href="'+publicStory+'"]').waitFor();
  await action('PUT','reading-preference',()=>preference.uncheck());
  assert.equal((await call('PUT','reading-history/story/shanghai')).recorded,false);
  await call('DELETE','reading-history/living/'+living);
  assert.equal((await call('GET','reading-history')).total,1);
  ok('private reading: default off, opt in, revisit order, filter, delete and opt out');

  await page.goto(base+'/compare?left=beijing&right=shanghai');
  const startedPlan=Date.now();
  const stored=await action('POST','compare-plans',()=>button(page,'保存比较方案').click());
  checkInstant(stored.savedAt,startedPlan);
  assert.equal(stored.left,pair.left);
  assert.equal(stored.right,pair.right);
  await page.goto(base+'/compare?left=shanghai&right=beijing');
  const reversed=await action('POST','compare-plans',()=>button(page,'保存比较方案').click());
  assert.equal(reversed.id,stored.id);
  const concurrent=await Promise.all([call('POST','compare-plans',pair),call('POST','compare-plans',swap)]);
  assert.ok(concurrent.every(x=>x.id===stored.id&&x.left===pair.left&&x.right===pair.right));
  assert.equal((await call('GET','compare-plans')).total,1);
  const racePair=await Promise.all([call('POST','compare-plans',{left:'suzhou',right:'xiamen'}),
    call('POST','compare-plans',{left:'xiamen',right:'suzhou'})]);
  assert.deepEqual(racePair[0],racePair[1]);
  await Promise.all(racePair.map(item=>call('DELETE','compare-plans/'+item.id)));
  await page.goto(base+'/dashboard');
  await button(library,'城市比较方案').click();
  const openPlan=library.locator('a[href*="/compare?"]');
  await openPlan.waitFor();
  await shot('workspace-desktop.png');
  const [latest]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname==='/api/content/compare'),openPlan.click()]);
  assert.equal(latest.status(),200);
  assert.equal(await page.getByLabel('城市一').inputValue(),pair.left);
  assert.equal(await page.getByLabel('城市二').inputValue(),pair.right);
  await page.locator('#cost .number').first().waitFor();
  assert.deepEqual(await page.locator('#cost .number').allInnerTexts(),['50667','54765']);
  await call('PUT','favorites/'+type);
  await page.setViewportSize({width:390,height:844});
  await page.goto(base+'/dashboard');
  await button(library,'我的收藏').click();
  await library.locator('a[href="'+publicStory+'"]').waitFor();
  await shot('workspace-mobile.png');
  ok('saved city pair: both orders, one original orientation, fresh Compare, desktop and mobile');

  await page.setViewportSize({width:1440,height:900});
  await button(page,'退出登录').click();
  await page.waitForURL(url=>url.pathname==='/');
  const credentials={username:'wspace_'+randomBytes(6).toString('hex'),password:'Trial!'+randomBytes(15).toString('hex')};
  const reg=await page.request.post(base+'/api/auth/register',{data:credentials});
  assert.equal(reg.status(),200);
  await page.goto(base+'/login?redirect=%2Fdashboard');
  await page.locator('#username').fill(credentials.username);
  await page.locator('#password').fill(credentials.password);
  const [login]=await Promise.all([page.waitForResponse(res=>new URL(res.url()).pathname==='/api/auth/login'),
    page.locator('button[type="submit"]').click()]);
  assert.equal(login.status(),200);
  const other=(await login.json()).data.accessToken;
  await page.waitForURL(url=>url.pathname==='/dashboard');
  await action('GET','favorites',()=>button(library,'我的收藏').click());
  await library.getByText('还没有收藏的内容。',{exact:true}).waitFor();
  assert.equal(await library.locator('a[href="'+publicStory+'"]').count(),0);
  for(const route of ['favorites','reading-history','compare-plans']) assert.equal((await api(other,'GET',route)).total,0);
  assert.equal((await api(other,'GET','reading-preference')).enabled,false);
  await api(other,'DELETE','compare-plans/'+stored.id);
  await api(other,'DELETE','favorites/'+type);
  await api(other,'DELETE','reading-history');
  assert.equal((await call('GET','compare-plans')).total,1);
  assert.equal((await call('GET','favorites')).total,1);
  assert.equal((await call('GET','reading-history')).total,1);
  ok('account switch: private lists, preferences and owner-scoped removal');
};
