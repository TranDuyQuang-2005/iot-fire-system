import test from 'node:test';
import assert from 'node:assert/strict';
import { PendingCommands } from '../src/app/core/pending-commands.ts';

const response = (deviceId, commandId, status='APPLIED') => ({deviceId, commandId, command:'FAN_ON', status});

test('F13 multiple devices, response out of order, wrong ID, duplicate', () => {
  const queue = new PendingCommands();
  const one = queue.track('one','FAN_ON');
  const two = queue.track('two','FAN_ON');
  assert.equal(queue.track('one','FAN_ON'),undefined);
  assert.equal(queue.accept(one,'id-one'),undefined);
  assert.equal(queue.accept(two,'id-two'),undefined);
  assert.equal(queue.receive(response('one','id-two')),undefined);
  assert.deepEqual(queue.receive(response('two','id-two')),response('two','id-two'));
  assert.equal(queue.waiting('one'),true);
  assert.deepEqual(queue.receive(response('one','id-one')),response('one','id-one'));
  assert.equal(queue.receive(response('one','id-one')),undefined);
});

test('F13 correlates SignalR reply arriving before HTTP 202', () => {
  const queue = new PendingCommands();
  const command = queue.track('one','FAN_ON');
  const early = response('one','id-one','REJECTED');
  assert.equal(queue.receive(early),undefined);
  assert.equal(queue.waiting('one'),true);
  assert.deepEqual(queue.accept(command,'id-one'),early);
  assert.equal(queue.waiting('one'),false);
});

test('F13 missing response expires without approving output or corrupting a new request', () => {
  const queue = new PendingCommands();
  const old = queue.track('one','FAN_ON');
  queue.accept(old,'old');
  assert.equal(queue.forget(old),true);
  const current = queue.track('one','FAN_ON');
  queue.accept(current,'current');
  assert.equal(queue.receive(response('one','old')),undefined);
  assert.equal(queue.forget(old),false);
  assert.equal(queue.waiting('one'),true);
});
