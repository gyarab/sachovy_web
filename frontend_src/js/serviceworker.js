const spa_config_url = "<???spa_config_json???>"

class Mutex {
    constructor() {
        this.locked = false;
        this.queue = [];
    }

    async lock() {
        if (this.locked) {
            await new Promise(resolve => this.queue.push(resolve));
        } else {
            this.locked = true;
        }
    }

    unlock() {
        if (this.queue.length > 0) {
            this.queue.shift()();
        } else {
            this.locked = false;
        }
    }
}

let spa_config = {};
let spa_config_mutex = new Mutex();


async function load_config_json(tryCache=false) {
    return await fetch(spa_config_url);
}
async function load_config(tryCache=false) {
    let cfg =  JSON.parse(await load_config_json(tryCache));
}


async function cacheFirst(evt) {
    
}

