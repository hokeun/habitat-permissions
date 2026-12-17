'use strict';

const policies = ['session', 'fixed', 'any', 'incident', 'cancel'];
const operation = 'start-recording';

// A grant belongs to one principal, operation and incident. A single recording
// service owns the alarm, clock, queue and effect journal in each comparison.
class Recorder {
    constructor() {
        this.now = 0;
        this.active = null;
        this.grants = new Map();
        this.byIncident = new Map();
        this.pending = new Map();
        this.seen = new Set();
        this.effects = [];
        this.flushed = 0;
        this.sessionEnds = new Map();
    }

    tick(t) {
        if (!Number.isSafeInteger(t) || t < this.now) throw Error('Clock moved backwards');
        this.now = t;
    }

    retire() {
        const grant = this.grants.get(this.byIncident.get(this.active));
        if (grant) grant.cancelled = true;
        this.active = null;
    }

    update(event) {
        this.tick(event.t);
        switch (event.kind) {
        case 'open':
            if (this.active !== event.incident) this.retire();
            this.active = event.incident;
            break;
        case 'close':
            if (this.active === event.incident) this.retire();
            break;
        case 'reset_alarm':
            this.retire();
            break;
        case 'grant':
            if (this.active !== event.incident || this.grants.has(event.grant) || this.byIncident.has(event.incident)) {
                throw Error('Expected one new grant for the open incident');
            }
            this.grants.set(event.grant, {...event, withdrawn: false, cancelled: false});
            this.byIncident.set(event.incident, event.grant);
            break;
        case 'withdraw': {
            const grant = this.grants.get(event.grant);
            if (!grant) throw Error('Unknown grant');
            grant.withdrawn = true;
            break;
        }
        default:
            throw Error('Unknown local event');
        }
    }

    submit(peer, request) {
        const keys = ['grant', 'id', 'incident', 'operation'];
        if (!peer.valid() || Object.keys(request).sort().join() !== keys.join() ||
            !keys.every(k => typeof request[k] === 'string' && request[k].length > 0) ||
            request.operation !== operation || this.seen.has(request.id)) return false;
        this.seen.add(request.id);
        const until = this.sessionEnds.get(request.id) ?? Infinity;
        this.sessionEnds.delete(request.id);
        this.pending.set(request.id, {peer, request, until});
        return true;
    }

    take(id) {
        const job = this.pending.get(id);
        if (!job) throw Error('Unknown or already completed request');
        this.pending.delete(id);
        return job;
    }

    decide(job, policy, ttl) {
        const {peer, request} = job;
        if (!peer.valid() || this.now >= job.until) return false;
        if (policy === 'session') return true;
        const grant = this.grants.get(request.grant);
        if (!grant || grant.principal !== peer.principal || grant.operation !== request.operation ||
            grant.incident !== request.incident || grant.withdrawn || this.now >= grant.t + ttl) return false;
        switch (policy) {
        case 'fixed': return true;
        case 'any': return this.active !== null;
        case 'incident': return this.active === grant.incident;
        case 'cancel': return !grant.cancelled;
        default: throw Error('Unknown policy');
        }
    }

    apply(job, policy, ttl) {
        const ok = this.decide(job, policy, ttl);
        if (ok) this.effects.push({id: job.request.id, policy, ttl, at: this.now});
        return ok;
    }

    release(id, ttls) {
        const job = this.take(id);
        const result = {};
        for (const p of policies) {
            result[p] = ttls.map(ttl => this.apply(job, p, ttl) ? '1' : '0').join('');
        }
        this.flushed += this.effects.length;
        this.effects.length = 0;
        return result;
    }
}

module.exports = {Recorder, policies, operation};
