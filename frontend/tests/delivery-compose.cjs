// Opt-in smoke for ONE fresh local Compose project. Retains its synthetic learning records.
// Prints phases and outcome only. Never save usernames, passwords, tokens or raw response bodies.
const assert = require('node:assert/strict');
const path = require('node:path');
const { randomBytes, createHash } = require('node:crypto');
const { spawnSync } = require('node:child_process');
const personalJourney = require('./personal-workspace-real.cjs');
const root = path.resolve(__dirname, '../..');
const project = process.env.RW_COMPOSE_PROJECT || '';
const training = 'rentwise_training_test_compose', profile = 'rentwise_profile_test_compose';
let phase = 'preflight', writing = false;

function docker(args, description) {
  const result = spawnSync('docker', args, {cwd:root, encoding:'utf8', windowsHide:true, timeout:20000});
  // Docker errors may include interpolated environment details. Only identify the failed operation.
  if (result.error || result.status !== 0) throw new Error(description);
  return result.stdout.replace(/\r\n/g, '\n').trim();
}
function compose(args, description) {
  if (!process.env.RW_VERIFY_ENV_FILE) throw new Error('explicit isolated Compose environment required');
  return docker(['compose','--env-file',process.env.RW_VERIFY_ENV_FILE,'-f','compose.yaml','-p',project,...args],description);
}
function sql(query) {
  return compose(['exec','-T','mysql','sh','-ec',
    'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; exec mysql --protocol=socket -uroot --batch --skip-column-names -e "$1"',
    'readonly','START TRANSACTION READ ONLY; '+query+'; COMMIT;'], 'cannot inspect this project database');
}
function assertFresh() {
  const tables = { [training]:['users','answer_record','diagnosis_session','training_answer_submission',
    'training_plan','profile_sync_outbox','learning_fact_revision','user_mastery',
    'personal_favorite','personal_reading','personal_preference','personal_compare','assessment_report','undo_log'],
    [profile]:['user_mastery','profile_sync_checkpoint','assessment_snapshot','undo_log'] };
  for (const [db, names] of Object.entries(tables)) {
    const counts = sql('SELECT '+names.map(t=>' (SELECT COUNT(*) FROM '+db+'.'+t+')').join(','));
    if (counts !== names.map(()=>'0').join('\t')) throw new Error('learning or profile contains records; refusing a write');
  }
  for (const [db, versions] of [[training,'2,3,4,5'], [profile,'1,2']]) {
    if (sql('SELECT GROUP_CONCAT(version ORDER BY version) FROM '+db+'.rentwise_schema_history') !== versions)
      throw new Error('Missing report archive migration');
  }
  assert.equal(sql('SELECT SUM(active),SUM(active AND diagnosis_eligible),SUM(active AND NOT diagnosis_eligible AND id BETWEEN 1001 AND 1030) FROM '+training+'.training_case'),'40\t10\t30','D1 training qualifications differ');
}
function preflight() {
  if (!/^[a-z0-9][a-z0-9_-]{0,62}$/.test(project)) throw new Error('set RW_COMPOSE_PROJECT to a fresh local Compose project name');
  if (process.env.DOCKER_HOST && !/^(unix|npipe):\/\//.test(process.env.DOCKER_HOST)) throw new Error('local Docker socket required');
  const context = docker(['context','show'],'cannot resolve local Docker context');
  const host = docker(['context','inspect',context,'--format','{{.Endpoints.docker.Host}}'],'cannot inspect local Docker context');
  if (!/^(unix|npipe):\/\//.test(host)) throw new Error('remote Docker contexts are not allowed');
  const port = compose(['port','frontend','8080'],'no running frontend for requested project');
  if (!/^127\.0\.0\.1:([1-9]\d{0,4})$/.test(port) || Number(port.split(':')[1])>65535)
    throw new Error('frontend must have exactly one IPv4 loopback mapping');
  for (const svc of ['frontend','gateway','learning','profile','content','mysql']) {
    const id = compose(['ps','-q',svc], 'cannot inspect '+svc);
    if (!/^[a-f0-9]{12,64}$/.test(id)) throw new Error(svc+' has no unique running container');
    const state = docker(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}} {{.State.Health.Status}}',id], 'cannot verify '+svc);
    if (state!==project+' healthy') throw new Error(svc+' is not healthy in the selected project');
  }
  for (const [svc,key,db] of [['learning','DB_URL',training],['profile','PROFILE_DB_URL',profile],['content','CONTENT_DB_URL','rentwise_content_test_compose']]) {
    // Compare in the container. No environment listing or secret-bearing URL is printed.
    compose(['exec','-T',svc,'sh','-ec','test "${'+key+'%%\\?*}" = "$1"','check','jdbc:mysql://mysql:3306/'+db],svc+' does not point to the isolated Compose database');
  }
  return 'http://'+port;
}
function ok(text) { console.log('PASS',text); phase='after '+text; }

// Compare public counts, immutable row IDs and revisions without exporting account names or answers.
function retainedFingerprint() {
  const fields = sql("SELECT COUNT(*),MAX(id) FROM "+training+".users WHERE username REGEXP '^delivery_[0-9]+$'");
  const [count, userId] = fields.split('\t');
  assert.ok(count === '1' && /^[1-9]\d*$/.test(userId), 'one dedicated smoke account required');
  const facts = sql("SELECT id,source,case_id FROM "+training+".answer_record WHERE user_id="+userId+" ORDER BY id");
  const sessions = sql("SELECT id,status FROM "+training+".diagnosis_session WHERE user_id="+userId+" ORDER BY id");
  const versions = sql("SELECT r.revision,p.profile_revision,c.last_answer_id FROM "+training+".learning_fact_revision r JOIN "+training+".training_plan p USING(user_id) JOIN "+profile+".profile_sync_checkpoint c USING(user_id) WHERE r.user_id="+userId);
  const topics = sql("SELECT topic,mastery_score FROM "+profile+".user_mastery WHERE user_id="+userId+" ORDER BY topic");
  const jobs = sql("SELECT id FROM "+training+".profile_sync_outbox WHERE user_id="+userId+" ORDER BY id");
  const plans = sql("SELECT id,focus_topic,preferred_difficulty,profile_revision FROM "+training+".training_plan WHERE user_id="+userId+" ORDER BY id");
  assert.equal(facts.split('\n').length,16);
  assert.deepEqual(sessions.split('\n').map(line=>line.split('\t').at(-1)), ['FINISHED','FINISHED']);
  const revisions = versions.split('\t');
  assert.ok(revisions.length===3 && /^[1-9]\d*$/.test(revisions[0]) && new Set(revisions).size===1);
  assert.equal(topics.split('\n').length,5);
  return createHash('sha256').update([fields,facts,sessions,versions,topics,jobs,plans].join('\n---\n')).digest('hex');
}

function installationFingerprint() {
  // Include timestamps, row identities, link orientation and the persisted opt-out, even after restart.
  const rows = [retainedFingerprint()];
  for (const [table, fields] of [
    ['personal_favorite','id,user_id,content_type,content_id,updated_at'],
    ['personal_reading','id,user_id,content_type,content_id,updated_at'],
    ['personal_preference','user_id,enabled'],
    ['personal_compare','id,user_id,left_slug,right_slug,pair_key,saved_at']
  ]) {
    const data = sql('SELECT '+fields+' FROM '+training+'.'+table+' ORDER BY user_id');
    assert.ok(data && !data.includes('\n'),'one retained synthetic row expected in '+table);
    rows.push(table,data);
  }
  return createHash('sha256').update(rows.join('\n---\n')).digest('hex');
}

async function main() {
 const args = process.argv.slice(2);
 if (args.length && !(args.length===2 && args[0]==='--verify-retained' && /^[a-f0-9]{64}$/.test(args[1])))
   throw new Error('usage: delivery-compose.cjs [--verify-retained SHA256]');
 const base=preflight();
 if (args.length) {
   assert.equal(installationFingerprint(),args[1],'retained records differ');
   ok('retained personal rows, learning facts, sessions, revisions and profile after restart');
   return;
 }
 assertFresh();
 const {chromium}=require(process.env.PLAYWRIGHT_MODULE || 'playwright');
 const browser=await chromium.launch({channel:process.env.PLAYWRIGHT_CHANNEL || (process.platform==='win32'?'msedge':undefined)});
 try {
 const page=await browser.newPage({reducedMotion:'reduce'});
 page.setDefaultTimeout(15000);
 const next=(pattern)=>page.waitForResponse(r=>new URL(r.url()).origin===base && pattern.test(new URL(r.url()).pathname));
 const click=async name=>page.getByRole('button',{name,exact:true}).click();
 const take=async (pattern,trigger)=>{const [res]=await Promise.all([next(pattern),trigger()]);assert.equal(res.status(),200,new URL(res.url()).pathname);return await res.json()};
 await page.goto(base+'/');await page.getByRole('heading',{level:1}).waitFor();
 await page.getByRole('link',{name:/打开城市生活图鉴/}).click();
 await page.locator('#cost .number').first().waitFor();assert.deepEqual(await page.locator('#cost .number').allInnerTexts(),['50667','54765']);
 assert.deepEqual(await page.locator('#employment .number').allInnerTexts(),['89090','91987']);ok('homepage -> Compare, real 2025 values');
 const slugs=['beijing','shanghai','suzhou','guangzhou','xiamen','lijiang','huangshan','harbin'];
 let numeric=0, qualitative=0;
 for (const slug of slugs) {
   const response=await page.request.get(base+'/api/content/cities/'+slug);
   assert.equal(response.status(),200);
   const city=await response.json();assert.equal(city.slug,slug);
   assert.equal(city.metrics.length,6);
   for (const metric of city.metrics) {
     const value=metric.value;
     if (metric.code==='employment' || metric.code==='cost') {
       if (metric.code==='cost' && ['huangshan','harbin'].includes(slug)) {assert.equal(value,null);continue}
       assert.ok(value.numericValue>0 && value.period==='2025全年' && value.sourceUrl);numeric++;
     } else if (value?.textValue) qualitative++;
   }
 }
 assert.equal(numeric,14);assert.equal(qualitative,9);ok('eight city profiles, 14 numeric and 9 qualitative observations');
 await page.locator('#cost a[href="/dashboard"]').click();await page.waitForURL(url=>url.pathname==='/login');
 await page.getByRole('link',{name:'创建账户',exact:true}).click();await page.waitForURL(url=>url.pathname==='/register');
 const username='delivery_'+Date.now(),password='Trial!'+randomBytes(17).toString('hex');
 await page.getByLabel('用户名',{exact:true}).fill(username);
 await page.getByLabel('密码',{exact:true}).fill(password);await page.getByLabel('确认密码',{exact:true}).fill(password);
 // Recheck after navigation and immediately before the first write.
 assertFresh();
 phase = 'registration'; writing = true;
 const reg=await take(/\/api\/auth\/register$/,()=>page.locator('button[type="submit"]').click());const id=reg.data.id;assert.ok(Number.isSafeInteger(id) && id>0);
 await page.waitForURL(url=>url.pathname==='/login');
 await page.locator('#username').fill(username);await page.locator('#password').fill(password);
 const login=await take(/\/api\/auth\/login$/,()=>page.locator('button[type="submit"]').click());
 await page.waitForURL(url=>url.pathname==='/dashboard');await page.getByText('尚无学习画像',{exact:true}).waitFor();ok('registration and real login; new account has no profile');
 await page.getByRole('button',{name:'前往学习诊断',exact:true}).first().click();await page.waitForURL(url=>url.pathname==='/diagnosis');
 await take(/\/api\/diagnosis\/start$/,()=>click('开始学习诊断'));
 for(let i=0;i<10;i++){await click('需要进一步澄清');await take(/\/api\/diagnosis\/\d+\/answers$/,()=>click('提交答案'));if(i<9)await click('下一题')}
 const d=await take(/\/api\/diagnosis\/\d+\/finish$/,()=>click('完成诊断')); assert.equal(d.data.syncStatus,'SYNCED');await page.getByText('学习诊断已完成',{exact:true}).waitFor();ok('10 diagnosis answers and finish');
 await take(/\/api\/training\/next$/,()=>page.goto(base+'/training'));await click('需要进一步澄清');
 const trainingResponse=await take(/\/api\/training\/answers$/,()=>click('提交答案'));assert.equal(trainingResponse.data.syncStatus,'SYNCED');assert.ok(trainingResponse.data.answer.answerId);ok('1 training answer; synchronized feedback');
 await page.goto(base+'/assessment');await click('开始五题测评');
 for(let i=0;i<5;i++){await click('需要进一步澄清');if(i<4)await click('下一题')}
 const assessed=await take(/\/api\/assessment\/\d+\/finish$/,()=>click('提交全部答案'));
 assert.equal(assessed.data.syncStatus,'SYNCED');assert.equal(assessed.data.profile.topics.length,5);await page.getByText('阶段测评完成',{exact:true}).waitFor();ok('5 assessment answers; synchronized five-topic profile');
 const current=await take(/\/api\/profile\/me$/,()=>page.goto(base+'/dashboard'));
 assert.deepEqual(current.data,assessed.data.profile);await page.getByRole('heading',{name:'知识主题掌握度',exact:true}).waitFor();ok('My RentWise reads same five-topic profile');
 const journal=await take(/\/api\/learning\/history$/,()=>click('查看学习记录与错题'));
 assert.equal(journal.data.total,16);await page.locator('#answer-journal li').first().waitFor();
 ok('signed-in learning history renders persisted facts');

 const counts=sql('SELECT '+['DIAGNOSIS','TRAINING','ASSESSMENT'].map(s=>"(SELECT COUNT(*) FROM "+training+".answer_record WHERE user_id="+id+" AND source='"+s+"')").join(',')+
   ',(SELECT COUNT(*) FROM '+training+".diagnosis_session WHERE status='FINISHED' AND user_id="+id+'),(SELECT COUNT(*) FROM '+profile+'.user_mastery WHERE user_id='+id+')');
 assert.equal(counts,'10\t1\t5\t2\t5');
 ok('persisted 10 diagnosis, 1 training, 5 assessment, 2 finished sessions and 5 profile topics');
 const beforePersonal=retainedFingerprint();
 await personalJourney({page,base,accessToken:login.data.accessToken,ok});
 assert.equal(retainedFingerprint(),beforePersonal,'private operations changed learning facts or profile');
 console.log('For the read-only restart check: --verify-retained',installationFingerprint());
 } finally { await browser.close(); }
}
main().catch(error=>{
 const message = phase==='preflight' && !writing ? (error.code==='MODULE_NOT_FOUND'?'Playwright is not installed or PLAYWRIGHT_MODULE is invalid':String(error.message).split('\n')[0]) : error.name;
 console.error('FAIL at '+phase+': '+message+(writing?'. Inspect retained test records before any retry.':''));
 process.exitCode=1;
});
