import assert from 'node:assert/strict';
import { once } from 'node:events';
import { createHash } from 'node:crypto';
import { spawn } from 'node:child_process';
import { mkdtempSync, mkdirSync, copyFileSync, writeFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
const installed='/Applications/OpenMausBot.app/Contents/Resources/server';
const fixture=mkdtempSync(join(tmpdir(),'omb-gemini-create-'));
const ports=[createServer(),createServer()];
const portAddresses=await Promise.all(ports.map(server=>new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',()=>resolve(server.address().port));})));
await Promise.all(ports.map(server=>new Promise(resolve=>server.close(resolve))));
const [port,webhook]=portAddresses;
const cli=join(fixture,'fake-antigravity.mjs'), fake=pathToFileURL(resolve('openmausbot-source/server/testing/fake-acp-cli.ts')).href;
writeFileSync(cli,`#!/usr/bin/env node
process.env.FAKE_ACP_AUTH_METHOD = "oauth-personal";
process.env.FAKE_ACP_AGENT_NAME = "Google Antigravity";
process.env.FAKE_ACP_MODELS = "gemini-3.8-flash,gemini-4-neon";
await import(${JSON.stringify(fake)});
`,{mode:0o700});
copyFileSync(cli,join(fixture,'localharness_external'));
mkdirSync(join(fixture,'tmp'));
const signIn=join(fixture,'providers','antigravity',createHash('sha256').update('antigravity').digest('hex'),'antigravity-acp');
mkdirSync(signIn,{recursive:true});
writeFileSync(join(signIn,'acp_token.json'),'{}',{mode:0o600});
writeFileSync(join(fixture,'config.json'),JSON.stringify({instances:{antigravity:{driver:'antigravityAgent',config:{cli}}}}),{mode:0o600});
const env={
  HOME:fixture,USERPROFILE:fixture,XDG_CONFIG_HOME:join(fixture,'.config'),XDG_CACHE_HOME:join(fixture,'.cache'),XDG_DATA_HOME:join(fixture,'.local/share'),
  TMPDIR:join(fixture,'tmp'),OMB_DATA_DIR:fixture,OMB_PORT:String(port),OMB_WEBHOOK_PORT:String(webhook),PATH:dirname(process.execPath)+':/usr/bin:/bin',
  OMB_TEST_SEALED_PATH:'1',OMB_DISABLE_ANNOUNCEMENTS:'1',OMB_DISABLE_MODEL_MANIFEST_FETCH:'1',OMB_BOTS_SAVE_CHECK:'1',
};
const child=spawn(process.execPath,[join(installed,'index.js')],{env,cwd:fixture,stdio:['ignore','pipe','pipe']});
const exited=once(child,'exit');
let logs='';
child.stderr.on('data',chunk=>logs+=chunk);
let resolveReady;const ready=new Promise(resolve=>resolveReady=resolve);
child.stdout.on('data',chunk=>{logs+=chunk;if(logs.includes(`openmausbot server on http://127.0.0.1:${port}`)) resolveReady();});
const timer=setTimeout(()=>child.kill('SIGTERM'),20000);
const origin=`http://127.0.0.1:${port}`;
async function api(method,path,body,headers={}){
 const response=await fetch(origin+path,{method,headers:{'content-type':'application/json',...headers},body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(10000)});
 const input=await response.json();
 console.log(method,path.replace(/\/bots\/[\w-]+/,'/bots/<fixture>'),response.status,input.error??input.bot?.modelSelection??'');
 return [response.status,input];
}
try{
 await Promise.race([ready,exited.then(()=>{throw Error('fixture stopped before listen');})]);
 assert.equal((await api('GET','/api/bot-defaults'))[0],200);
 const selection={instanceId:'antigravity',model:'gemini-3.8-flash',variant:'medium'};
 const payload={name:'Fixture Gemini',title:'',description:'',modelSelection:selection,requireAvailableModel:true,useDefaults:false};
 const [status,made]=await api('POST','/api/bots',payload);
 assert.equal(status,201);
 assert.deepEqual(made.bot.modelSelection,selection);
 const [patched,bot]=await api('PATCH',`/api/bots/${made.bot.id}`,{name:'Fixture Gemini',approvalMode:'ask'});
 assert.equal(patched,200);
 assert.deepEqual(bot.bot.modelSelection,selection);
 const [refreshed,catalog]=await api('POST','/api/instances/antigravity/refresh-models',{});
 assert.equal(refreshed,200);
 const entry=catalog.instances.find(row=>row.instanceId==='antigravity');
 console.log('Fixture catalog',entry.snapshot.state,entry.snapshot.authenticated,entry.models.options.map(model=>model.id));
 const validWithoutVariant={instanceId:'antigravity',model:'gemini-4-neon'};
 assert.equal((await api('POST','/api/bots',{...payload,name:'Fixture Other Gemini',modelSelection:validWithoutVariant}))[0],201);
 const legacy={instanceId:'antigravity',model:'gemini-4-neon-high'};
 const [legacyStatus,legacyResult]=await api('POST','/api/bots',{...payload,name:'Fixture Legacy Gemini',modelSelection:legacy});
 if(legacyStatus!==201) assert.match(legacyResult.error,/not offered/);
 assert.equal((await api('GET','/api/bots'))[0],200);
 console.log('Isolated creation checks passed');
} catch(error){
 console.error(logs.split('\n').slice(-18).join('\n'));
 throw error;
} finally{
 clearTimeout(timer);child.kill('SIGTERM');await exited;rmSync(fixture,{recursive:true,force:true});
}
