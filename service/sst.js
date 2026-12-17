'use strict';

// Upstream debug output can include session material. Only structured evidence is retained.
console.log = () => {};
const path = require('node:path');
const lib = path.join(process.env.SST_ROOT, 'entity/node/accessors/node_modules');
const sst = require(path.join(lib, 'iotAuth'));
const common = require(path.join(lib, 'common'));

function config(name) {
    return sst.loadEntityConfig('configs/net1/' + name + '.config');
}

function keys(entity, purpose) {
    const options = sst.getSessionKeyReqOptions(entity, entity.entityInfo.permanentDistKey, purpose, 1);
    return new Promise((resolve, reject) => {
        sst.sendSessionKeyReq(options, list => resolve(list[0]), {onError: e => reject(Error(String(e)))}, null);
    });
}

function privilege(manager, action) {
    const options = sst.getPrivilegeReqOptions(manager, action, 'Node1', 'ResourceA',
        '1*hour', '20*min', '20*min');
    return new Promise((resolve, reject) => {
        sst.privilegeRequest(options, () => {}, {
            onPrivilege: reply => {
                const result = reply.communicationPolicy;
                if (result.action !== action) return reject(Error('Unexpected Auth acknowledgment'));
                resolve(result);
            },
            onError: e => reject(Error(String(e)))
        });
    });
}

function channelOptions(entity) {
    return {
        sessionProtocol: entity.entityInfo.distProtocol,
        sessionCryptoSpec: entity.cryptoInfo.sessionCryptoSpec,
        handshakeTimeout: entity.entityInfo.connectionTimeout
    };
}

module.exports = {sst, common, config, keys, privilege, channelOptions};
