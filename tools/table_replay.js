'use strict';

// In-process sensitivity to an alternative official source. No SST transport or clock benchmark.
const fs = require('node:fs');
const {Recorder} = require('../service/recorder');
const scenario = JSON.parse(fs.readFileSync(process.argv[2]));
const peer = {principal:'net1.node1', valid:() => true};
const recorder = new Recorder();
for (const event of scenario.events) {
    if (event.kind === 'submit') {
        recorder.tick(event.t);
        recorder.sessionEnds.set(event.request.id, event.session_until);
        if (!recorder.submit(peer,event.request)) throw Error('Unexpected rejection at admission');
    } else if (event.kind === 'execute') {
        recorder.tick(event.t);
        const result=recorder.release(event.id,scenario.meta.ttls);
        process.stdout.write(JSON.stringify({id:event.id, result})+'\n');
    } else {
        recorder.update(event);
    }
}
if (recorder.pending.size) throw Error('Unfinished request');
