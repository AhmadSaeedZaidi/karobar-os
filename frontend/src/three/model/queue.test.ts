import { describe, expect, it } from 'vitest';
import { makeEvent } from '../../test/factories';
import { CueQueue } from './queue';

const ctx = { stations: new Set(['inventory']), moduleOfRecord: () => null };

describe('CueQueue', () => {
  it('does not replay the events that are already there', () => {
    const queue = new CueQueue();
    queue.push([makeEvent('message.inbound', null, { id: 4 }), makeEvent('agent.inbound', null, { id: 7 })], ctx);
    expect(queue.pop()).toBeNull();
  });

  it('plays the cues of new events oldest first and gives each one a new id', () => {
    const queue = new CueQueue();
    queue.push([makeEvent('message.inbound', null, { id: 5 })], ctx);
    queue.push([makeEvent('agent.reply', null, { id: 7 }), makeEvent('agent.inbound', null, { id: 6 })], ctx);
    expect(queue.pop()).toEqual({ id: 1, cue: { kind: 'visit', target: 'phone' } });
    expect(queue.pop()).toEqual({ id: 2, cue: { kind: 'reply', delivered: true } });
    expect(queue.pop()).toBeNull();
  });

  it('leaves out events that have no cue', () => {
    const queue = new CueQueue();
    queue.push([], ctx);
    queue.push([makeEvent('agent.fallback', null, { id: 1 }), makeEvent('something.else', null, { id: 2 })], ctx);
    expect(queue.pop()).toEqual({ id: 1, cue: { kind: 'alert' } });
    expect(queue.pop()).toBeNull();
  });

  it('forgets what is waiting when asked to drop it', () => {
    const queue = new CueQueue();
    queue.push([], ctx);
    queue.push([makeEvent('message.inbound', null, { id: 1 })], ctx);
    queue.drop();
    expect(queue.pop()).toBeNull();
  });

  it('never plays the same event twice when older events stay in the list', () => {
    const queue = new CueQueue();
    queue.push([makeEvent('message.inbound', null, { id: 1 })], ctx);
    queue.push([makeEvent('agent.inbound', null, { id: 2 })], ctx);
    queue.pop();
    queue.push([makeEvent('agent.inbound', null, { id: 2 }), makeEvent('agent.reply', null, { id: 3 })], ctx);
    expect(queue.pop()).toEqual({ id: 2, cue: { kind: 'reply', delivered: true } });
    expect(queue.pop()).toBeNull();
  });
});
