'use strict';

// Execute the actual shared script, with just the browser APIs it needs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const partial = fs.readFileSync(
    path.join(__dirname, '../app/templates/partials/clipboard.tpl'), 'utf8'
);
const match = partial.match(/^\s*<script>\s*([\s\S]*?)\s*<\/script>\s*$/);
assert.ok(match, 'the shared partial must contain one static script');

const values = {
    'password-0': '  ÄÖÜäöüßẞ & <>"\'  ',
    'password-1': ' second  password ',
    'id-0': '  first & <id>  ',
    'id-1': ' second  id ',
    'long-0': '  long & <one>  ',
    'short-0': ' short 1 ',
    'long-1': ' long  two ',
    'short-1': '  short2  '
};

function button(copy, index) {
    return {
        dataset: index === undefined ? {copy} : {copy, index: String(index)},
        hidden: true,
        textContent: index === undefined ? 'Copy all' : 'Copy',
        classList: new Set(),
        nextElementSibling: {textContent: '', classList: new Set()},
        addEventListener(event, listener) {
            assert.equal(event, 'click');
            this.click = listener;
        }
    };
}

function environment(...buttons) {
    const writes = [];
    const timers = new Map();
    const navigator = {clipboard: {async writeText(text) { writes.push(text); }}};
    const context = {
        document: {
            getElementById(id) {
                assert.ok(id in values, 'unknown element ' + id);
                return {textContent: values[id], innerText: 'incorrect collapsed value'};
            },
            querySelectorAll(selector) {
                assert.equal(selector, 'button.copy-btn');
                return buttons;
            }
        },
        navigator,
        setTimeout(callback, ms) {
            assert.equal(ms, 2000);
            timers.set(callback, callback);
            return callback;
        },
        clearTimeout(id) { timers.delete(id); }
    };
    for (const item of buttons) {
        for (const el of [item, item.nextElementSibling]) {
            el.classList.remove = el.classList.delete;
        }
    }
    vm.runInNewContext(match[1], context, {filename: 'clipboard.tpl'});
    assert.ok(buttons.every(item => !item.hidden));
    assert.deepEqual(writes, [], 'initialization must not copy anything');
    return {navigator, timers, writes};
}

for (const [action, prefix] of [['password', 'password'], ['nano', 'id']]) {
    test(action + ' preserves exact individual values and joins rows in document order', async () => {
        const first = button(action, 1);
        const second = button(action, 0);
        const all = button(action);
        const {writes} = environment(first, second, all);
        const a = values[prefix + '-1'];
        const b = values[prefix + '-0'];
        await first.click();
        await second.click();
        await all.click();
        assert.deepEqual(writes, [a, b, a + '\n' + b]);
    });
}

test('identifier copies long, short, both, and all without repeating rows', async () => {
    const long = button('long', 0);
    const short = button('short', 0);
    const both = button('both', 0);
    const all = button('both');
    const {writes} = environment(long, short, both, button('both', 1), all);
    for (const item of [long, short, both, all]) await item.click();
    const row = i => values['long-' + i] + ' (' + values['short-' + i] + ')';
    assert.deepEqual(writes, [values['long-0'], values['short-0'], row(0), row(0) + '\n' + row(1)]);
});

test('success follows the write and resets independently after two seconds', async () => {
    const one = button('nano', 0);
    const all = button('nano');
    const {timers} = environment(one, all);
    const write = all.click();
    assert.equal(all.textContent, 'Copy all');
    await write;
    assert.equal(all.textContent, 'Copied!');
    assert.equal(all.nextElementSibling.textContent, 'Copied!');
    assert.ok(all.classList.has('copy-success'));
    assert.equal(one.textContent, 'Copy');
    await one.click();
    assert.equal(timers.size, 2);
    timers.values().next().value();
    assert.equal(all.textContent, 'Copy all');
    assert.equal(all.nextElementSibling.textContent, '');
    assert.ok(!all.classList.has('copy-success'));
    assert.equal(one.textContent, 'Copied!');
});

for (const [reason, clipboard] of [
    ['unavailable', undefined],
    ['missing method', {}],
    ['denied', {async writeText() { throw new Error('Permission denied'); }}],
    ['synchronous failure', {writeText() { throw new Error('Write failed'); }}]
]) {
    test(reason + ' shows only a manual copy hint and allows retry', async () => {
        const item = button('password', 0);
        const feedback = item.nextElementSibling;
        const {navigator, timers} = environment(item);
        const working = navigator.clipboard;
        navigator.clipboard = clipboard;
        await item.click();
        assert.equal(feedback.textContent, 'Could not copy. Please select and copy the value manually.');
        assert.ok(feedback.classList.has('copy-error'));
        assert.equal(item.textContent, 'Copy');
        assert.equal(timers.size, 0);
        navigator.clipboard = working;
        await item.click();
        assert.ok(!feedback.classList.has('copy-error'));
        assert.equal(feedback.textContent, 'Copied!');
    });
}

test('retry cancels the previous timer and ignores both late errors and late successes', async () => {
    const item = button('password', 0);
    const {navigator, timers} = environment(item);
    await item.click();
    assert.equal(timers.size, 1);
    const pending = [];
    navigator.clipboard.writeText = () => new Promise((resolve, reject) => pending.push({resolve, reject}));
    const first = item.click();
    const second = item.click();
    const third = item.click();
    assert.equal(timers.size, 0);
    pending[2].resolve();
    await third;
    pending[0].reject(new Error('late error'));
    pending[1].resolve();
    await Promise.all([first, second]);
    assert.equal(item.nextElementSibling.textContent, 'Copied!');
    assert.equal(timers.size, 1);
});
