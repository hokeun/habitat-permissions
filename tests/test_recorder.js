'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {Recorder, operation} = require('../service/recorder');
const principal = 'net1.node1';
const agent = {principal, valid:() => true};
const msg = {id:'first', grant:'G', incident:'A', operation};
function start() {
    const r = new Recorder();
    r.update({kind:'open',t:0,incident:'A'});
    r.update({kind:'grant',t:0,incident:'A',grant:'G',principal,operation});
    return r;
}

const lines=fs.readFileSync(path.join(__dirname,'../examples/cases.csv'),'utf8').trim().split(/\r?\n/);
const fields=lines.shift().split(',');
for (const line of lines) {
    const c=Object.fromEntries(line.split(',').map((value,i)=>[fields[i],value]));
    test(c.case, () => {
        const r=start();
        r.tick(+c.issue_s);
        const peer={principal,valid:()=>r.now < +c.session_until_s};
        assert.ok(r.submit(peer,msg));
        if (c.active_incident !== 'A') r.update({kind:'close',t:+c.execute_s,incident:'A'});
        if (c.active_incident === 'B') r.update({kind:'open',t:+c.execute_s,incident:'B'});
        if (c.onboard_receives_s && +c.onboard_receives_s <= +c.execute_s) {
            r.update({kind:'withdraw',t:+c.onboard_receives_s,grant:'G'});
        }
        r.tick(+c.execute_s);
        const d=r.release(msg.id,[+c.grant_ttl_s]);
        assert.deepEqual([d.session,d.fixed,d.incident],[c.session_model,c.role_expiry,c.role_expiry_incident]);
        assert.equal(d.cancel,d.incident);
        assert.equal(d.any, c.active_incident ? d.fixed : '0');
    });
}

test('trusted binding, single effect, and input boundary', () => {
    const r=start();
    assert.equal(r.submit(agent,{...msg,cause:'useful'}),false);
    assert.equal(r.submit(agent,{...msg,operation:'other'}),false);
    assert.equal(r.submit(agent,{...msg,t:10}),false);
    assert.equal(r.submit(agent,msg),true);
    assert.equal(r.submit(agent,msg),false);
    assert.equal(r.release(msg.id,[60]).incident,'1');
    assert.throws(()=>r.release(msg.id,[60]));
    assert.equal(r.submit(agent,msg),false);
    for (const [peer, change] of [[{principal:'other',valid:()=>true},{}],[agent,{incident:'B'}],[agent,{grant:'unknown'}]]) {
        const id='variant'+r.seen.size;
        assert.ok(r.submit(peer,{...msg,...change,id}));
        assert.equal(r.release(id,[60]).fixed,'0');
    }
});

test('a delayed close for A cannot close B; until delivery A can still be accepted', () => {
    const r=start();
    assert.ok(r.submit(agent,msg));
    r.tick(12);
    assert.equal(r.release(msg.id,[60]).incident,'1');
    r.update({kind:'open',t:14,incident:'B'});
    r.update({kind:'grant',t:14,incident:'B',grant:'H',principal,operation});
    r.update({kind:'close',t:16,incident:'A'});
    assert.ok(r.submit(agent,{...msg,id:'late'}));
    assert.ok(r.submit(agent,{...msg,id:'new',grant:'H',incident:'B'}));
    assert.equal(r.release('late',[60]).any,'1');
    assert.equal(r.release('new',[60]).incident,'1');
});

test('logical session ends at its boundary even if the real peer remains connected', () => {
    const r=start();
    r.sessionEnds.set(msg.id,12);
    assert.ok(r.submit(agent,msg));
    r.tick(12);
    assert.ok(Object.values(r.release(msg.id,[100])).every(x=>x==='0'));
});
