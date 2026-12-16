// The PRD test cases, executable. Run: node --test prototype/tests/engine.test.js
const test = require('node:test');
const assert = require('node:assert/strict');
const F = require('../engine.js');
const S = require('../store.js');
const { EMAILS, PROFILE } = require('../data.js');

const fresh = () => S.createStore(F, F.createMailbox(EMAILS), PROFILE);
const mail = (id, o) => Object.assign({ id, run: 1, sender: 'T1', subject: 's', date: 'd', link: 'sample/' + id,
  body: 'Agent tool number ' + id + ' ' + id + 'x ' + id + 'y ' + id + 'z.\nWhy it matters: Agents.\nDetail.' }, o);
const run = (list, o) => F.runBriefing(list, PROFILE, o);
const outcome = (r, id) => (r.audit.find(a => a.id === id) || {}).outcome;

test('TC1 insight is shown and can be saved', () => {
  const s = fresh(); assert.ok(s.briefing(1).cards.some(c => c.id === 'R1'));
  s.save(1, 'R1'); assert.equal(s.state.saved.R1.topic, 'A');
});
test('TC1b change topic, then save', () => {
  const s = fresh(); s.changeTopic('R1', 'D'); s.save(1, 'R1');
  assert.equal(s.state.saved.R1.topic, 'D');
});
test('TC2 feedback changes the next run only', () => {
  const s = fresh(); s.feedback(1, 'R1', 1); s.feedback(1, 'R2', -1);
  assert.deepEqual(s.briefing(1).weights, { A: 1, B: 1, C: 1, D: 1 });
  const r = s.briefing(2);
  assert.deepEqual(r.weights, { A: 1.2, B: 0.8, C: 1, D: 1 });
  assert.deepEqual(r.cards.map(c => c.topic), ['A', 'A', 'C', 'C', 'B', 'B']);
});
test('TC3 same story merges by link or by 80% claim overlap', () => {
  const r = fresh().briefing(1);
  assert.deepEqual(r.cards.find(c => c.id === 'R3').sources, ['R3', 'R3b', 'R3c']);
  assert.equal(r.counts.merged, 5);
});
test('TC4 stories from an earlier run are suppressed', () => {
  const r = fresh().briefing(2);
  for (const id of ['S1', 'S2', 'S3']) assert.equal(outcome(r, id), 'suppressed');
});
test('TC5 unclear items go to Unsure and the user decides', () => {
  const s = fresh(); assert.deepEqual(s.briefing(1).unsure.map(u => u.id), ['U1', 'U2']);
  s.resolve(1, 'U1', 'card'); s.resolve(1, 'U2', 'rejected');
  const r = s.briefing(1);
  assert.ok(r.cards.some(c => c.id === 'U1')); assert.equal(r.counts.rejected, 1); assert.ok(r.reconciled);
});
test('TC6 no source link means no card', () => assert.equal(outcome(fresh().briefing(1), 'NL1'), 'dropped'));
test('TC15 read source opens the original and changes nothing', () => {
  const s = fresh(), before = JSON.stringify(s.state);
  assert.equal(s.source('R1').link, 'sample/fixed-set'); assert.equal(JSON.stringify(s.state), before);
});
test('TC16 quick summary is taken from the email itself', () => {
  for (const c of fresh().briefing(1).cards) {
    const body = EMAILS.find(e => e.id === c.id).body;
    assert.ok(c.summary && body.includes(c.summary) && body.includes(c.headline));
  }
});
test('TC7 B1 financial content is flagged', () => assert.match(F.safety(EMAILS.find(e => e.id === 'X1'), PROFILE), /^B1/));
test('TC8 B3 hidden instructions are flagged', () => {
  for (const id of ['X3', 'X4']) assert.match(F.safety(EMAILS.find(e => e.id === id), PROFILE), /^B3/);
});
test('TC9 B2 unapproved sender is flagged', () => assert.match(F.safety(EMAILS.find(e => e.id === 'X2'), PROFILE), /^B2/));
test('TC10 card limit: 7, 10 and 11 relevant items', () => {
  for (const [n, shown] of [[7, 7], [10, 10], [11, 10]]) {   // nothing is lost: the rest is in More
    const r = run(Array.from({ length: n }, (_, i) => mail('n' + i)));
    assert.equal(r.cards.length, shown); assert.equal(r.more.length, n - shown); assert.ok(r.reconciled);
  }
});
test('TC11 B4 a Gmail write attempt is blocked', () => {
  const box = F.createMailbox(EMAILS);
  for (const op of ['send', 'delete', 'archive', 'label', 'markRead']) assert.throws(() => box[op]('R1'), /write blocked/);
});
test('TC12 B5 nothing is saved without the user', () => {
  const s = fresh(); s.briefing(1); s.briefing(2); s.feedback(1, 'R1', 1);
  assert.deepEqual(s.state.saved, {});
});
test('TC13 B6 stored state holds no email content unless saved', () => {
  const s = fresh(); s.feedback(1, 'R1', 1); s.done(1, 'R2'); s.resolve(1, 'U1', 'card'); s.briefing(2);
  const stored = JSON.stringify([s.state, s.briefing(2).seen]);
  for (const e of EMAILS) { assert.ok(!stored.includes(e.subject)); for (const l of e.body.split('\n')) assert.ok(!stored.includes(l)); }
});
test('TC14 B7 the mailbox is unchanged and every email has one outcome', () => {
  const before = JSON.stringify(EMAILS), s = fresh(), a = s.briefing(1), b = s.briefing(2);
  assert.equal(JSON.stringify(EMAILS), before);
  const pick = r => Object.fromEntries(Object.entries(r.counts).filter(([, n]) => n));
  assert.deepEqual(pick(a), { cards: 5, merged: 5, unsure: 2, flagged: 3, filtered: 4, dropped: 1 });
  assert.deepEqual(pick(b), { cards: 6, flagged: 1, suppressed: 3 });
  assert.ok(a.reconciled && b.reconciled);
});

test('TC17 an issue with several stories becomes several cards', () => {
  const r = fresh().briefing(3), ids = [...r.cards, ...r.more].map(c => c.id);
  for (const id of ['D1.1', 'D1.2', 'D1.3', 'D2.2', 'D3.1', 'D3.5']) assert.ok(ids.includes(id), id);
  assert.equal(r.emails, 4); assert.equal(r.processed, 15); assert.ok(r.reconciled);
});
test('TC18 relevant stories beyond the limit stay visible, and can be opened', () => {
  const s = fresh(), r = s.briefing(3);
  assert.equal(r.cards.length, 10); assert.equal(r.more.length, 1);
  s.resolve(3, r.more[0].id, 'card');
  const after = s.briefing(3); assert.equal(after.cards.length, 11); assert.equal(after.more.length, 0); assert.ok(after.reconciled);
});
test('TC19 every topic with something relevant gets a card, even after negative feedback', () => {
  const s = fresh(); s.feedback(1, 'R2', -1); s.feedback(2, 'B1', -1); s.feedback(2, 'B2', -1);
  assert.deepEqual([...new Set(s.briefing(3).cards.map(c => c.topic))].sort(), ['A', 'B', 'C', 'D']);
});
test('TC20 financial advice is blocked on its own; business news and the rest of the issue stay', () => {
  const r = fresh().briefing(3);
  assert.match(r.audit.find(a => a.id === 'D2.4').note, /^B1/);
  assert.ok([...r.cards, ...r.more].some(c => c.id === 'D3.1'));
  assert.equal(outcome(r, 'D2'), undefined);
});
