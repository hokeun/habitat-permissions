'use strict';

const {fork} = require('node:child_process');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {once} = require('node:events');
const assert = require('node:assert/strict');
const {sst, config, keys, privilege, channelOptions} = require('./sst');
const {policies, operation} = require('./recorder');
const root = path.resolve(__dirname, '..');
const design = require(path.join(root, 'examples/study.json'));
const extension = require(path.join(root,'examples/extension.json'));
const missions = [design.development, ...design.holdout, ...Object.keys(extension.windows)];
const output = process.argv[2];
const write = (file, value) => fs.writeFileSync(path.join(output, file), JSON.stringify(value, null, 2)+'\n');
const agent = config('node1');
const manager = config('node0');
const identity = crypto.generateKeyPairSync('ed25519');
const publicPem = identity.publicKey.export({type:'spki', format:'pem'});
const server = fork(path.join(__dirname, 'server.js'), [], {env:{...process.env, AGENT_PUBLIC_KEY:publicPem}});
let nextReply;
let socket;
const journal = [];
const timer = setTimeout(() => {server.kill(); process.exit(2);}, 300000);

async function control(msg) {
    const event = once(server, 'message');
    server.send(msg);
    const [answer] = await event;
    return answer.result;
}

function exchange(message) {
    return new Promise((resolve, reject) => {
        if (nextReply) return reject(Error('Previous request outstanding'));
        nextReply = resolve;
        if (!socket.send(Buffer.from(JSON.stringify(message)))) reject(Error('Expired session'));
    });
}

async function freshDenied(phase) {
    try {
        await keys(agent, {group:'ResourceA'});
    } catch (error) {
        const alert = /Auth alert! code: (\d+)/.exec(error.message);
        if (!alert || Number(alert[1]) !== 1) throw error;
        journal.push({phase, observed:'fresh key request denied', auth_alert:Number(alert[1])});
        return;
    }
    throw Error('Expected fresh key request to be denied');
}

async function openSession() {
    const key = await keys(agent, {group:'ResourceA'});
    const absoluteRemaining = Number(key.absValidity)-Date.now();
    journal.push({phase:'grant active', observed:'fresh key issued', key_relative_ms:key.relValidity,
                  key_absolute_remaining_ms:absoluteRemaining});
    await new Promise((resolve,reject) => {
        sst.initializeSecureCommunication({...channelOptions(agent), serverHost:'127.0.0.1',
            serverPort:agent.targetServerInfoList[0].port, sessionKey:key}, {
            onConnection: s => {socket=s; resolve();}, onClose: () => {},
            onError: e => reject(Error(String(e))), onData: bytes => {
                const callback=nextReply;
                nextReply=null;
                callback(JSON.parse(bytes));
            }
        });
    });
    const {challenge} = await exchange({type:'identify'});
    const signature = crypto.sign(null, Buffer.from(challenge,'base64'), identity.privateKey);
    assert.equal((await exchange({type:'proof', signature:signature.toString('base64')})).bound, true);
}

async function runSchedule(mission, scenario, out) {
    const scheduleFile = path.join(root,'outputs/study',mission,scenario,'schedule.json');
    const bytes = fs.readFileSync(scheduleFile);
    const {meta,events} = JSON.parse(bytes);
    await control({type:'reset', ttls:meta.ttls});
    let expectedEffects = 0;
    let completed = 0;
    for (const e of events) {
        if (e.kind === 'submit') {
            await control({type:'lease', t:e.t, id:e.request.id, until:e.session_until});
            const receipt = await exchange({type:'request', request:e.request});
            assert.deepEqual(receipt, {id:e.request.id, accepted:true});
        } else if (e.kind === 'execute') {
            const result = await control({type:'release', t:e.t, id:e.id});
            expectedEffects += Object.values(result).join('').split('1').length-1;
            fs.writeSync(out, JSON.stringify({mission,scenario,id:e.id, result})+'\n');
            completed++;
        } else {
            await control({type:'update', event:e});
        }
    }
    assert.equal(completed,meta.requests);
    assert.equal(await control({type:'finish'}),expectedEffects);
    return {mission,scenario,requests:completed,effects:expectedEffects,
            schedule_sha256:crypto.createHash('sha256').update(bytes).digest('hex')};
}

async function configureIncident() {
    await control({type:'reset', ttls:[require(path.join(root,'data/design-lock.json')).ttl_s]});
    await control({type:'update',event:{t:0,kind:'open',incident:'A'}});
    await control({type:'update',event:{t:0,kind:'grant',incident:'A',grant:'G',principal:'net1.node1',operation}});
}
const request = id => ({id, incident:'A', grant:'G', operation});

async function benchmark() {
    const {batches,warmup_per_arm_per_batch:w,samples_per_arm_per_batch:n} = design.benchmark;
    await configureIncident();
    const out = fs.openSync(path.join(output,'latency.csv'),'wx');
    fs.writeSync(out,'batch,policy,iteration,warmup,decision_ns,rtt_ns\n');
    for (let batch=0;batch<batches;batch++) {
        for (let iteration=0;iteration<w+n;iteration++) {
            for (let k=0;k<policies.length;k++) {
                const policy=policies[(k+batch+iteration)%policies.length];
                await control({type:'benchmark',policy});
                const req=request(`bench/${batch}/${iteration}/${policy}`);
                const message={type:'request',request:req};
                const start=process.hrtime.bigint();
                const result=await exchange(message);
                const ns=Number(process.hrtime.bigint()-start);
                assert.equal(result.id,req.id);
                assert.equal(result.effect,true);
                fs.writeSync(out,[batch,policy,iteration,Number(iteration<w),result.decision_ns,ns].join(',')+'\n');
            }
        }
    }
    fs.closeSync(out);
}

async function main() {
    const [ready] = await once(server,'message');
    assert.equal(ready.ready,true);
    await freshDenied('before grant');
    const start=Date.now();
    const grant=await privilege(manager,'DelegationGrant');
    const policy=grant.newCommunicationPolicy;
    journal.push({phase:'grant',observed:grant.action,requested_policy_ms:3600000,
        policy_expires_ms:policy.Expiration, grant_request_started_ms:start, grant_reply_ms:Date.now(),
        policy_key_absolute_text:policy.AbsoluteValidityStr, policy_key_relative_text:policy.RelativeValidityStr,
        ack_numeric_absolute:policy.AbsoluteValidity, ack_numeric_relative:policy.RelativeValidity});
    assert.equal(policy.AbsoluteValidityStr,'20*min');
    assert.equal(policy.RelativeValidityStr,'20*min');
    assert.ok(policy.Expiration >= start+3600000 && policy.Expiration <= Date.now()+3600000);
    await openSession();
    await configureIncident();
    const admitted=await exchange({type:'request',request:request('initial')});
    assert.equal(admitted.accepted,true);
    const before=await control({type:'release',t:1,id:'initial'});
    assert.ok(Object.values(before).every(v => v === '1'));
    journal.push({phase:'grant active',observed:'recording request fulfilled',result:before});

    const out=fs.openSync(path.join(output,'decisions.jsonl'),'wx');
    const schedules=[];
    for (const mission of missions) {
        for (const scenario of Object.keys(design.scenarios)) schedules.push(await runSchedule(mission,scenario,out));
    }
    fs.closeSync(out);
    write('schedules.json',schedules);
    await benchmark();
    await configureIncident();
    assert.equal((await exchange({type:'request',request:request('pending')})).accepted,true);
    const revoke=await privilege(manager,'DelegationRevoke');
    journal.push({phase:'withdraw',observed:revoke.action});
    await freshDenied('after withdrawal');
    const ping=await exchange({type:'ping'});
    assert.equal(ping.alive,true);
    journal.push({phase:'after withdrawal',observed:'existing authenticated channel acknowledged liveness'});
    await control({type:'update',event:{kind:'withdraw',t:1,grant:'G'}});
    const after=await control({type:'release',t:1,id:'pending'});
    assert.deepEqual(after,{session:'1',fixed:'0',any:'0',incident:'0',cancel:'0'});
    journal.push({phase:'after local delivery',observed:'pending request released',result:after});
    write('lifecycle.json',journal);
}

main().then(() => {clearTimeout(timer); server.kill(); process.exit(0);})
      .catch(error => {console.error(error.stack); clearTimeout(timer); server.kill(); process.exit(1);});
