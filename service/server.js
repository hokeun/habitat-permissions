'use strict';

const crypto = require('node:crypto');
const {sst, common, config, keys, channelOptions} = require('./sst');
const {Recorder, policies} = require('./recorder');
const entity = config('resourceA');
const publicKey = crypto.createPublicKey(process.env.AGENT_PUBLIC_KEY);
const connections = new Map();
process.on('disconnect', () => process.exit(0));
let recorder = new Recorder();
let ttls = [];
let benchPolicy = null;

function reply(conn, body) {
    if (!conn.socket.send(Buffer.from(JSON.stringify(body)))) throw Error('Reply session expired');
}

function received(raw, id) {
    const conn = connections.get(id);
    const message = JSON.parse(raw);
    if (!conn.peer) {
        if (message.type === 'identify') {
            conn.challenge = crypto.randomBytes(32);
            return reply(conn, {challenge: conn.challenge.toString('base64')});
        }
        if (message.type !== 'proof' || !conn.challenge ||
            !crypto.verify(null, conn.challenge, publicKey, Buffer.from(message.signature, 'base64'))) {
            return reply(conn, {bound:false});
        }
        delete conn.challenge;
        conn.peer = {principal:'net1.node1', valid:() => connections.has(id) && conn.socket.checkSessionKeyValidity()};
        return reply(conn, {bound:true});
    }
    if (message.type === 'ping') return reply(conn, {alive:true});
    if (message.type !== 'request') return reply(conn, {accepted:false});
    const request = message.request;
    const accepted = recorder.submit(conn.peer, request);
    if (!accepted || !benchPolicy) return reply(conn, {id:request.id, accepted});
    const job = recorder.take(request.id);
    const begin = process.hrtime.bigint();
    const effect = recorder.apply(job, benchPolicy, ttls[0]);
    const elapsed = Number(process.hrtime.bigint()-begin);
    return reply(conn, {id:request.id, accepted, effect, decision_ns:elapsed});
}

// The sole issuer of clock and incident updates is the local parent process.
// The authenticated data channel accepts recording requests only.
process.on('message', message => {
    let result = true;
    switch (message.type) {
    case 'reset':
        if (recorder.pending.size) throw Error('Pending work at scenario boundary');
        recorder = new Recorder();
        ttls = message.ttls;
        benchPolicy = null;
        break;
    case 'benchmark':
        if (!policies.includes(message.policy)) throw Error('Unknown benchmark policy');
        benchPolicy = message.policy;
        break;
    case 'lease':
        recorder.tick(message.t);
        recorder.sessionEnds.set(message.id, message.until);
        break;
    case 'update': recorder.update(message.event); break;
    case 'release':
        recorder.tick(message.t);
        result = recorder.release(message.id, ttls);
        break;
    case 'finish':
        if (recorder.pending.size) throw Error('Incomplete schedule');
        result = recorder.flushed + recorder.effects.length;
        break;
    default: throw Error('Unknown control message');
    }
    process.send({result});
});

sst.initializeSecureServer({...channelOptions(entity), serverPort:entity.listeningServerInfo.port}, {
    onServerListening: () => process.send({ready:true}),
    onClientRequest: async (hello, socket, respond) => {
        const keyId = common.readVariableUIntBE(hello, 0, common.SESSION_KEY_ID_SIZE);
        try {
            const key = await keys(entity, {keyId});
            if (key.id !== keyId) throw Error('Wrong key returned by Auth');
            respond(hello, socket, key);
        } catch (error) {
            socket.destroy();
            throw error;
        }
    },
    onConnection: (info, socket) => connections.set(info.id, {socket}),
    onClose: id => connections.delete(id),
    onData: received,
    onError: message => { throw Error(String(message)); },
    onServerError: message => { throw Error(String(message)); }
});
